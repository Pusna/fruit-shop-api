from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError

from settings import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user_email(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            issuer="auth_service",
            audience="product_service"
        )

        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception

        return email

    except JWTError as e:
        print(f"ОШИБКА ВАЛИДАЦИИ ТОКЕНА {e}")
        raise credentials_exception
