from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductRead, ProductUpdate
from app.core.database import get_db
import pandas as pd
import io

router = APIRouter()

@router.post("/products/", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(product: ProductCreate, db: AsyncSession = Depends(get_db)):
    db_product = Product(**product.dict())
    db.add(db_product)
    await db.commit()
    await db.refresh(db_product)
    return db_product

@router.get("/products/{product_id}", response_model=ProductRead)
async def read_product(product_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@router.get("/products/", response_model=List[ProductRead])
async def read_products(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).offset(skip).limit(limit))
    products = result.scalars().all()
    return products

@router.put("/products/{product_id}", response_model=ProductRead)
async def update_product(product_id: int, product: ProductUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    db_product = result.scalar_one_or_none()
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    
    update_data = product.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_product, key, value)
    
    await db.commit()
    await db.refresh(db_product)
    return db_product

@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(product_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    
    await db.delete(product)
    await db.commit()
    return {"ok": True} 

@router.post("/products/bulk-upload", status_code=status.HTTP_201_CREATED)
async def bulk_upload_products(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Invalid file format. Only Excel files (.xlsx, .xls) are allowed.")

    try:
        contents = await file.read()
        df = pd.read_excel(io.BytesIO(contents))

        products_to_create = []
        for index, row in df.iterrows():
            product_data = {
                "name": row.get("name"),
                "description": row.get("description"),
                "price": row.get("price"),
                "quantity": row.get("quantity"),
            }
            # Basic validation: ensure required fields are not None
            if not all(product_data.values()):
                raise HTTPException(status_code=400, detail=f"Row {index + 2}: Missing required data. Please ensure 'name', 'description', 'price', and 'quantity' columns are present and filled.")
            
            # Type conversion/validation
            try:
                product_data["price"] = float(product_data["price"])
                product_data["quantity"] = int(product_data["quantity"])
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Row {index + 2}: Invalid data type for price or quantity. Price must be a number, quantity must be an integer.")

            products_to_create.append(Product(**product_data))
        
        db.add_all(products_to_create)
        await db.commit()
        return {"message": f"Successfully uploaded {len(products_to_create)} products.", "products_created": len(products_to_create)}

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to upload products: {e}") 