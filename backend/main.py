
import joblib
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel
from backend.preprocessing import preprocess_review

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




def predict_sentiment(review: str):

    # Preprocess user review
    cleaned_review = preprocess_review(review)

    # Convert review into TF-IDF features
    review_tfidf = tfidf.transform([cleaned_review])

    # Predict sentiment
    prediction = model.predict(review_tfidf)[0]

    return prediction




app = FastAPI(
    title="ReviewSense-AI",
    description="Amazon Review Sentiment Analysis API",
    version="1.0.0"
)


class ReviewRequest(BaseModel):
    review: str


@app.get("/")
def home():
    return {
        "message": "Welcome to ReviewSense-AI API"
    }


@app.post("/predict")
def predict(request: ReviewRequest):

    sentiment = predict_sentiment(request.review)

    return {
        "review": request.review,
        "sentiment": sentiment
    }





