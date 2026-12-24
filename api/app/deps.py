from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Merchant
from app.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_merchant(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> Merchant:
    merchant_id = decode_access_token(token)
    merchant = db.get(Merchant, merchant_id) if merchant_id else None
    if merchant is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return merchant