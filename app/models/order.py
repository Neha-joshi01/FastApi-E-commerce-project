from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Numeric
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(30), default="Pending", nullable=False)
    payment_status = Column(String(30), default="Pending", nullable=False)

    total_amount = Column(Numeric(10, 2), default=0, nullable=False)

    user_name = Column(String(150), nullable=True)
    user_email = Column(String(150), nullable=True)
    user_phone = Column(String(30), nullable=True)
    delivery_address = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User")
    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete",
        passive_deletes=True,
    )
    payments = relationship(
        "Payment",
        back_populates="order",
        cascade="all, delete",
        passive_deletes=True,
    )