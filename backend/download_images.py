
from pathlib import Path
import requests

from backend.product_images import PRODUCT_IMAGES

BASE_DIR = Path(__file__).resolve().parent.parent
IMAGE_DIR = BASE_DIR / "frontend" / "public" / "images"

IMAGE_DIR.mkdir(parents=True, exist_ok=True)


def download_image(product_id, image_url):
    if not image_url:
        print(f"Product {product_id}: Image URL not added yet.")
        return

    try:
        response = requests.get(
            image_url,
            timeout=20,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "")

        if not content_type.startswith("image/"):
            print(f"Product {product_id}: URL is not an image.")
            return

        image_path = IMAGE_DIR / f"product_{product_id}.jpg"
        image_path.write_bytes(response.content)

        print(f"Product {product_id}: Downloaded successfully.")

    except requests.RequestException as error:
        print(f"Product {product_id}: Download failed - {error}")


if __name__ == "__main__":
    for product_id, details in PRODUCT_IMAGES.items():
        download_image(product_id, details["image_url"])
