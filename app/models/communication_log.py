from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from app.database import Base


class CommunicationLog(Base):
    __tablename__ = "communication_logs"

    id = Column(Integer, primary_key=True, index=True)

    communication_type = Column(String(50), nullable=False)
    email_destination = Column(String(255), nullable=False)

    product_title = Column(String(255))
    sku_code = Column(String(100))

    subject = Column(String(255))
    body = Column(Text)

    status = Column(String(20), nullable=False)   # SENT / FAILED
    error_message = Column(Text)

    created_by = Column(String(50), default="SYSTEM")
    updated_by = Column(String(50), default="SYSTEM")

    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), onupdate=func.now())