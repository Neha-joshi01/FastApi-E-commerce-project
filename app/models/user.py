from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="user", nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    otp = Column(String(6), nullable=True)
    phone_number = Column("Phone_number", String(20), nullable=True)
    designation = Column("Designation", String(100), nullable=True)
    employee_permissions = relationship(
        "EmployeePermission",
        back_populates="user",
        cascade="all, delete",
        passive_deletes=True,
    )
