from __future__ import annotations
from typing import Optional,List
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    phone_number: Optional[str] = None
    designation: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class SignupResponse(BaseModel):
    message: str

class OTPValidation(BaseModel):
    email: EmailStr
    otp: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    email: EmailStr

class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    phone_number: Optional[str] = None
    designation: Optional[str] = None

    class Config:
        from_attributes = True

class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str
    new_password: str

class AdminUserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str = "user"         # admin / user
    is_active: bool = True
    phone_number: Optional[str] = None
    designation: Optional[str] = None


class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    phone_number: Optional[str] = None
    designation: Optional[str] = None

class EmployeeCreate(BaseModel):
    user_id: int
    phone_number: Optional[str] = None
    designation: Optional[str] = None
    is_active: bool = True

class EmployeeUpdate(BaseModel):
    phone_number: Optional[str] = None
    designation: Optional[str] = None
    is_active: Optional[bool] = None

class EmployeeOut(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: EmailStr
    phone_number: Optional[str] = None
    designation: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
from pydantic import BaseModel
from typing import Optional

class PermissionBase(BaseModel):
    can_add_product: bool = False
    can_edit_product: bool = False
    can_delete_product: bool = False
    can_view_product: bool = False

    can_add_category: bool = False
    can_view_category: bool = False
    can_edit_category: bool = False
    can_delete_category: bool = False

    can_add_subcategory: bool = False
    can_view_subcategory: bool = False
    can_edit_subcategory: bool = False
    can_delete_subcategory: bool = False

    can_manage_orders: bool = False
    can_manage_delivery_status: bool = False

    can_view_payment: bool = False

    can_view_users: bool = False
    can_update_users: bool = False
    can_delete_users: bool = False

class PermissionCreate(PermissionBase):
    user_id: int

class PermissionUpdate(PermissionBase):
    pass

class PermissionOut(PermissionBase):
    id: int
    user_id: int
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    class Config:
        from_attributes = True

class CategoryBase(BaseModel):
    name: str
    slug: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None


class CategoryOut(CategoryBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class CategoryListOut(BaseModel):
    items: List[CategoryOut]
    total: int
    page: int
    limit: int


class SubCategoryBase(BaseModel):
    category_id: int
    name: str
    slug: Optional[str] = None


class SubCategoryCreate(SubCategoryBase):
    pass


class SubCategoryUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = None
    slug: Optional[str] = None


class SubCategoryOut(SubCategoryBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True



class ProductImageIn(BaseModel):
    url: str
    is_primary: bool = False
    sort_order: int = 0

class ProductImageOut(ProductImageIn):
    id: int
    class Config:
        from_attributes = True


class ProductStatsOut(BaseModel):
    id: int
    avg_rating: float = 0.0
    review_count: int = 0
    view_count: int = 0
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SkuIn(BaseModel):
    seller_id: int
    seller_location_id: int
    sku_code: str = Field(..., max_length=80)
    mrp: float
    price: float
    stock_qty: int = 0

class SkuOut(SkuIn):
    id: int
    class Config:
        from_attributes = True


class ProductVariantIn(BaseModel):
    variant_name: Optional[str] = Field(default=None, max_length=120)
    color: Optional[str] = Field(default=None, max_length=60)
    size: Optional[str] = Field(default=None, max_length=60)
    skus: List[SkuIn] = Field(default_factory=list)

class ProductVariantOut(ProductVariantIn):
    id: int
    skus: List[SkuOut] = Field(default_factory=list)
    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    category_id: int
    subcategory_id: int
    seller_id: int
    title: str = Field(..., max_length=200)
    slug: str = Field(..., max_length=220)
    brand: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    images: List[ProductImageIn] = Field(default_factory=list)
    variants: List[ProductVariantIn] = Field(default_factory=list)


class ProductUpdate(BaseModel):
    category_id: Optional[int] = None
    subcategory_id: Optional[int] = None
    seller_id: Optional[int] = None
    title: Optional[str] = None
    slug: Optional[str] = None
    brand: Optional[str] = None
    description: Optional[str] = None
    is_published: Optional[bool] = None
    images: Optional[List[ProductImageIn]] = None
    variants: Optional[List[ProductVariantIn]] = None

class ProductOut(BaseModel):
    id: int
    category_id: int
    subcategory_id: int
    seller_id: int
    title: str
    slug: str
    brand: Optional[str] = None
    description: Optional[str] = None
    is_published: bool

    images: List[ProductImageOut] = Field(default_factory=list)
    stats: Optional[ProductStatsOut] = None
    variants: List[ProductVariantOut] = Field(default_factory=list)

    min_price: Optional[float] = None
    min_mrp: Optional[float] = None
    total_stock: int = 0
    min_discount_amount: Optional[float] = None

    seller_details: Optional[ProductSellerDetailsOut] = None

    class Config:
        from_attributes = True
class ProductListOut(BaseModel):
    items: List[ProductOut]
    total: int
    page: int
    limit: int

class SellerBase(BaseModel):
    name: str = Field(..., max_length=140)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=30)

class SellerCreate(SellerBase):
    pass

class SellerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=140)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=30)

class SellerOut(SellerBase):
    id: int
    class Config:
        from_attributes = True

class SellerListOut(BaseModel):
    items: List[SellerOut]
    total: int
    page: int
    limit: int


class SellerLocationBase(BaseModel):
    seller_id: int
    city: Optional[str] = Field(default=None, max_length=80)
    state: Optional[str] = Field(default=None, max_length=80)
    pincode: Optional[str] = Field(default=None, max_length=10)
    address: Optional[str] = Field(default=None, max_length=255)

class SellerLocationCreate(SellerLocationBase):
    pass

class SellerLocationUpdate(BaseModel):
    seller_id: Optional[int] = None
    city: Optional[str] = Field(default=None, max_length=80)
    state: Optional[str] = Field(default=None, max_length=80)
    pincode: Optional[str] = Field(default=None, max_length=10)
    address: Optional[str] = Field(default=None, max_length=255)

class SellerLocationOut(SellerLocationBase):
    id: int
    class Config:
        from_attributes = True

class SellerLocationListOut(BaseModel):
    items: List[SellerLocationOut]
    total: int
    page: int
    limit: int


class JobOut(BaseModel):
    id: int
    job_code: Optional[str] = None
    job_name: Optional[str] = None
    job_type: Optional[str] = None
    schedule_type: Optional[str] = None
    interval_minutes: Optional[int] = None
    cron_expression: Optional[str] = None
    is_active: Optional[bool] = None
    next_run_at: Optional[datetime] = None
    last_run_at: Optional[datetime] = None
    last_status: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class JobListOut(BaseModel):
    items: List[JobOut]
    total: int
    page: int
    limit: int

class JobExecutionLogOut(BaseModel):
    id: int
    job_id: int
    job_name: Optional[str] = None
    job_type: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    status: Optional[str] = None
    affected_count: Optional[int] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class JobExecutionLogListOut(BaseModel):
    items: List[JobExecutionLogOut]
    total: int
    page: int
    limit: int

class OrderItemCreate(BaseModel):
    sku_id: int
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    name: str
    phone: str
    email: EmailStr
    address: str
    items: List[OrderItemCreate]


class OrderItemOut(BaseModel):
    id: int
    sku_id: int
    quantity: int
    price: float
    subtotal: float
    product_name: str | None = None

    class Config:
        from_attributes = True

class OrderOut(BaseModel):
    id: int
    user_id: int

    user_name: Optional[str] = None
    user_email: Optional[EmailStr] = None
    user_phone: Optional[str] = None
    delivery_address: Optional[str] = None

    status: str
    payment_status: str
    total_amount: float
    items: List[OrderItemOut] = []

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: str


class PaymentStatusUpdate(BaseModel):
    payment_status: str





class CommunicationLogBase(BaseModel):
    communication_type: str
    email_destination: str
    product_title: str | None = None
    sku_code: str | None = None
    subject: str | None = None
    body: str | None = None
    status: str
    error_message: str | None = None


class CommunicationLogOut(CommunicationLogBase):
    id: int
    created_date: datetime | None = None

    class Config:
        from_attributes = True


class ProductSellerDetailsOut(BaseModel):
    seller_id: int
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    address: Optional[str] = None

    class Config:
        from_attributes = True

from pydantic import BaseModel


class CreateCheckoutSessionRequest(BaseModel):
    order_id: int


class CreateCheckoutSessionResponse(BaseModel):
    session_id: str
    checkout_url: str


class VerifyCheckoutSessionRequest(BaseModel):
    session_id: str


class VerifyCheckoutSessionResponse(BaseModel):
    success: bool
    message: str
    order_id: int | None = None
    payment_status: str | None = None
    order_status: str | None = None