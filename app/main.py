from fastapi import FastAPI, Depends
from fastapi.security import OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.routers import auth, dashboard, product, files
from app.core.database import Base, engine # Import Base and engine

app = FastAPI()

# Configure CORS
origins = [
    "http://localhost:8080",
    "http://localhost:3000", # Your React frontend
    "http://localhost:8000", # Your FastAPI backend itself
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/signin")

# Root endpoint
@app.get("/")
async def root():
    return {"message": "APD API is running!", "docs": "/docs"}

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": "2025-09-02"}

# Create database tables on startup
@app.on_event("startup")
async def startup_event():
    await init_db()

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

# Mount static files directory
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(dashboard.router, tags=["dashboard"])
app.include_router(product.router, tags=["products"])
app.include_router(files.router, tags=["files"])