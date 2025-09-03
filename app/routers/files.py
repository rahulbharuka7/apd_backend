from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import os
import uuid
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends
from app.core.database import get_db
from app.models.product import ExcelProduct

router = APIRouter()

UPLOAD_DIRECTORY = "./static/images"
EXCEL_UPLOAD_DIRECTORY = "./static/excel_uploads"

@router.post("/uploadfile/")
async def create_upload_file(file: UploadFile = File(...)):
    try:
        # Ensure the upload directory exists
        os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)
        
        # Generate a unique filename to prevent overwrites and security issues
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(UPLOAD_DIRECTORY, unique_filename)
        
        with open(file_path, "wb") as buffer:
            while True:
                chunk = await file.read(1024)
                if not chunk:
                    break
                buffer.write(chunk)
        
        # Construct the URL for the saved file
        file_url = f"/{UPLOAD_DIRECTORY.lstrip('./')}/{unique_filename}"
        return JSONResponse(content={"filename": unique_filename, "url": file_url}, status_code=200)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not upload file: {e}") 

@router.post("/upload-excel/")
async def upload_excel_products(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    if not file.filename.endswith(('.xlsx', '.xls', '.csv')):
        raise HTTPException(status_code=400, detail="Invalid file type. Only Excel (xlsx, xls) and CSV files are allowed.")
    
    os.makedirs(EXCEL_UPLOAD_DIRECTORY, exist_ok=True)
    file_location = os.path.join(EXCEL_UPLOAD_DIRECTORY, file.filename)

    try:
        with open(file_location, "wb") as f:
            while chunk := await file.read(1024):
                f.write(chunk)
        
        if file.filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_location)
        else:
            df = pd.read_csv(file_location)

        products_to_add = []
        for index, row in df.iterrows():
            # Map Excel columns to ExcelProduct model. Adjust these column names 
            # based on your actual Excel file headers.
            product = ExcelProduct(
                name=row.get('name') or row.get('Name'),
                description=row.get('description') or row.get('Description'),
                image_url=row.get('image_url') or row.get('Image_URL'),
                product_url=row.get('product_url') or row.get('Product_URL'),
                price=row.get('price') or row.get('Price', 0.0)
            )
            products_to_add.append(product)

        db.add_all(products_to_add)
        await db.commit()

        return JSONResponse(content={
            "message": f"Successfully uploaded and processed {len(products_to_add)} products from excel.",
            "filename": file.filename
        }, status_code=200)

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to process Excel file: {e}")
    finally:
        # Clean up the uploaded file
        if os.path.exists(file_location):
            os.remove(file_location) 