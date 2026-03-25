from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
class SellerLocation(Base):
    __tablename__ = "seller_locations"

    id = Column(Integer, primary_key=True, index=True)
    seller_id = Column(Integer, ForeignKey("sellers.id", ondelete="CASCADE"), nullable=False)

    city = Column(String(80), nullable=True)
    state = Column(String(80), nullable=True)
    pincode = Column(String(10), nullable=True)
    address = Column(String(255), nullable=True)

    seller = relationship("Seller", back_populates="locations")
    skus = relationship("Sku", back_populates="seller_location")