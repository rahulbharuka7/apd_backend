import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.user import User, Base # Re-added Base import
from app.schemas.user import UserRead, UserLogin, UserCreate, PasswordResetRequest, PasswordReset
from app.core.database import get_db, engine
from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.security import generate_password_reset_token, verify_password_reset_token
from datetime import datetime, timedelta
from sqlalchemy.exc import IntegrityError # Re-added IntegrityError import


router = APIRouter()
logger = logging.getLogger(__name__)

@router.on_event("startup")
async def on_startup():
    logger.info("Attempting to create database tables...")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully (or already exist).")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")

@router.post("/signup", response_model=UserRead)
async def signup(user: UserCreate, db: AsyncSession = Depends(get_db)):
    logger.info(f"Attempting to sign up user: {user.username} with email: {user.email}")
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        is_admin=user.is_admin
    )
    db.add(db_user)
    try:
        await db.commit()
        await db.refresh(db_user)
        logger.info(f"User {user.username} signed up successfully.")
    except IntegrityError:
        await db.rollback()
        logger.warning(f"Signup failed for user {user.username}: username or email already registered.")
        raise HTTPException(status_code=400, detail="Username or email already registered")
    return db_user

@router.post("/signin")
async def signin(user: UserLogin, db: AsyncSession = Depends(get_db)):
    logger.info(f"Attempting to sign in user: {user.username}")
    result = await db.execute(select(User).where(User.username == user.username))
    db_user = result.scalar_one_or_none()
    if not db_user:
        logger.warning(f"Sign in failed for user {user.username}: User not found.")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    logger.info(f"Retrieved user {db_user.username} from DB. Hashed password (truncated): {db_user.hashed_password[:10]}...")
    logger.info(f"Verifying password for user: {user.username}")
    if not verify_password(user.password, db_user.hashed_password):
        logger.warning(f"Sign in failed for user {user.username}: Invalid password.")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token({"sub": db_user.username, "is_admin": db_user.is_admin})
    logger.info(f"User {user.username} signed in successfully.")
    return {"access_token": token, "token_type": "bearer", "is_admin": db_user.is_admin} 

@router.post("/request-password-reset")
async def request_password_reset(request: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    logger.info(f"Received password reset request for email: {request.email}")
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning(f"Password reset request for non-existent email: {request.email}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User with that email not found")
    
    # Generate and store a password reset token for the user
    token = generate_password_reset_token(user.username)
    user.password_reset_token = token
    user.password_reset_token_expires_at = datetime.utcnow() + timedelta(hours=1) # Token valid for 1 hour
    await db.commit()
    
    # In a real application, you would send an email with a link containing this token
    logger.info(f"Password reset token generated for {user.email}. Token: {token}")
    return {"message": "Password reset email sent (token generated for demonstration purposes). Check server logs for the token."}

@router.post("/reset-password")
async def reset_password(reset: PasswordReset, db: AsyncSession = Depends(get_db)):
    logger.info(f"Attempting to reset password for user with token: {reset.token}")
    try:
        username = verify_password_reset_token(reset.token)
    except Exception as e:
        logger.warning(f"Invalid or expired password reset token: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
    
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    
    if not user or user.password_reset_token != reset.token or user.password_reset_token_expires_at < datetime.utcnow():
        logger.warning(f"Password reset failed: User not found, token mismatch, or token expired.")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
    
    user.hashed_password = get_password_hash(reset.new_password)
    user.password_reset_token = None # Clear the token after successful reset
    user.password_reset_token_expires_at = None
    await db.commit()
    logger.info(f"Password successfully reset for user: {username}")
    return {"message": "Password has been reset successfully"} 