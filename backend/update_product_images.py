
from pathlib import Path

from backend.database import SessionLocal
from backend.models import Product


BASE_DIR = Path(__file__).resolve().parent.parent
IMAGE_DIR = BASE_DIR / "frontend" / "public" / "images"


def update_product_images():
    db = SessionLocal()

    try:
        image_files = sorted(IMAGE_DIR.glob("product_*.jpg"))

        for image_file in image_files:
            product_id = int(
                image_file.stem.replace("product_", "")
            )

            product = db.query(Product).filter(
                Product.product_id == product_id
            ).first()

            if product:
                product.image_url = f"/images/{image_file.name}"
                print(f"Product {product_id}: Image path updated.")
            else:
                print(f"Product {product_id}: Product not found.")

        db.commit()
        print("\nDatabase image paths updated successfully.")

    except Exception as error:
        db.rollback()
        print("Error:", error)

    finally:
        db.close()


if __name__ == "__main__":
    update_product_images()
