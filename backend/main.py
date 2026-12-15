from backend.auth import (
    router as auth_router,
    create_admin_user,
    get_current_admin,
    get_current_user
)
import os
from sklearn.feature_extraction.text import CountVectorizer
from fastapi.middleware.cors import CORSMiddleware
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

# Allow React frontend to communicate with FastAPI
FRONTEND_URL = os.getenv("FRONTEND_URL", "")

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

if FRONTEND_URL:
    allowed_origins.append(FRONTEND_URL)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


def extract_keywords(review_texts):
    review_texts = [
        text.strip()
        for text in review_texts
        if text and text.strip()
    ]

    if not review_texts:
        return []

    vectorizer = CountVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=10
    )

    try:
        matrix = vectorizer.fit_transform(review_texts)
    except ValueError:
        return []

    keywords = vectorizer.get_feature_names_out()
    counts = matrix.sum(axis=0).A1

    results = [
        {
            "keyword": keyword,
            "count": int(count)
        }
        for keyword, count in zip(keywords, counts)
    ]

    return sorted(
        results,
        key=lambda item: item["count"],
        reverse=True
    )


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
    rating: float | None = Field(default=None, ge=1, le=5)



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
    current_user=Depends(get_current_user),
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

@app.get("/products/{product_id}/comments")
def get_product_comments(
    product_id: int,
    limit: int = 20,
    offset: int = 0,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Check whether the product exists
    product = db.query(Product).filter(
        Product.product_id == product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    # Validate pagination values
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100"
        )

    if offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Offset cannot be negative"
        )

    # Get all comments for this product
    comments_query = db.query(Review, User.username).outerjoin(
        User,
        Review.user_id == User.user_id
    ).filter(
        Review.product_id == product_id,
        Review.review_text.isnot(None),
        func.trim(Review.review_text) != ""
    )

    total_comments = comments_query.count()

    comments = comments_query.order_by(
        Review.review_id.desc()
    ).offset(offset).limit(limit).all()

    # Prepare response without sentiment information
    comment_list = []

    for review, username in comments:
        comment_list.append({
            "review_id": review.review_id,
            "review_text": review.review_text,
            "rating": review.rating,
            "source": review.source,
            "username": username if username else "Anonymous"
        })

    return {
        "product_id": product.product_id,
        "product_name": product.product_name,
        "total_comments": total_comments,
        "limit": limit,
        "offset": offset,
        "comments": comment_list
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



@app.get("/admin/products/{product_id}/reviews")
def get_product_reviews(
    product_id: int,
    limit: int = 50,
    offset: int = 0,
    current_admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100"
        )

    if offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Offset cannot be negative"
        )

    product = db.query(Product).filter(
        Product.product_id == product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    total_reviews = db.query(Review).filter(
        Review.product_id == product_id
    ).count()

    reviews = (
        db.query(
            Review,
            User.username
        )
        .outerjoin(User, Review.user_id == User.user_id)
        .filter(Review.product_id == product_id)
        .order_by(Review.review_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "product_id": product.product_id,
        "product_name": product.product_name,
        "total_reviews": total_reviews,
        "limit": limit,
        "offset": offset,
        "reviews": [
            {
                "review_id": review.review_id,
                "review_text": review.review_text,
                "summary": review.summary,
                "rating": review.rating,
                "sentiment": review.sentiment,
                "source": review.source,
                "username": username
            }
            for review, username in reviews
        ]
    }


@app.get("/admin/products/{product_id}/insights")
def get_product_insights(
    product_id: int,
    current_admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    product = db.query(Product).filter(
        Product.product_id == product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    def get_reviews(sentiment, descending):
        query = (
            db.query(Review, User.username)
            .outerjoin(User, Review.user_id == User.user_id)
            .filter(
                Review.product_id == product_id,
                func.lower(Review.sentiment) == sentiment,
                Review.review_text.isnot(None)
            )
        )

        if descending:
            query = query.order_by(
                Review.rating.desc().nullslast(),
                Review.review_id.desc()
            )
        else:
            query = query.order_by(
                Review.rating.asc().nullslast(),
                Review.review_id.desc()
            )

        return query.limit(5).all()

    positive_reviews = get_reviews("positive", True)
    negative_reviews = get_reviews("negative", False)

    def format_reviews(reviews):
        return [
            {
                "review_id": review.review_id,
                "review_text": review.review_text,
                "rating": review.rating,
                "source": review.source,
                "username": username
            }
            for review, username in reviews
        ]

    positive_texts = [
        review.review_text
        for review, username in (
            db.query(Review, User.username)
            .outerjoin(User, Review.user_id == User.user_id)
            .filter(
                Review.product_id == product_id,
                func.lower(Review.sentiment) == "positive",
                Review.review_text.isnot(None)
            )
            .all()
        )
    ]

    negative_texts = [
        review.review_text
        for review, username in (
            db.query(Review, User.username)
            .outerjoin(User, Review.user_id == User.user_id)
            .filter(
                Review.product_id == product_id,
                func.lower(Review.sentiment) == "negative",
                Review.review_text.isnot(None)
            )
            .all()
        )
    ]

    return {
        "product_id": product.product_id,
        "product_name": product.product_name,
        "top_positive_reviews": format_reviews(positive_reviews),
        "top_negative_reviews": format_reviews(negative_reviews),
        "positive_keywords": extract_keywords(positive_texts),
        "negative_keywords": extract_keywords(negative_texts)
    }


@app.get("/admin/products/{product_id}/analytics")
def get_individual_product_analytics(
    product_id: int,
    current_admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    product = db.query(Product).filter(
        Product.product_id == product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    sources = ["historical", "user_submitted"]
    sentiments = ["positive", "negative", "neutral"]

    analytics = {
        source: {
            "total_reviews": 0,
            "positive": 0,
            "negative": 0,
            "neutral": 0
        }
        for source in sources
    }

    results = (
        db.query(
            Review.source,
            func.lower(Review.sentiment),
            func.count(Review.review_id)
        )
        .filter(Review.product_id == product_id)
        .group_by(
            Review.source,
            func.lower(Review.sentiment)
        )
        .all()
    )

    for source, sentiment, count in results:
        if source not in analytics:
            continue

        analytics[source]["total_reviews"] += count

        if sentiment in sentiments:
            analytics[source][sentiment] += count

    combined = {
        "total_reviews": 0,
        "positive": 0,
        "negative": 0,
        "neutral": 0
    }

    for source in sources:
        for key in combined:
            combined[key] += analytics[source][key]

    def add_percentages(data):
        total = data["total_reviews"]

        data["distribution"] = {
            sentiment: round(
                data[sentiment] / total * 100, 2
            ) if total else 0
            for sentiment in sentiments
        }

        return data

    return {
        "product_id": product.product_id,
        "product_name": product.product_name,
        "historical": add_percentages(analytics["historical"]),
        "user_submitted": add_percentages(analytics["user_submitted"]),
        "combined": add_percentages(combined)
    }


# Get all products
@app.get("/products")
def get_products(db: Session = Depends(get_db)):
    products = (
        db.query(
            Product.product_id,
            Product.product_name,
            Product.product_price,
            Product.image_url,
            func.count(Review.review_id).label("total_reviews")
        )
        .outerjoin(Review, Product.product_id == Review.product_id)
        .group_by(
            Product.product_id,
            Product.image_url
        )
        .order_by(Product.product_id)
        .all()
    )

    return [
        {
            "product_id": product.product_id,
            "product_name": product.product_name,
            "product_price": product.product_price,
            "image_url": product.image_url,
            "total_reviews": product.total_reviews
        }
        for product in products
    ]