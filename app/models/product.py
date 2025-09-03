from sqlalchemy import Column, Integer, String, Boolean, Text, Float
from app.core.database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    description = Column(Text)
    image_url = Column(String)
    product_url = Column(String)
    price = Column(Float)
    is_available = Column(Boolean, default=True)

class ExcelProduct(Base):
    __tablename__ = "excel_products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    description = Column(Text)
    image_url = Column(String)
    product_url = Column(String)
    price = Column(Float)
    # Assuming these common columns for excel uploads.
    # More advanced dynamic schema handling would be needed for truly arbitrary columns. 