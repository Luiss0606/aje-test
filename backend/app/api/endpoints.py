"""
API Endpoints for the AJE Chatbot
"""
import os
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from app.core.config import settings
import logging
from app.services.chatbot import ChatbotService
from app.services.vector_store import VectorStoreService
from app.processors.pdf_processor import PDFProcessor
from app.processors.image_processor import ImageProcessor


# Pydantic models for request/response
class ChatRequest(BaseModel):
    """Chat request model"""
    message: str = Field(..., description="User message")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for context")
    include_images: bool = Field(True, description="Include images in response")


class ChatResponse(BaseModel):
    """Chat response model"""
    response_text: str
    confidence_score: float
    sources: List[Dict[str, Any]] = []
    supporting_visuals: Optional[List[Dict[str, Any]]] = None
    suggested_follow_ups: List[str] = []
    conversation_id: str


class ProcessingStatus(BaseModel):
    """Processing status model"""
    task_id: str
    status: str
    message: str
    progress: Optional[int] = None
    result: Optional[Dict[str, Any]] = None


class DocumentUploadResponse(BaseModel):
    """Document upload response"""
    task_id: str
    filename: str
    message: str


class CollectionStats(BaseModel):
    """Vector store statistics"""
    knowledge: int
    products: int
    visual: int
    total: int


# Create router
router = APIRouter()

# Initialize services
chatbot_service = ChatbotService()
vector_store_service = VectorStoreService()
pdf_processor = PDFProcessor()
image_processor = ImageProcessor()

# Store for background task status
processing_tasks = {}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint for processing user queries
    """
    try:
        # Generate conversation ID if not provided
        conversation_id = request.conversation_id or str(uuid.uuid4())
        
        # Process the query
        response = await chatbot_service.process_query(
            query=request.message,
            conversation_id=conversation_id,
            include_images=request.include_images
        )
        
        # Add conversation ID to response
        response["conversation_id"] = conversation_id
        
        return ChatResponse(**response)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload/pdf", response_model=DocumentUploadResponse)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Upload and process a PDF document
    """
    logger = logging.getLogger("api.upload_pdf")
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Check file size
    contents = await file.read()
    if len(contents) > settings.max_file_size:
        raise HTTPException(status_code=400, detail="File too large")
    
    # Save file
    task_id = str(uuid.uuid4())
    upload_path = settings.upload_dir / f"{task_id}_{file.filename}"
    
    with open(upload_path, "wb") as f:
        f.write(contents)
    
    # Process in background
    logger.info(f"Queued PDF for processing: task_id={task_id}, filename={file.filename}")
    background_tasks.add_task(
        process_pdf_background,
        task_id=task_id,
        file_path=str(upload_path)
    )
    
    processing_tasks[task_id] = {
        "status": "processing",
        "message": "PDF processing started",
        "progress": 0
    }
    
    return DocumentUploadResponse(
        task_id=task_id,
        filename=file.filename,
        message="PDF uploaded successfully. Processing in background."
    )


@router.post("/upload/images")
async def upload_images(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...)
):
    """
    Upload and process multiple product images
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    task_id = str(uuid.uuid4())
    image_paths = []
    
    logger = logging.getLogger("api.upload_images")
    # Save all images
    for file in files:
        # Validate file type
        if not file.filename.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp')):
            continue
        
        # Read and save file
        contents = await file.read()
        if len(contents) > settings.max_file_size:
            continue
        
        file_path = settings.upload_dir / f"{task_id}_{file.filename}"
        with open(file_path, "wb") as f:
            f.write(contents)
        
        image_paths.append(str(file_path))
    
    if not image_paths:
        raise HTTPException(status_code=400, detail="No valid images provided")
    
    # Process in background
    logger.info(f"Queued images for processing: task_id={task_id}, count={len(image_paths)}")
    background_tasks.add_task(
        process_images_background,
        task_id=task_id,
        image_paths=image_paths
    )
    
    processing_tasks[task_id] = {
        "status": "processing",
        "message": f"Processing {len(image_paths)} images",
        "progress": 0
    }
    
    return {
        "task_id": task_id,
        "images_count": len(image_paths),
        "message": "Images uploaded successfully. Processing in background."
    }


@router.get("/processing/status/{task_id}", response_model=ProcessingStatus)
async def get_processing_status(task_id: str):
    """
    Get the status of a background processing task
    """
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task_info = processing_tasks[task_id]
    
    return ProcessingStatus(
        task_id=task_id,
        status=task_info["status"],
        message=task_info["message"],
        progress=task_info.get("progress"),
        result=task_info.get("result")
    )


@router.get("/conversation/{conversation_id}")
async def get_conversation_history(conversation_id: str):
    """
    Get conversation history for a given ID
    """
    history = chatbot_service.get_conversation_history(conversation_id)
    
    if not history:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {
        "conversation_id": conversation_id,
        "history": history
    }


@router.get("/stats", response_model=CollectionStats)
async def get_collection_stats():
    """
    Get statistics about the vector store collections
    """
    stats = vector_store_service.get_collection_stats()
    return CollectionStats(**stats)


@router.post("/process/sample-images")
async def process_sample_images(background_tasks: BackgroundTasks):
    """
    Process the sample AJE product images from the FOTOS MUESTRA PROD AJE directory
    """
    sample_dir = Path("/Volumes/ExternalDisk/AJE-test/FOTOS MUESTRA PROD AJE")
    
    if not sample_dir.exists():
        raise HTTPException(status_code=404, detail="Sample images directory not found")
    
    task_id = str(uuid.uuid4())
    
    # Process in background
    background_tasks.add_task(
        process_sample_images_background,
        task_id=task_id,
        directory_path=str(sample_dir)
    )
    
    processing_tasks[task_id] = {
        "status": "processing",
        "message": "Processing sample AJE product images",
        "progress": 0
    }
    
    return {
        "task_id": task_id,
        "message": "Started processing sample AJE product images"
    }


@router.post("/process/sample-pdf")
async def process_sample_pdf(background_tasks: BackgroundTasks):
    """
    Process the sample AJE internationalization PDF
    """
    pdf_path = Path("/Volumes/ExternalDisk/AJE-test/Internacionalización-de-AJE-Group.pdf")
    
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Sample PDF not found")
    
    task_id = str(uuid.uuid4())
    
    # Process in background
    background_tasks.add_task(
        process_pdf_background,
        task_id=task_id,
        file_path=str(pdf_path)
    )
    
    processing_tasks[task_id] = {
        "status": "processing",
        "message": "Processing AJE internationalization PDF",
        "progress": 0
    }
    
    return {
        "task_id": task_id,
        "message": "Started processing AJE internationalization PDF"
    }


@router.get("/image/{image_id}")
async def get_image(image_id: str):
    """
    Retrieve an image by ID
    """
    # This would retrieve the actual image file
    # For now, return a placeholder response
    return {
        "image_id": image_id,
        "message": "Image retrieval endpoint - to be implemented with actual image serving"
    }


@router.delete("/conversation/{conversation_id}")
async def clear_conversation(conversation_id: str):
    """
    Clear conversation history
    """
    if conversation_id in chatbot_service.conversations:
        del chatbot_service.conversations[conversation_id]
        return {"message": "Conversation cleared"}
    
    raise HTTPException(status_code=404, detail="Conversation not found")


# Background task functions
def process_pdf_background(task_id: str, file_path: str):
    """
    Background task for processing PDF
    """
    logger = logging.getLogger("bg.pdf")
    try:
        # Update status
        processing_tasks[task_id]["status"] = "processing"
        processing_tasks[task_id]["progress"] = 10
        
        # Process PDF
        logger.info(f"Start PDF processing: task_id={task_id}, file={file_path}")
        processed_data = pdf_processor.process_pdf(file_path)
        logger.info(f"PDF processed: task_id={task_id}, chunks={len(processed_data.get('chunks', []))}, images={len(processed_data.get('images', []))}")
        
        processing_tasks[task_id]["progress"] = 50
        
        # Add to vector store
        result = vector_store_service.add_pdf_documents(processed_data)
        logger.info(f"Stored to vector DB: task_id={task_id}, result={result}")
        
        processing_tasks[task_id]["progress"] = 100
        processing_tasks[task_id]["status"] = "completed"
        processing_tasks[task_id]["message"] = "PDF processed successfully"
        processing_tasks[task_id]["result"] = result
        
    except Exception as e:
        logger.exception(f"PDF processing failed: task_id={task_id}")
        processing_tasks[task_id]["status"] = "failed"
        processing_tasks[task_id]["message"] = f"Error: {str(e)}"


def process_images_background(task_id: str, image_paths: List[str]):
    """
    Background task for processing images
    """
    logger = logging.getLogger("bg.images")
    try:
        # Update status
        processing_tasks[task_id]["status"] = "processing"
        processing_tasks[task_id]["progress"] = 10
        
        # Process images
        logger.info(f"Start images processing: task_id={task_id}, count={len(image_paths)}")
        processed_images = image_processor.process_product_images(image_paths)
        logger.info(f"Images processed: task_id={task_id}, processed={len(processed_images)}")
        
        processing_tasks[task_id]["progress"] = 50
        
        # Add to vector store
        result = vector_store_service.add_product_images(processed_images)
        logger.info(f"Stored products to vector DB: task_id={task_id}, result={result}")
        
        processing_tasks[task_id]["progress"] = 100
        processing_tasks[task_id]["status"] = "completed"
        processing_tasks[task_id]["message"] = f"Processed {len(processed_images)} images"
        processing_tasks[task_id]["result"] = result
        
    except Exception as e:
        logger.exception(f"Images processing failed: task_id={task_id}")
        processing_tasks[task_id]["status"] = "failed"
        processing_tasks[task_id]["message"] = f"Error: {str(e)}"


def process_sample_images_background(task_id: str, directory_path: str):
    """
    Background task for processing sample images directory
    """
    try:
        # Update status
        processing_tasks[task_id]["status"] = "processing"
        processing_tasks[task_id]["progress"] = 10
        
        # Process all images in directory
        processed_images = image_processor.process_directory(directory_path)
        
        processing_tasks[task_id]["progress"] = 50
        
        # Add to vector store
        result = vector_store_service.add_product_images(processed_images)
        
        processing_tasks[task_id]["progress"] = 100
        processing_tasks[task_id]["status"] = "completed"
        processing_tasks[task_id]["message"] = f"Processed {len(processed_images)} sample images"
        processing_tasks[task_id]["result"] = result
        
    except Exception as e:
        processing_tasks[task_id]["status"] = "failed"
        processing_tasks[task_id]["message"] = f"Error: {str(e)}"

