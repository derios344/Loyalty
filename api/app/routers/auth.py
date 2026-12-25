from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_merchant
from app.models import Merchant
from app.schemas import MerchantCreate, MerchantOut, Token
from app.security import create_access_token, hash_password, verify_password

from app.config import settings
from app.schemas import MerchantCreate, MerchantOut, RegistrationStatus, Token

router = APIRouter(prefix="/auth", tags=["auth"])


def registration_open(db: Session) -> bool:
    if settings.allow_registration:
        return True
    return db.scalar(select(func.count()).select_from(Merchant)) == 0


@router.get("/registration", response_model=RegistrationStatus)
def registration_status(db: Session = Depends(get_db)):
    return RegistrationStatus(open=registration_open(db))

@router.post("/register", response_model=MerchantOut, status_code=201)
def register(data: MerchantCreate, db: Session = Depends(get_db)):
    if not registration_open(db):
        raise HTTPException(status_code=403, detail="Registration is closed")
    merchant = Merchant(
        name=data.name,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
    )
    db.add(merchant)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered")
    db.refresh(merchant)
    return merchant


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    merchant = db.scalar(select(Merchant).where(Merchant.email == form.username.lower()))
    if merchant is None or not verify_password(form.password, merchant.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return Token(access_token=create_access_token(merchant.id))


@router.get("/me", response_model=MerchantOut)
def me(merchant: Merchant = Depends(get_current_merchant)):
    return merchant