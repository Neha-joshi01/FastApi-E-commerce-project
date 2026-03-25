from sqlalchemy import Column, Integer, String, ForeignKey, Numeric, Boolean,DateTime
from sqlalchemy.orm import relationship
from app.database import Base
class Sku(Base):
    __tablename__ = "skus"
    id = Column(Integer, primary_key=True, index=True)
    variant_id = Column(Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False)
    seller_id = Column(Integer, ForeignKey("sellers.id", ondelete="RESTRICT"), nullable=False)
    seller_location_id = Column(Integer, ForeignKey("seller_locations.id", ondelete="RESTRICT"), nullable=False)

    sku_code = Column(String(80), unique=True, index=True, nullable=False)
    mrp = Column(Numeric(10, 2), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    stock_qty = Column(Integer, default=0)
    low_stock_threshold = Column(Integer, default=5, nullable=False)
    low_stock_alert_sent = Column(Boolean, default=False, nullable=False)
    out_of_stock_alert_sent = Column(Boolean, default=False, nullable=False)
    variant = relationship("ProductVariant", back_populates="skus")
    seller = relationship("Seller", back_populates="skus")
    seller_location = relationship("SellerLocation", back_populates="skus")
    last_low_stock_email_at = Column(DateTime, nullable=True)