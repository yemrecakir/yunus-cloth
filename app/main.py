#!/usr/bin/env python3
"""
Clothes Extraction Service
Google Cloud Run için FastAPI servisi
"""

import os
import io
import base64
import uuid
import zipfile
from typing import Optional, List
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from utils.clothes_processor import ClothesProcessor

# FastAPI app
app = FastAPI(
    title="Clothes Extraction API",
    description="AI-powered clothes extraction and background removal service",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global processor instance
processor = None

# Mount static files
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
async def startup_event():
    """Startup - load models"""
    global processor
    print("🚀 Starting Clothes Extraction Service...")
    processor = ClothesProcessor()
    print("✅ Service ready!")

# Request models
class Base64Request(BaseModel):
    image: str  # Base64 encoded image
    output_format: Optional[str] = "individual"  # "individual", "showcase", "all"

class ExtractionResponse(BaseModel):
    success: bool
    total_items: int
    clothes_by_type: dict
    files: List[str]
    showcase_url: Optional[str] = None
    message: str

@app.get("/")
async def root():
    """Health check"""
    return {
        "service": "Clothes Extraction API",
        "status": "running",
        "version": "1.0.0",
        "features": [
            "Person detection",
            "Clothes segmentation", 
            "Background removal",
            "Multiple output formats"
        ]
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    global processor
    return {
        "status": "healthy" if processor else "loading",
        "models_loaded": processor is not None,
        "memory_usage": "normal"
    }

@app.post("/extract-clothes", response_model=ExtractionResponse)
async def extract_clothes_from_upload(
    file: UploadFile = File(...),
    output_format: str = "individual"
):
    """
    Upload edilmiş dosyadan kıyafet ayıklama
    
    Args:
        file: Upload edilmiş görüntü dosyası
        output_format: "individual", "showcase", "all"
    """
    global processor
    
    if not processor:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    # File type check
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        # Generate unique ID for this request
        request_id = str(uuid.uuid4())
        
        # Save uploaded file temporarily
        upload_dir = f"uploads/{request_id}"
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = f"{upload_dir}/input.jpg"
        
        # Read and save file
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)
        
        # Process clothes extraction
        result = processor.extract_clothes_from_image(
            file_path, 
            output_dir=f"static/{request_id}",
            create_showcase=(output_format in ["showcase", "all"])
        )
        
        if not result:
            raise HTTPException(status_code=422, detail="No clothes detected in image")
        
        # Prepare response
        response_data = {
            "success": True,
            "total_items": result["total_items"],
            "clothes_by_type": result["clothes_by_type"],
            "files": [f"/static/{request_id}/{os.path.basename(f)}" for f in result["all_files"]],
            "message": f"Successfully extracted {result['total_items']} clothing items"
        }
        
        # Add showcase URL if created
        if "showcase" in result:
            response_data["showcase_url"] = f"/static/{request_id}/{os.path.basename(result['showcase'])}"
        
        # Cleanup upload
        os.remove(file_path)
        os.rmdir(upload_dir)
        
        return ExtractionResponse(**response_data)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

@app.post("/extract-clothes-base64", response_model=ExtractionResponse)  
async def extract_clothes_from_base64(request: Base64Request):
    """
    Base64 encoded görüntüden kıyafet ayıklama
    """
    global processor
    
    if not processor:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    try:
        # Decode base64
        try:
            image_data = base64.b64decode(request.image)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid base64 image")
        
        # Generate unique ID
        request_id = str(uuid.uuid4())
        
        # Save decoded image
        upload_dir = f"uploads/{request_id}"
        os.makedirs(upload_dir, exist_ok=True)
        file_path = f"{upload_dir}/input.jpg"
        
        with open(file_path, "wb") as f:
            f.write(image_data)
        
        # Process
        result = processor.extract_clothes_from_image(
            file_path,
            output_dir=f"static/{request_id}",
            create_showcase=(request.output_format in ["showcase", "all"])
        )
        
        if not result:
            raise HTTPException(status_code=422, detail="No clothes detected in image")
        
        # Response
        response_data = {
            "success": True,
            "total_items": result["total_items"],
            "clothes_by_type": result["clothes_by_type"],
            "files": [f"/static/{request_id}/{os.path.basename(f)}" for f in result["all_files"]],
            "message": f"Successfully extracted {result['total_items']} clothing items"
        }
        
        if "showcase" in result:
            response_data["showcase_url"] = f"/static/{request_id}/{os.path.basename(result['showcase'])}"
        
        # Cleanup
        os.remove(file_path)
        os.rmdir(upload_dir)
        
        return ExtractionResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

@app.get("/download-all/{request_id}")
async def download_all_results(request_id: str):
    """Tüm sonuçları ZIP olarak indir"""
    
    static_dir = f"static/{request_id}"
    if not os.path.exists(static_dir):
        raise HTTPException(status_code=404, detail="Results not found")
    
    # Create ZIP file
    zip_path = f"static/{request_id}/all_clothes.zip"
    
    with zipfile.ZipFile(zip_path, 'w') as zipf:
        for root, dirs, files in os.walk(static_dir):
            for file in files:
                if file.endswith('.png'):
                    file_path = os.path.join(root, file)
                    zipf.write(file_path, file)
    
    return FileResponse(zip_path, filename=f"clothes_extraction_{request_id}.zip")

@app.get("/static/{request_id}/{filename}")
async def serve_static_file(request_id: str, filename: str):
    """Static dosya servisi"""
    file_path = f"static/{request_id}/{filename}"
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file_path)

@app.delete("/cleanup/{request_id}")
async def cleanup_results(request_id: str):
    """Sonuçları temizle"""
    import shutil
    
    static_dir = f"static/{request_id}"
    if os.path.exists(static_dir):
        shutil.rmtree(static_dir)
        return {"message": "Results cleaned up successfully"}
    
    return {"message": "Nothing to clean"}

if __name__ == "__main__":
    # Local development
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")