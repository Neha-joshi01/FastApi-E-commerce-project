from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine, SessionLocal

from app.routes import auth_routers
from app.routes import admin_routers
from app.routes import admin_export
from app.routes.employee_permissions import router as employee_permissions_router
from app.scheduler import scheduler

from app.models.category import Category
from app.models.subcategory import SubCategory
from app.models.product import Product
from app.models.product_stats import ProductStats
from app.models.product_image import ProductImage
from app.models.product_variant import ProductVariant
from app.models.seller import Seller
from app.models.seller_location import SellerLocation
from app.models.sku import Sku
from app.models.jobs import Job
from app.models.job_execution import JobExecutionLog
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.communication_log import CommunicationLog
from app.models.payment import Payment

from app.routes.category_routes import router as category_router
from app.routes.subcategory_routes import router as subcategory_router
from app.routes.product_router import router as product_router
from app.routes.seller_router import router as seller_router
from app.routes.seller_location_router import router as seller_location_router
from app.routes.jobs_router import router as jobs_router
from app.routes.order_router import router as order_router
from app.routes.communication_logs_router import router as communication_logs_router
from app.routes.payment_router import router as payment_router

from app.seed_employee_permissions import seed_employee_permissions

app = FastAPI(
    title="User Management API",
    description="APIs for user authentication and management",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        seed_employee_permissions(db)
    finally:
        db.close()

    if not scheduler.running:
        scheduler.start()
        print("Scheduler started")


@app.on_event("shutdown")
def shutdown_event():
    if scheduler.running:
        scheduler.shutdown()
        print("Scheduler stopped")


app.include_router(auth_routers.router, prefix="/auth", tags=["Authentication"])
app.include_router(admin_routers.router, prefix="/admin", tags=["Admin"])
app.include_router(employee_permissions_router)
app.include_router(admin_export.router)

app.include_router(category_router)
app.include_router(subcategory_router)
app.include_router(product_router)
app.include_router(seller_router)
app.include_router(seller_location_router)
app.include_router(jobs_router)
app.include_router(order_router)
app.include_router(communication_logs_router)
app.include_router(payment_router)