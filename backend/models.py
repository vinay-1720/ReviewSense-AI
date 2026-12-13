
from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey
from sqlalchemy.orm import relationship

from backend.database import Base


class Product(Base):
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, index=True)

    product_name = Column(String(500), unique=True, nullable=False)

    product_price = Column(String(100), nullable=True)

    reviews = relationship(
        "Review",
        back_populates="product",
        cascade="all, delete-orphan"
    )


class Review(Base):
    __tablename__ = "reviews"

    review_id = Column(Integer, primary_key=True, index=True)

    product_id = Column(
        Integer,
        ForeignKey("products.product_id"),
        nullable=False
    )

    review_text = Column(Text, nullable=True)

    summary = Column(Text, nullable=True)

    rating = Column(Float, nullable=True)

    sentiment = Column(String(20), nullable=True)

    source = Column(
        String(30),
        nullable=False,
        default="historical"
    )

    product = relationship(
        "Product",
        back_populates="reviews"
    )
