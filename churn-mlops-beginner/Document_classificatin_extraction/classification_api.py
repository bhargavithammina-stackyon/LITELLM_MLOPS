# this api contains only classification & extraction api which contains paddle ocr and easy ocr and bart base mnli model 
"""
classification_api.py - Document Classification FastAPI Service
#Classification API (Port 8001): Document classification only
Standalone FastAPI application for document type classification.

Features:
    1. Document Classification
       - BART-base zero-shot model for 18+ document types
       - Hybrid ML + keyword matching approach
       - Performance: <3 seconds end-to-end

    2. Text Extraction (OCR)
       - Multiple OCR engines support for document text extraction
       - Quality assessment and confidence scoring
       - Supports: PDF, Images (PNG, JPG, etc.), Text files

    3. Classification Logging
       - Detailed classification metrics and results
       - Document type detection and confidence scores
       - Processing performance tracking
       - Never logs document content or PII/PHI/PCI data

Security & Privacy:
    - Never logs document content
    - Never logs PII/PHI/PCI values
    - Logs only: (1) metadata, (2) classification results, (3) processing metrics
    
Performance Targets:
    - Single document: 2-3 seconds
    - Classification cache: <50ms for repeated documents

Version: 1.0 (Classification-Focused)
Author: Document Classification Service
"""

import logging
import logging.handlers
import warnings
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import os
from dotenv import load_dotenv

# ⚡ Suppress verbose logging from heavy libraries
warnings.filterwarnings('ignore')
logging.getLogger('transformers').setLevel(logging.ERROR)
logging.getLogger('transformers.tokenization_utils_base').setLevel(logging.ERROR)
logging.getLogger('transformers.modeling_utils').setLevel(logging.ERROR)
logging.getLogger('huggingface_hub').setLevel(logging.ERROR)
logging.getLogger('huggingface_hub.file_download').setLevel(logging.ERROR)
logging.getLogger('urllib3').setLevel(logging.ERROR)
logging.getLogger('httpx').setLevel(logging.WARNING)

# Load environment variables
load_dotenv()

# =============================================================================
# LOGGING CONFIGURATION - CLASSIFICATION FOCUSED
# =============================================================================

def setup_classification_logging() -> logging.Logger:
    """
    Configure logging system for document classification.
    
    Features:
    1. Console output (INFO level) - for monitoring
    2. File logging (DEBUG level) - detailed diagnostics
    3. Date-based log rotation - organized logs
    4. Classification-only focus
    5. Centralized root logger - prevents duplicate logs
    
    Log Levels:
    - INFO: Classification results, successful processing
    - DEBUG: Classification algorithm details, extraction status
    - WARNING: Fallbacks, low confidence results
    - ERROR: Classification failures, exceptions
    
    Critical Rule: Never log:
    - Document content
    - Extracted text
    - PII/PHI/PCI values
    
    Safe to log:
    - Document type (e.g., "invoice", "contract")
    - Confidence scores
    - Processing time
    - File metadata (name, size, type)
    - Classification method (ML or keyword-based)
    
    Returns:
        logging.Logger: Configured root logger instance
    """
    # Create logs directory if needed
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Use ROOT logger to avoid duplicates
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Remove all existing handlers to prevent duplicates
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # ============================================================================
    # Format 1: Console (readable, classification summary)
    # ============================================================================
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - [%(levelname)s] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    root_logger.addHandler(console_handler)
    
    # ============================================================================
    # Format 2: File (detailed classification logs)
    # ============================================================================
    log_filename = logs_dir / f"classification_{datetime.now().strftime('%Y-%m-%d')}.log"
    
    try:
        file_handler = logging.FileHandler(log_filename, mode='a', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        detailed_format = logging.Formatter(
            '%(asctime)s - %(name)s - [%(funcName)s:%(lineno)d] - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(detailed_format)
        root_logger.addHandler(file_handler)
    except Exception as e:
        console_handler.stream.write(f"⚠️  Could not create file handler: {e}\n")
    
    return logging.getLogger(__name__)


# Initialize logging FIRST (before any other imports that might log)
logger = setup_classification_logging()
logger.info("=" * 80)
logger.info(f"🚀 DOCUMENT CLASSIFICATION API STARTED - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
logger.info("=" * 80)

from fastapi import FastAPI, Request, HTTPException, UploadFile, File, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
import uvicorn
import time

# Try relative imports first (when run as package), fall back to absolute
try:
    from .extractor import extract_text
    from .classifier import classify_text
except ImportError:
    from extractor import extract_text
    from classifier import classify_text

# =============================================================================
# UTILITY FUNCTIONS - SAFE LOGGING
# =============================================================================

def _safe_log_message(message: str, level: str = "info") -> None:
    """
    Log message safely - ensures no PII/PHI/PCI values are logged.
    
    Use this function for any message that might contain sensitive data.
    This function validates that the message doesn't contain common
    credential patterns before logging.
    
    Args:
        message (str): Message to log (should NOT contain sensitive values)
        level (str): Log level ('info', 'warning', 'error', 'debug')
        
    Returns:
        None
        
    Security Note:
        - Never logs: passwords, tokens, secrets, API keys
        - Always logs: metadata, status, document types, counts
        
    Example:
        _safe_log_message("Classified document as invoice (95% confidence", "info")
    """
    try:
        # Validate message doesn't contain common PII patterns
        if any(pattern in message.lower() for pattern in ['password', 'token', 'secret', 'key=']):
            logger.warning("🔒 Suspicious message detected - possible credential leak attempt")
            return
        
        log_func = getattr(logger, level.lower(), logger.info)
        log_func(message)
    except Exception as e:
        logger.error(f"Error in safe logging: {type(e).__name__}")


def log_and_flush(level: str, message: str) -> None:
    """
    Log a message and immediately flush all handlers.
    
    Use this for critical operations where you need immediate log output
    to both console and file for real-time visibility.
    
    Args:
        level (str): Log level - 'info', 'warning', 'error', 'debug'
        message (str): Message to log (should not contain sensitive data)
        
    Returns:
        None
        
    Example:
        log_and_flush("info", "Starting document classification...")
    """
    try:
        log_func = getattr(logger, level.lower(), logger.info)
        log_func(message)
        
        # Flush all handlers for real-time visibility
        for handler in logger.handlers:
            handler.flush()
    except Exception as e:
        logger.error(f"Error in log_and_flush: {type(e).__name__}: {str(e)}")


# =============================================================================
# DOCUMENT TYPE CONSTANTS
# =============================================================================

SUPPORTED_FILE_TYPES = {
    'txt': 'Text File',
    'pdf': 'PDF Document',
    'jpg': 'JPEG Image',
    'jpeg': 'JPEG Image',
    'png': 'PNG Image',
    'bmp': 'BMP Image',
    'gif': 'GIF Image',
    'webp': 'WebP Image',
}

# Default candidate labels for classification
# These are the document types that the classifier can detect
DEFAULT_CANDIDATE_LABELS = [
    "invoice", "receipt", "contract", "agreement", "proposal",
    "report", "memo", "letter", "email", "identity_document",
    "financial_statement", "tax_document", "medical_record", "prescription",
    "order_form", "purchase_order", "shipping_label", "warranty",
    "insurance_document", "policy", "application_form", "certificate",
    "statement", "brochure", "newsletter", "advertisement"
]


# =============================================================================
# PYDANTIC MODELS FOR REQUEST/RESPONSE
# =============================================================================

class ClassificationConfig(BaseModel):
    """Configuration for document classification"""
    confidence_threshold: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Minimum confidence score (0-1) to consider a classification valid"
    )
    classification_method: str = Field(
        default="Auto (ML First)",
        description="Classification method: 'Auto (ML First)', 'ML Only', or 'Keyword Only'"
    )
    candidate_labels: Optional[List[str]] = Field(
        default=None,
        description="Custom list of document types to classify against. If None, uses defaults."
    )


class ClassificationResponse(BaseModel):
    """Response model for classification results"""
    status_code: int
    message: str
    timestamp: str
    file_info: Dict
    text_length: int
    extracted_text: str
    classification: Dict
    processing_metrics: Dict


# =============================================================================
# TEXT EXTRACTION FROM FILES
# =============================================================================

def extract_text_from_file(file_path: str, file_type: str) -> tuple:
    """
    Extract text from uploaded file using appropriate method.
    
    Supported file types:
    - Text files (.txt): Direct read
    - PDF files (.pdf): PyPDF2 extraction
    - Images (.jpg, .png, etc.): OCR via PaddleOCR/EasyOCR
    
    Args:
        file_path (str): Path to temporary file
        file_type (str): File extension (lowercase, without dot)
        
    Returns:
        tuple: (extracted_text, success_bool, detail_message)
    """
    logger.debug(f"extract_text_from_file called: type={file_type}, path={file_path}")
    
    try:
        extracted_text = extract_text(file_path)
        
        if extracted_text:
            logger.info(f"✓ Text extraction successful for .{file_type}: {len(extracted_text)} chars")
            return extracted_text, True, "Text extraction successful"
        else:
            error_msg = f"No text extracted from .{file_type} file"
            logger.warning(f"✗ {error_msg}")
            return "", False, error_msg
        
    except Exception as e:
        error_msg = f"Error extracting text from {file_type} file: {e}"
        logger.error(error_msg, exc_info=True)
        return "", False, error_msg


# =============================================================================
# FastAPI APPLICATION INITIALIZATION
# =============================================================================

app = FastAPI(
    title="Document Classification API",
    description="Specialized FastAPI service for document type classification",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# Add CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("FastAPI application initialized with CORS middleware")


# =============================================================================
# HEALTH CHECK ENDPOINTS
# =============================================================================

@app.get("/", response_class=HTMLResponse, tags=["Health"])
async def root():
    """
    Root endpoint - API status and documentation page.
    
    Provides a simple HTML status page showing the API is operational
    and links to documentation endpoints.
    """
    html_content = """
    <html>
        <head>
            <title>Document Classification API</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
                .container { max-width: 800px; margin: 0 auto; }
                .status { background-color: #d4edda; border: 1px solid #c3e6cb; padding: 15px; border-radius: 4px; margin-bottom: 20px; }
                .info { background-color: #e2e3e5; padding: 10px; margin: 10px 0; border-radius: 4px; }
                h1 { color: #28a745; }
                code { background-color: #f0f0f0; padding: 2px 6px; border-radius: 3px; }
                ul { line-height: 1.8; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>✓ Document Classification API Running</h1>
                <div class="status">
                    <p><strong>Status:</strong> ✓ Operational</p>
                    <p><strong>Version:</strong> 1.0.0</p>
                    <p><strong>Purpose:</strong> Document Type Classification Service</p>
                    <p><strong>Port:</strong> 8001</p>
                </div>
                <div class="info">
                    <h3>🔗 Available Endpoints:</h3>
                    <ul>
                        <li><code>POST /classify-document</code> - Classify single document</li>
                        <li><code>POST /classify-batch</code> - Classify multiple documents</li>
                        <li><code>GET /health</code> - Service health status</li>
                        <li><code>GET /api/document-types</code> - Get supported document types</li>
                        <li><code>GET /api/supported-types</code> - Get supported file types</li>
                        <li><code>GET /docs</code> - Interactive API documentation (Swagger UI)</li>
                        <li><code>GET /openapi.json</code> - OpenAPI schema</li>
                    </ul>
                </div>
                <div class="info">
                    <h3>📖 Documentation:</h3>
                    <p><a href="/docs">Swagger UI Documentation</a> | <a href="/redoc">ReDoc Documentation</a></p>
                </div>
            </div>
        </body>
    </html>
    """
    return html_content


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint with comprehensive status information.
    
    Returns:
        JSON with service status, version, and timestamp
    """
    logger.debug("Health check request received")
    return {
        "status_code": status.HTTP_200_OK,
        "message": "Service is operational",
        "status": "healthy",
        "service": "Document Classification API",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "details": "Service is operational and ready for document classification"
    }


# =============================================================================
# MAIN CLASSIFICATION ENDPOINT
# =============================================================================

@app.post("/classify-document", tags=["Classification"], response_model=ClassificationResponse)
async def classify_document(
    file: UploadFile = File(...),
    confidence_threshold: float = 0.05,
    classification_method: str = "Auto (ML First)"
):
    """
    Classify a document by uploading a file.
    
    Supports:
    - Text files (.txt)
    - PDF documents (.pdf)
    - Images (.jpg, .png, .bmp, .gif, .webp) with OCR
    
    The document text is extracted and then classified into document types
    using a hybrid ML and keyword-based approach.
    
    Query Parameters:
    - confidence_threshold: Minimum confidence (0-1) for classification
    - classification_method: Method to use ('Auto (ML First)', 'ML Only', 'Keyword Only')
    
    Returns:
    - status_code: HTTP status code (200 for success)
    - message: Operation result message
    - timestamp: ISO format timestamp
    - extracted_text: Full text extracted from the document
    - classification: Classification result with label, confidence, and method
    - file_info: Information about the uploaded file
    - processing_metrics: Time and performance metrics
    
    Raises:
        HTTPException: 400 for invalid file, 401 for auth, 413 for oversized file, 500 for server error
    """
    temp_path = None
    start_time = time.time()
    
    try:
        # ──────────────────────────── INPUT VALIDATION ────────────────────────────
        log_and_flush("info", f"📤 File upload initiated: {file.filename if file.filename else 'unknown'}")
        
        try:
            if not file.filename:
                logger.warning("❌ File upload failed: No filename provided")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No filename provided"
                )
            
            # Get file extension
            file_ext = Path(file.filename).suffix.lstrip('.').lower()
            allowed_types = list(SUPPORTED_FILE_TYPES.keys())
            
            if file_ext not in allowed_types:
                logger.warning(f"❌ Unsupported file type: .{file_ext}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported file type: .{file_ext}. Allowed: {', '.join(allowed_types)}"
                )
            
            # Check file size (max 25MB)
            file_size = len(await file.read())
            await file.seek(0)
            MAX_SIZE_BYTES = 25 * 1024 * 1024
            
            if file_size > MAX_SIZE_BYTES:
                logger.warning(f"❌ File too large: {file_size / 1024 / 1024:.1f}MB (max 25MB)")
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File too large: {file_size / 1024 / 1024:.1f}MB. Maximum: 25MB"
                )
            
            logger.info(f"✓ File validation passed: {file.filename} ({file_size / 1024:.1f}KB, type: {file_ext.upper()})")
        
        except HTTPException:
            raise
        except Exception as val_err:
            logger.error(f"❌ File validation error: {val_err}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File validation failed: {str(val_err)}"
            )
        
        # ──────────────────────────── FILE SAVE & EXTRACTION ────────────────────────────
        try:
            # Save file temporarily
            with tempfile.NamedTemporaryFile(suffix=f'.{file_ext}', delete=False) as tmp:
                contents = await file.read()
                tmp.write(contents)
                temp_path = tmp.name
            
            logger.info(f"✓ File saved temporarily: {temp_path}")
            
            # Extract text
            logger.info(f"🔍 Starting text extraction for {file.filename}...")
            extracted_text, extraction_success, extraction_detail = extract_text_from_file(temp_path, file_ext)
            
            logger.info(f"Extraction status: success={extraction_success}, detail='{extraction_detail}'")
            
            if not extracted_text or not extracted_text.strip():
                logger.error(f"❌ No text extracted from {file.filename}: {extraction_detail}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No text could be extracted from the document. {extraction_detail}"
                )
            
            text_length = len(extracted_text)
            logger.info(f"✓ Text extraction successful: {text_length} characters extracted")
            
            # Validate minimum text length
            if text_length < 10:
                logger.warning(f"⚠️  Extracted text very short ({text_length} chars) - classification may be unreliable")
        
        except HTTPException:
            raise
        except Exception as extract_err:
            logger.error(f"❌ Text extraction error: {extract_err}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Text extraction failed: {str(extract_err)}"
            )
        
        # ──────────────────────────── CLASSIFICATION ────────────────────────────
        try:
            logger.info(f"📊 Starting classification for {file.filename} ({text_length} chars)...")
            
            classification_result = classify_text(
                text=extracted_text,
                candidate_labels=None,
                confidence_threshold=confidence_threshold,
                classification_method=classification_method
            )
            
            logger.info(
                f"✓ Classification complete: {classification_result['label']} "
                f"({classification_result['confidence']:.2%}) using method: {classification_result.get('method', 'unknown')}"
            )
        
        except Exception as class_err:
            logger.error(f"❌ Classification failed for {file.filename}: {class_err}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Document classification failed: {str(class_err)}. Please check server logs for details."
            )
        
        # ──────────────────────────── CALCULATE METRICS ────────────────────────────
        processing_time = time.time() - start_time
        
        # ──────────────────────────── RETURN RESULTS ────────────────────────────
        response = ClassificationResponse(
            status_code=status.HTTP_200_OK,
            message="Document classified successfully",
            timestamp=datetime.now(timezone.utc).isoformat(),
            file_info={
                "filename": file.filename,
                "file_type": SUPPORTED_FILE_TYPES.get(file_ext, file_ext.upper()),
                "size_bytes": file_size,
                "size_kb": round(file_size / 1024, 2)
            },
            extracted_text=extracted_text,
            text_length=text_length,
            classification=classification_result,
            processing_metrics={
                "extraction_time_ms": extraction_detail,
                "total_time_seconds": round(processing_time, 2),
                "classification_method": classification_result.get('method', 'unknown'),
                "confidence_score": classification_result['confidence']
            }
        )
        
        logger.info(f"✓✓ Document processing completed successfully for {file.filename} ({processing_time:.2f}s)")
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Unexpected error in classify_document: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )
    
    finally:
        # Clean up temporary file
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
                logger.debug(f"Cleaned up temporary file: {temp_path}")
            except Exception as cleanup_err:
                logger.warning(f"Failed to clean up temporary file {temp_path}: {cleanup_err}")


# =============================================================================
# BULK CLASSIFICATION ENDPOINT
# =============================================================================

@app.post("/classify-batch", tags=["Classification"])
async def classify_batch(
    files: List[UploadFile] = File(...),
    confidence_threshold: float = 0.05,
    classification_method: str = "Auto (ML First)"
):
    """
    Classify multiple documents in a single batch request.
    
    Accepts up to 10 files for batch classification.
    Each file is processed independently.
    
    Parameters:
    - files: Multiple document files
    - confidence_threshold: Minimum confidence (default: 0.05)
    - classification_method: Classification method (default: 'Auto (ML First)')
    
    Returns:
        Batch processing results with status_code, message, timing, and per-file results
    
    Raises:
        HTTPException: 400 if too many files, 401 for auth error, 500 for server error
    """
    start_time = time.time()
    
    logger.info(f"📤 Batch classification initiated: {len(files)} files")
    
    if len(files) > 10:
        logger.warning(f"❌ Batch too large: {len(files)} files (max 10)")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many files: {len(files)}. Maximum: 10 files per batch"
        )
    
    results = []
    successful = 0
    failed = 0
    
    for idx, file in enumerate(files, 1):
        try:
            logger.info(f"Processing batch file {idx}/{len(files)}: {file.filename}")
            
            # Reuse single file classification logic
            temp_path = None
            try:
                file_ext = Path(file.filename).suffix.lstrip('.').lower()
                
                # Save temporarily
                with tempfile.NamedTemporaryFile(suffix=f'.{file_ext}', delete=False) as tmp:
                    contents = await file.read()
                    tmp.write(contents)
                    temp_path = tmp.name
                
                # Extract and classify
                extracted_text, extraction_success, _ = extract_text_from_file(temp_path, file_ext)
                
                if extracted_text.strip():
                    classification_result = classify_text(
                        text=extracted_text,
                        candidate_labels=None,
                        confidence_threshold=confidence_threshold,
                        classification_method=classification_method
                    )
                    
                    results.append({
                        "filename": file.filename,
                        "status_code": status.HTTP_200_OK,
                        "status": "success",
                        "classification": classification_result
                    })
                    successful += 1
                    logger.info(f"✓ Batch file {idx} classified: {classification_result['label']}")
                else:
                    results.append({
                        "filename": file.filename,
                        "status_code": status.HTTP_400_BAD_REQUEST,
                        "status": "failed",
                        "error": "No text could be extracted"
                    })
                    failed += 1
            
            finally:
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except:
                        pass
        
        except Exception as e:
            logger.error(f"Error processing batch file {idx}: {e}")
            results.append({
                "filename": file.filename,
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "status": "failed",
                "error": str(e)
            })
            failed += 1
    
    total_time = time.time() - start_time
    logger.info(f"✓ Batch processing complete: {successful} succeeded, {failed} failed ({total_time:.2f}s)")
    
    return {
        "status_code": status.HTTP_200_OK,
        "message": f"Batch processing complete: {successful} succeeded, {failed} failed",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "batch_stats": {
            "total_files": len(files),
            "successful": successful,
            "failed": failed,
            "processing_time_seconds": round(total_time, 2)
        },
        "results": results
    }


# =============================================================================
# INFORMATION ENDPOINTS
# =============================================================================

@app.get("/api/supported-types", tags=["Information"])
async def get_supported_types():
    """
    Get list of supported file types for classification.
    
    Returns:
        JSON with file type information and status code
    """
    logger.info("Supported file types requested")
    return {
        "status_code": status.HTTP_200_OK,
        "message": "Supported file types retrieved successfully",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "supported_types": SUPPORTED_FILE_TYPES,
        "total_types": len(SUPPORTED_FILE_TYPES)
    }


@app.get("/api/document-types", tags=["Information"])
async def get_document_types():
    """
    Get list of document types that can be classified.
    
    Returns:
        JSON with document type information and status code
    """
    logger.info("Document types requested")
    return {
        "status_code": status.HTTP_200_OK,
        "message": "Document types available for classification",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "document_types": DEFAULT_CANDIDATE_LABELS,
        "total_types": len(DEFAULT_CANDIDATE_LABELS)
    }


# =============================================================================
# APPLICATION STARTUP & SHUTDOWN
# =============================================================================

@app.on_event("startup")
async def startup_event():
    """
    Startup event - Initialize resources and log application start.
    
    Runs once when the FastAPI application starts.
    Logs initialization details for monitoring and debugging.
    """
    logger.info("=" * 80)
    logger.info("🚀 APPLICATION STARTUP")
    logger.info("=" * 80)
    logger.info(f"⏰ Startup Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"📋 Service: Document Classification API")
    logger.info(f"📌 Version: 1.0.0")
    logger.info(f"🔌 Configuration loaded successfully")
    logger.info("=" * 80)


@app.on_event("shutdown")
async def shutdown_event():
    """
    Shutdown event - Cleanup resources and log application termination.
    
    Runs once when the FastAPI application shuts down.
    Logs shutdown details for monitoring and debugging.
    """
    logger.info("=" * 80)
    logger.info("🛑 APPLICATION SHUTDOWN")
    logger.info("=" * 80)
    logger.info(f"⏰ Shutdown Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)


# =============================================================================
# ERROR HANDLERS
# =============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler - catches all unhandled exceptions.
    
    Provides consistent error responses and logs all exceptions
    for debugging and monitoring.
    
    Args:
        request: The incoming request
        exc: The exception that was raised
        
    Returns:
        JSONResponse with error details and status code
    """
    logger.error(f"🔴 Unhandled exception: {type(exc).__name__}: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": "Internal server error",
            "error_type": type(exc).__name__,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "detail": "An unexpected error occurred. Please check server logs for details."
        }
    )


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    """
    Run the Document Classification API server.
    
    Configuration (from environment variables):
    - HOST: Server host address (default: 0.0.0.0)
    - PORT: Server port (default: 8001)
    - RELOAD: Enable auto-reload on code changes (default: False)
    
    To run:
        python classification_api.py
        
    To run with custom port:
        PORT=8002 python classification_api.py
        
    To run with multiple workers (production):
        PORT=8001 uvicorn classification_api:app --workers 4 --reload False
    """
    port = int(os.getenv("PORT", 8001))
    host = os.getenv("HOST", "0.0.0.0")
    reload = os.getenv("RELOAD", "False").lower() == "true"
    
    logger.info(f"Starting Document Classification API server on {host}:{port}")
    logger.info(f"Configuration: reload={reload}")
    
    uvicorn.run(
        "classification_api:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
        log_config=None  # Use our custom logging setup
    )
