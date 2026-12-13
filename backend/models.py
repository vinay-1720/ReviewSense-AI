
from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey
from sqlalchemy.orm import relationship

from backend.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")

    reviews = relationship("Review", back_populates="user")


class Product(Base):
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, index=True)
    product_name = Column(String(500), unique=True, nullable=False)
    product_price = Column(String(100), nullable=True)
    image_url = Column(String(1000), nullable=True)


    reviews = relationship(
        "Review",
        back_populates="product",
        cascade="all, delete-orphan"
    )


class Review(Base):
    __tablename__ = "reviews"

    review_id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.product_id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)

    review_text = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    rating = Column(Float, nullable=True)
    sentiment = Column(String(20), nullable=True)
    source = Column(String(30), nullable=False, default="historical")

    product = relationship("Product", back_populates="reviews")
    user = relationship("User", back_populates="reviews")
