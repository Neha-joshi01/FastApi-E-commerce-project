from sqlalchemy.orm import Session
from fastapi import HTTPException
from passlib.context import CryptContext
from random import randint

from app.models import user as models
from app.utils.auth_utils import create_access_token, create_refresh_token
from app.utils.email_utils import send_otp_email

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)



def signup_user(user, db: Session):
    email_exists = db.query(models.User).filter(models.User.email == user.email).first()
    if email_exists:
        raise HTTPException(status_code=400, detail="Email already exists")


    hashed_password = hash_password(user.password)
    otp_code = str(randint(100000, 999999))

    send_otp_email(user.email, otp_code)

    new_user = models.User(
        full_name=user.full_name,
        email=user.email,
        hashed_password=hashed_password,
        role="user",
        otp=otp_code,
        is_active=False,
        phone_number=getattr(user, "phone_number", None),
        designation=getattr(user, "designation", None),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "Signup successful. Please verify OTP."}



def login_user(user, db: Session):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()

    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not db_user.is_active:
        raise HTTPException(status_code=403, detail="Please verify OTP before login")

    access_token = create_access_token(data={"sub": db_user.email, "role": db_user.role})
    refresh_token = create_refresh_token(data={"sub": db_user.email})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "role": db_user.role,
        "full_name": db_user.full_name,
        "email": db_user.email,
    }


def verify_otp_service(data, db: Session):
    db_user = db.query(models.User).filter(models.User.email == data.email).first()

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    if db_user.otp != data.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    db_user.is_active = True
    db_user.otp = None

    db.commit()

    return {"message": "OTP verified successfully"}



def get_dashboard_stats(db: Session):
    return {}

from app.utils.email_utils import send_otp_email
from random import randint

def forgot_password_service(data, db: Session):
    user = db.query(models.User).filter(models.User.email == data.email).first()

    if not user:
        raise HTTPException(status_code=404, detail="Email not found")

    otp_code = str(randint(100000, 999999))

    user.otp = otp_code
    db.commit()

    send_otp_email(user.email, otp_code)

    return {"message": "OTP sent to email"}


def reset_password_service(data, db: Session):
    user = db.query(models.User).filter(models.User.email == data.email).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.otp != data.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    user.hashed_password = hash_password(data.new_password)
    user.otp = None

    db.commit()

    return {"message": "Password reset successful"}
