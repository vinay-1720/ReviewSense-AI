from backend.auth import (
    router as auth_router,
    create_admin_user,
    get_current_admin,
    get_current_regular_user
)
import joblib
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.preprocessing import preprocess_review
from backend.database import engine, Base, SessionLocal
from backend import models

from sqlalchemy.orm import Session
from sqlalchemy import func, case

from backend.database import get_db
from backend.models import Product, Review, User


# Create database tables if they do not exist
Base.metadata.create_all(bind=engine)


# Create FastAPI application
app = FastAPI(
    title="ReviewSense-AI",
    description="Flipkart Product Review Sentiment Analysis API",
    version="1.0.0"
)
app.include_router(auth_router)

# Create admin account when the application starts
@app.on_event("startup")
def startup_event():

    db = SessionLocal()

    try:
        create_admin_user(db)
    finally:
        db.close()


# Get the backend directory
BASE_DIR = Path(__file__).resolve().parent


# Load trained model
model = joblib.load(
    BASE_DIR / "artifacts" / "sentiment_model.pkl"
)


# Load fitted TF-IDF vectorizer
tfidf = joblib.load(
    BASE_DIR / "artifacts" / "tfidf_vectorizer.pkl"
)

print("Sentiment model loaded successfully!")
print("TF-IDF vectorizer loaded successfully!")


# Prediction function
def predict_sentiment(review: str):

    cleaned_review = preprocess_review(review)

    review_tfidf = tfidf.transform([cleaned_review])

    prediction = model.predict(review_tfidf)[0]

    return prediction


# Request schema
class ReviewRequest(BaseModel):
    review: str

class SubmitReviewRequest(BaseModel):
    product_id: int
    review_text: str = Field(min_length=3, max_length=5000)
    rating: float = Field(ge=1, le=5)



# Home route
@app.get("/")
def home():
    return {
        "message": "Welcome to ReviewSense-AI API"
    }


@app.post("/predict")
def predict(
    request: ReviewRequest,
    current_admin = Depends(get_current_admin)
):

    sentiment = predict_sentiment(request.review)

    return {
        "review": request.review,
        "sentiment": sentiment
    }

# Submit a product review
@app.post("/reviews", status_code=201)
def submit_review(
    request: SubmitReviewRequest,
    current_user=Depends(get_current_regular_user),
    db: Session = Depends(get_db)
):
    # Check whether the product exists
    product = db.query(Product).filter(
        Product.product_id == request.product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    # Validate review text
    review_text = request.review_text.strip()

    if len(review_text) < 3:
        raise HTTPException(
            status_code=400,
            detail="Review must contain at least 3 characters"
        )

    # Predict sentiment using the trained ML model
    sentiment = predict_sentiment(review_text)

    # Save review and prediction in PostgreSQL
    new_review = Review(
        product_id=request.product_id,
        user_id=current_user.user_id,
        review_text=review_text,
        rating=request.rating,
        sentiment=sentiment,
        source="user_submitted"
    )

    db.add(new_review)
    db.commit()
    db.refresh(new_review)

    # Return confirmation only; never expose sentiment
    return {
        "message": "Review submitted successfully",
        "review_id": new_review.review_id
    }

@app.get("/admin/reviews")
def get_admin_reviews(
    current_admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    reviews = (
        db.query(
            Review.review_id,
            Review.review_text,
            Review.rating,
            Review.sentiment,
            Review.source,
            Review.product_id,
            Product.product_name,
            User.username,
            User.email
        )
        .join(Product, Review.product_id == Product.product_id)
        .outerjoin(User, Review.user_id == User.user_id)
        .filter(Review.source == "user_submitted")
        .order_by(Review.review_id.desc())
        .all()
    )

    return [
        {
            "review_id": review.review_id,
            "product_id": review.product_id,
            "product_name": review.product_name,
            "username": review.username,
            "email": review.email,
            "review_text": review.review_text,
            "rating": review.rating,
            "sentiment": review.sentiment,
            "source": review.source
        }
        for review in reviews
    ]


@app.get("/admin/analytics")
def get_admin_analytics(
    current_admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    total_users = (
        db.query(User)
        .filter(User.role == "user")
        .count()
    )

    total_reviews = (
        db.query(Review)
        .filter(Review.source == "user_submitted")
        .count()
    )

    sentiment_counts = (
        db.query(
            Review.sentiment,
            func.count(Review.review_id)
        )
        .filter(Review.source == "user_submitted")
        .group_by(Review.sentiment)
        .all()
    )

    sentiment_data = {
        "positive": 0,
        "negative": 0,
        "neutral": 0
    }

    for sentiment, count in sentiment_counts:
        if sentiment in sentiment_data:
            sentiment_data[sentiment] = count

    return {
        "total_users": total_users,
        "total_submitted_reviews": total_reviews,
        "positive_reviews": sentiment_data["positive"],
        "negative_reviews": sentiment_data["negative"],
        "neutral_reviews": sentiment_data["neutral"]
    }



@app.get("/admin/product-analytics")
def get_product_analytics(
    current_admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    product_data = (
        db.query(
            Product.product_id,
            Product.product_name,

            func.count(Review.review_id).label("total_reviews"),

            func.avg(Review.rating).label("average_rating"),

            func.sum(
                case(
                    (Review.sentiment == "positive", 1),
                    else_=0
                )
            ).label("positive_reviews"),

            func.sum(
                case(
                    (Review.sentiment == "negative", 1),
                    else_=0
                )
            ).label("negative_reviews"),

            func.sum(
                case(
                    (Review.sentiment == "neutral", 1),
                    else_=0
                )
            ).label("neutral_reviews")
        )
        .join(
            Review,
            Product.product_id == Review.product_id
        )
        .filter(
            Review.source == "user_submitted"
        )
        .group_by(
            Product.product_id,
            Product.product_name
        )
        .order_by(
            func.count(Review.review_id).desc()
        )
        .all()
    )

    return [
        {
            "product_id": item.product_id,
            "product_name": item.product_name,
            "total_reviews": item.total_reviews,

            "average_rating": round(float(item.average_rating), 2)
            if item.average_rating is not None else 0,

            "positive_reviews": int(item.positive_reviews or 0),
            "negative_reviews": int(item.negative_reviews or 0),
            "neutral_reviews": int(item.neutral_reviews or 0)
        }
        for item in product_data
    ]
# Get all products
@app.get("/products")
def get_products(db: Session = Depends(get_db)):

    products = (
        db.query(
            Product.product_id,
            Product.product_name,
            Product.product_price,
            func.count(Review.review_id).label("total_reviews")
        )
        .outerjoin(Review, Product.product_id == Review.product_id)
        .group_by(Product.product_id)
        .order_by(Product.product_id)
        .all()
    )

    return [
        {
            "product_id": product.product_id,
            "product_name": product.product_name,
            "product_price": product.product_price,
            "total_reviews": product.total_reviews
        }
        for product in products
    ]