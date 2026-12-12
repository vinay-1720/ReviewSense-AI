
import re
import joblib

from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

print("ReviewSense-AI testing started!")

# Load trained model and vectorizer
model = joblib.load("backend/artifacts/sentiment_model.pkl")
tfidf = joblib.load("backend/artifacts/tfidf_vectorizer.pkl")

# Same preprocessing used during training
stop_words = set(stopwords.words("english"))

stop_words.discard("not")
stop_words.discard("no")
stop_words.discard("nor")
stop_words.discard("never")

stemmer = PorterStemmer()


def clean_text(text):

    text = str(text).lower()

    text = re.sub(r"<.*?>", " ", text)
    text = re.sub(r"http\S+|www\S+", " ", text)
    text = re.sub(r"[^a-zA-Z\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    words = text.split()

    words = [
        stemmer.stem(word)
        for word in words
        if word not in stop_words
    ]

    return " ".join(words)


# Custom reviews
reviews = [
    "This product is amazing and I love it",
    "Excellent quality and worth every penny",
    "Very happy with this purchase",
    "Best product in this price range",
    "The product works perfectly",

    "This is the worst product I have ever purchased",
    "Very poor quality and terrible experience",
    "I hate this product",
    "Not worth buying at all",
    "Completely disappointed with the product",

    "The product is okay",
    "Average quality for the price",
    "It works as expected",
    "Nothing special about this product",
    "The product is neither good nor bad",

    "The product is not bad",
    "The product is not good",
    "Good product but overpriced",
    "Excellent product but terrible delivery",
    "Quality is good but battery life is poor"
]

# Clean reviews before TF-IDF transformation
cleaned_reviews = [clean_text(review) for review in reviews]

# Convert cleaned reviews into TF-IDF features
review_vectors = tfidf.transform(cleaned_reviews)

# Predict sentiment
predictions = model.predict(review_vectors)

# Display results
for review, cleaned, prediction in zip(
    reviews, cleaned_reviews, predictions
):

    print("Review:", review)
    print("Cleaned:", cleaned)
    print("Predicted Sentiment:", prediction)
    print("-" * 60)
