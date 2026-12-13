
import pandas as pd
from pathlib import Path

from backend.database import SessionLocal
from backend.models import Product, Review


# Dataset location
BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "data" / "Dataset-SA.csv"


def clean_value(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    return value if value else None


def import_dataset():

    # Check whether dataset exists
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    print("Reading dataset...")

    df = pd.read_csv(
        DATASET_PATH,
        encoding="utf-8-sig",
        low_memory=False
    )

    required_columns = [
        "product_name",
        "product_price",
        "Rate",
        "Review",
        "Summary",
        "Sentiment"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing dataset columns: {missing_columns}"
        )

    print("Dataset loaded successfully!")
    print("Total rows:", len(df))

    # Remove rows without product names
    df = df.dropna(subset=["product_name"]).copy()

    df["product_name"] = (
        df["product_name"].astype(str).str.strip()
    )

    # Identify top 30 products by review count
    product_counts = df["product_name"].value_counts()

    selected_products = product_counts.head(30)

    selected_names = selected_products.index.tolist()

    selected_df = df[
        df["product_name"].isin(selected_names)
    ].copy()

    print("\nSelected 30 products.")
    print("Historical rows selected:", len(selected_df))

    # Database connection
    db = SessionLocal()

    try:

        # Prevent accidental duplicate imports
        existing_products = db.query(Product).count()
        existing_reviews = db.query(Review).count()

        if existing_products > 0 or existing_reviews > 0:
            raise RuntimeError(
                "Database already contains records. "
                "Import stopped to prevent duplicates."
            )

        # Insert products
        for product_name in selected_names:

            product_rows = selected_df[
                selected_df["product_name"] == product_name
            ]

            price = None

            for value in product_rows["product_price"]:
                price = clean_value(value)

                if price is not None:
                    break

            product = Product(
                product_name=product_name,
                product_price=price
            )

            db.add(product)

        db.flush()

        # Get product IDs
        products = {
            product.product_name: product
            for product in db.query(Product).all()
        }

        print("\nProducts inserted:", len(products))

        # Insert historical reviews
        review_objects = []
        imported_reviews = 0

        for _, row in selected_df.iterrows():

            review_text = clean_value(row["Review"])
            summary = clean_value(row["Summary"])

            # Skip rows without review content
            if review_text is None and summary is None:
                continue

            rating_value = pd.to_numeric(
                row["Rate"],
                errors="coerce"
            )

            rating = (
                None
                if pd.isna(rating_value)
                else float(rating_value)
            )

            sentiment = clean_value(row["Sentiment"])

            if sentiment is not None:
                sentiment = sentiment.lower()

            product = products[row["product_name"]]

            review = Review(
                product_id=product.product_id,
                review_text=review_text,
                summary=summary,
                rating=rating,
                sentiment=sentiment,
                source="historical"
            )

            review_objects.append(review)

            # Insert in batches
            if len(review_objects) >= 5000:
                db.add_all(review_objects)
                imported_reviews += len(review_objects)
                review_objects = []

        # Insert remaining reviews
        if review_objects:
            db.add_all(review_objects)
            imported_reviews += len(review_objects)

        # Save everything
        db.commit()

        print("\n========== IMPORT SUCCESS ==========")
        print("Products imported:", len(products))
        print("Historical reviews imported:", imported_reviews)

        print("\nTop 30 products:")

        for product_name, count in selected_products.items():
            print(f"{product_name}: {count}")

        print("\nDataset import completed successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_dataset()
