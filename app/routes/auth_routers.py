from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from fastapi import APIRouter, Response, status
from app.database import engine, Base, get_db
from app import schemas
from app.services.auth_services import signup_user, login_user, verify_otp_service, get_dashboard_stats
from app.services.auth_services import forgot_password_service, reset_password_service
from app.schemas import ForgotPasswordRequest, ResetPasswordRequest
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from app.services.auth_services import (
    signup_user,
    login_user,
    verify_otp_service,
    forgot_password_service,
    reset_password_service,
)
from app.schemas import ForgotPasswordRequest, ResetPasswordRequest

router = APIRouter()
@router.post("/signup", response_model=schemas.SignupResponse)
def signup(user: schemas.UserCreate, db: Session = Depends(get_db)):
    return signup_user(user, db)

@router.post("/login", response_model=schemas.TokenResponse)
def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
    return login_user(user, db)

@router.post("/verify-otp")
def verify_otp(data: schemas.OTPValidation, db: Session = Depends(get_db)):
    return verify_otp_service(data, db)

@router.get("/dashboard", status_code=status.HTTP_204_NO_CONTENT)
def dashboard():
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    return forgot_password_service(data, db)


@router.post("/reset-password")
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    return reset_password_service(data, db)
