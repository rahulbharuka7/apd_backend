from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from app.core.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/signin")

router = APIRouter()

def get_current_user(token: str = Depends(oauth2_scheme)):
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload

def admin_required(user=Depends(get_current_user)):
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

@router.get("/dashboard/user")
async def user_dashboard(user=Depends(get_current_user)):
    return {"message": f"Welcome to the user dashboard, {user['sub']}!"}

@router.get("/dashboard/admin")
async def admin_dashboard(user=Depends(admin_required)):
    return {"message": f"Welcome to the admin dashboard, {user['sub']}!"} 