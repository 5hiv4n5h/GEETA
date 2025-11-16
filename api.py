"""
GEETA-GPT API SERVER
FastAPI-based REST API for Geeta-GPT
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
import uvicorn
import logging
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor
import sys

# Import the main GeetaGPT class
try:
    from geeta_gpt_enhanced import GeetaGPT, Config
except ImportError:
    print("Error: geeta_gpt_optimized.py not found in the same directory")
    sys.exit(1)

# =============================
# CONFIGURATION
# =============================
API_HOST = "0.0.0.0"
API_PORT = 8000
API_VERSION = "v1"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# =============================
# PYDANTIC MODELS
# =============================
class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500, description="Your question about Bhagavad Gita")
    include_sources: bool = Field(default=True, description="Include source passages in response")
    max_sources: int = Field(default=3, ge=1, le=10, description="Maximum number of source passages to return")

class SourceDocument(BaseModel):
    content: str
    chapter: Optional[str] = None
    verse: Optional[str] = None
    reference: Optional[str] = None

class QuestionResponse(BaseModel):
    answer: str
    question: str
    sources: List[SourceDocument] = []
    processing_time: float
    timestamp: str

class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    version: str
    timestamp: str

class StatsResponse(BaseModel):
    total_questions: int
    uptime_seconds: float
    model_name: str
    config: Dict

# =============================
# FASTAPI APP
# =============================
app = FastAPI(
    title="Geeta-GPT API",
    description="REST API for asking questions about the Bhagavad Gita",
    version="1.0.0",
    docs_url=f"/{API_VERSION}/docs",
    redoc_url=f"/{API_VERSION}/redoc"
)

# Enable CORS for web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================
# GLOBAL STATE
# =============================
class AppState:
    def __init__(self):
        self.geeta_gpt: Optional[GeetaGPT] = None
        self.is_ready = False
        self.total_questions = 0
        self.start_time = datetime.now()
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    def get_uptime(self) -> float:
        return (datetime.now() - self.start_time).total_seconds()

state = AppState()

# =============================
# STARTUP/SHUTDOWN
# =============================
@app.on_event("startup")
async def startup_event():
    """Initialize Geeta-GPT on startup"""
    logger.info("Starting Geeta-GPT API Server...")
    
    try:
        # Initialize in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(state.executor, init_geeta_gpt)
        
        logger.info("✓ Geeta-GPT initialized successfully")
        logger.info(f"API Server ready at http://{API_HOST}:{API_PORT}")
        logger.info(f"API Documentation: http://{API_HOST}:{API_PORT}/{API_VERSION}/docs")
        
    except Exception as e:
        logger.error(f"Failed to initialize Geeta-GPT: {e}")
        raise

def init_geeta_gpt():
    """Initialize GeetaGPT instance"""
    state.geeta_gpt = GeetaGPT(Config)
    state.geeta_gpt.initialize()
    state.is_ready = True

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Geeta-GPT API Server...")
    state.executor.shutdown(wait=True)

# =============================
# API ENDPOINTS
# =============================

@app.get(f"/{API_VERSION}/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy" if state.is_ready else "initializing",
        model_loaded=state.is_ready,
        version=API_VERSION,
        timestamp=datetime.now().isoformat()
    )

@app.get(f"/{API_VERSION}/stats", response_model=StatsResponse)
async def get_stats():
    """Get API statistics"""
    if not state.is_ready:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    return StatsResponse(
        total_questions=state.total_questions,
        uptime_seconds=state.get_uptime(),
        model_name=Config.MODEL_NAME,
        config={
            "chunk_size": Config.CHUNK_SIZE,
            "num_similar_docs": Config.NUM_SIMILAR_DOCS,
            "max_new_tokens": Config.MAX_NEW_TOKENS,
            "use_mmr": Config.USE_MMR
        }
    )

@app.post(f"/{API_VERSION}/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """
    Ask a question about the Bhagavad Gita
    
    Returns a detailed answer with optional source passages
    """
    if not state.is_ready:
        raise HTTPException(
            status_code=503,
            detail="Geeta-GPT is still initializing. Please try again in a few moments."
        )
    
    try:
        # Process question in thread pool
        loop = asyncio.get_event_loop()
        start_time = datetime.now()
        
        answer, sources = await loop.run_in_executor(
            state.executor,
            state.geeta_gpt.answer_question,
            request.question
        )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Increment counter
        state.total_questions += 1
        
        # Format sources
        source_docs = []
        if request.include_sources:
            for doc in sources[:request.max_sources]:
                source_doc = SourceDocument(
                    content=doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content,
                    chapter=doc.metadata.get('chapter'),
                    verse=doc.metadata.get('verse'),
                    reference=f"Chapter {doc.metadata.get('chapter')}, Verse {doc.metadata.get('verse')}" 
                              if doc.metadata.get('chapter') and doc.metadata.get('verse') else None
                )
                source_docs.append(source_doc)
        
        return QuestionResponse(
            answer=answer,
            question=request.question,
            sources=source_docs,
            processing_time=round(processing_time, 2),
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error processing question: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")

@app.get(f"/{API_VERSION}/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Geeta-GPT API",
        "version": API_VERSION,
        "status": "ready" if state.is_ready else "initializing",
        "docs": f"/{API_VERSION}/docs",
        "endpoints": {
            "health": f"/{API_VERSION}/health",
            "ask": f"/{API_VERSION}/ask",
            "stats": f"/{API_VERSION}/stats"
        }
    }

# =============================
# MAIN
# =============================
def main():
    """Run the API server"""
    print("="*70)
    print("GEETA-GPT API SERVER")
    print("="*70)
    print(f"Starting server on http://{API_HOST}:{API_PORT}")
    print(f"API Documentation: http://{API_HOST}:{API_PORT}/{API_VERSION}/docs")
    print("="*70 + "\n")
    
    uvicorn.run(
        app,
        host=API_HOST,
        port=API_PORT,
        log_level="info",
        access_log=True
    )

if __name__ == "__main__":
    main()