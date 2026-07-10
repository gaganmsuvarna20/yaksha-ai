"""
AI Chat Router
Endpoints for Yakshagana Q&A and platform guidance
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, List
import logging
import base64
import json

from app.services.ai_service import ai_service

logger = logging.getLogger("yakshagai")

router = APIRouter(prefix="/ai", tags=["AI Agent"])


class ChatMessage(BaseModel):
    """Single chat message"""
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    """Request to chat with AI"""
    message: str
    conversation_history: Optional[List[ChatMessage]] = None


class ChatResponse(BaseModel):
    """Response from AI"""
    message: str
    success: bool


@router.post("/chat", response_model=ChatResponse)
async def chat_with_ai(request: ChatRequest) -> ChatResponse:
    """
    Chat with Yakshagana AI Assistant
    
    - Ask questions about Yakshagana
    - Get guidance on platform usage
    - Get artist recommendations
    """
    try:
        # Validate message
        if not request.message or not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Convert conversation history format
        history = []
        if request.conversation_history:
            history = [
                {"role": msg.role, "content": msg.content}
                for msg in request.conversation_history
            ]
        
        # Get AI response
        response_text = await ai_service.chat(request.message, history)
        
        return ChatResponse(
            message=response_text,
            success=True
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Maximum file size: 10MB
MAX_FILE_SIZE = 10 * 1024 * 1024

# Supported MIME types
SUPPORTED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
SUPPORTED_DOC_TYPES = {"application/pdf", "text/plain", "text/csv", "text/html"}
SUPPORTED_TYPES = SUPPORTED_IMAGE_TYPES | SUPPORTED_DOC_TYPES


@router.post("/chat-with-media", response_model=ChatResponse)
async def chat_with_media(
    message: str = Form(default=""),
    conversation_history: str = Form(default="[]"),
    file: UploadFile = File(...),
) -> ChatResponse:
    """
    Chat with AI Assistant using image, camera capture, or document uploads.
    
    Accepts multipart/form-data with:
    - message: Optional text message/question about the file
    - conversation_history: JSON string of previous messages
    - file: Image (JPEG, PNG, GIF, WEBP) or Document (PDF, TXT, CSV)
    """
    try:
        # Validate file type
        content_type = file.content_type or "application/octet-stream"
        if content_type not in SUPPORTED_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {content_type}. Supported: JPEG, PNG, GIF, WEBP, PDF, TXT, CSV"
            )
        
        # Read file content
        file_bytes = await file.read()
        if len(file_bytes) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        if len(file_bytes) == 0:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        # Encode to base64 for Gemini API
        file_base64 = base64.b64encode(file_bytes).decode("utf-8")
        
        # Parse conversation history
        history = []
        try:
            parsed_history = json.loads(conversation_history)
            if isinstance(parsed_history, list):
                history = [
                    {"role": h.get("role", "user"), "content": h.get("content", "")}
                    for h in parsed_history
                    if isinstance(h, dict)
                ]
        except (json.JSONDecodeError, TypeError):
            pass
        
        # Build a prompt if no message provided
        if not message.strip():
            if content_type in SUPPORTED_IMAGE_TYPES:
                message = "Please describe this image and provide any relevant information about it, especially if it relates to Yakshagana or Indian performing arts."
            else:
                message = "Please analyze this document and summarize its contents, especially anything related to Yakshagana or Indian performing arts."
        
        # Determine media category for logging
        media_type = "image" if content_type in SUPPORTED_IMAGE_TYPES else "document"
        logger.info(f"Chat with {media_type}: {file.filename} ({content_type}, {len(file_bytes)} bytes)")
        
        # Call AI service with media
        response_text = await ai_service.chat_with_media(
            user_message=message,
            file_base64=file_base64,
            mime_type=content_type,
            file_name=file.filename or "uploaded_file",
            conversation_history=history,
        )
        
        return ChatResponse(message=response_text, success=True)
    
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Chat with media error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def ai_health():
    """Check if AI service is available"""
    is_healthy = await ai_service.check_ollama_health()
    if is_healthy:
        return {"status": "healthy", "message": "AI service is ready"}
    return {
        "status": "unavailable",
        "message": "Ollama is not running. Start it with: ollama serve",
        "setup_url": "https://ollama.ai"
    }


@router.post("/suggestions")
async def get_suggestions(request: ChatRequest) -> dict:
    """Get AI suggestions for platform usage"""
    suggestions = [
        "Browse our verified Yakshagana artists by style (Badagu Tittu or Tenkutittu)",
        "Check artist ratings and reviews from past events",
        "View artist availability and pricing",
        "Book your preferred artist directly through the platform",
        "Ask me about any Yakshagana performance style or role"
    ]
    return {"suggestions": suggestions}
