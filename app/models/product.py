from sqlalchemy import Column, Integer, String, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)

    category_id = Column(Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False)
    subcategory_id = Column(Integer, ForeignKey("subcategories.id", ondelete="RESTRICT"), nullable=False)
    seller_id = Column(Integer, ForeignKey("sellers.id", ondelete="RESTRICT"), nullable=False)

    title = Column(String(200), nullable=False)
    slug = Column(String(220), unique=True, index=True, nullable=False)
    brand = Column(String(120), nullable=True)
    description = Column(Text, nullable=True)

    is_published = Column(Boolean, default=False, nullable=False)

    category = relationship("Category", back_populates="products")
    subcategory = relationship("SubCategory", back_populates="products")
    seller = relationship("Seller", back_populates="products")

    images = relationship("ProductImage", back_populates="product", cascade="all, delete", passive_deletes=True)
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete", passive_deletes=True)

    stats = relationship(
        "ProductStats",
        back_populates="product",
        uselist=False,
        cascade="all, delete",
        passive_deletes=True,
    )