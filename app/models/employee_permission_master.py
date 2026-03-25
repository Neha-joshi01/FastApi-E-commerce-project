from sqlalchemy import Column, Integer, String, DateTime, func
from app.database import Base
class EmployeePermissionMaster(Base):
    __tablename__ = "employee_permissions_master"

    id = Column(Integer, primary_key=True, index=True)  # permission_id
    code = Column(String(80), unique=True, nullable=False)  # can_add_product
    label = Column(String(120), nullable=True)  # Can add product
    created_at = Column(DateTime(timezone=True), server_default=func.now())