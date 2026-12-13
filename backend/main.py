from backend.auth import router as auth_router
import joblib
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

from backend.preprocessing import preprocess_review
from backend.database import engine, Base
from backend import models

from fastapi import Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models import Product, Review


# Create database tables if they do not exist
Base.metadata.create_all(bind=engine)


# Create FastAPI application
app = FastAPI(
    title="ReviewSense-AI",
    description="Flipkart Product Review Sentiment Analysis API",
    version="1.0.0"
)
app.include_router(auth_router)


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


# Home route
@app.get("/")
def home():
    return {
        "message": "Welcome to ReviewSense-AI API"
    }


# Prediction route
@app.post("/predict")
def predict(request: ReviewRequest):

    sentiment = predict_sentiment(request.review)

    return {
        "review": request.review,
        "sentiment": sentiment
    }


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