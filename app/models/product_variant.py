from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
class ProductVariant(Base):
    __tablename__ = "product_variants"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)

    variant_name = Column(String(120), nullable=True)
    color = Column(String(60), nullable=True)
    size = Column(String(60), nullable=True)

    product = relationship("Product", back_populates="variants")
    skus = relationship("Sku", back_populates="variant", cascade="all, delete", passive_deletes=True)