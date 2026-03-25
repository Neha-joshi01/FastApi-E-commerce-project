from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base
class Seller(Base):
    __tablename__ = "sellers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(140), nullable=False)
    email = Column(String(140), unique=True, index=True, nullable=True)
    phone = Column(String(30), nullable=True)

    products = relationship("Product", back_populates="seller")
    locations = relationship("SellerLocation", back_populates="seller", cascade="all, delete", passive_deletes=True)
    skus = relationship("Sku", back_populates="seller")