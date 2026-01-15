from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from playwright.async_api import async_playwright
import io
import logging

from app.models import ConvertRequest, HealthResponse
from app.services.pdf_service import PDFService
from app.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifespan: initialize and cleanup resources.

    This context manager:
    - Starts Playwright and launches browser on startup
    - Stores browser instance in app state
    - Closes browser and stops Playwright on shutdown
    """
    logger.info("Starting Web2PDF service...")
    logger.info(f"Initializing Playwright browser (headless={settings.headless})...")

    # Startup: Initialize Playwright and browser
    playwright = await async_playwright().start()
    # Try to use system Chrome first, fallback to bundled Chromium
    logger.info("Attempting to launch browser for PDF generation...")
    try:
        # Try system Chrome (more stable on macOS)
        logger.info("Trying system Chrome...")
        browser = await playwright.chromium.launch(
            channel="chrome",
            headless=settings.headless,
            args=[
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--disable-setuid-sandbox",
                "--no-sandbox",
            ]
        )
        logger.info("System Chrome launched successfully")
    except Exception as e:
        # Fallback to bundled Chromium
        logger.warning(f"Failed to launch system Chrome: {e}")
        logger.info("Falling back to bundled Chromium...")
        browser = await playwright.chromium.launch(
            headless=settings.headless,
            args=[
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--disable-setuid-sandbox",
                "--no-sandbox",
            ]
        )
        logger.info("Bundled Chromium launched successfully")

    app.state.browser = browser
    app.state.pdf_service = PDFService(browser)

    logger.info("Web2PDF service started successfully!")
    logger.info(f"Server running on http://{settings.host}:{settings.port}")

    yield

    # Shutdown: Cleanup resources
    logger.info("Shutting down Web2PDF service...")
    await browser.close()
    await playwright.stop()
    logger.info("Web2PDF service shut down successfully!")


# Initialize FastAPI application
app = FastAPI(
    title="Web2PDF Service",
    description="A simple web service to convert web pages to PDF using Playwright",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.

    Returns:
        HealthResponse: Service health status
    """
    return HealthResponse(status="healthy", service="web2pdf", version="1.0.0")


@app.post("/api/v1/convert", response_class=StreamingResponse)
async def convert_to_pdf(request: ConvertRequest):
    """
    Convert a web page to PDF.

    Args:
        request: ConvertRequest containing the URL to convert

    Returns:
        StreamingResponse: PDF file as application/pdf

    Raises:
        HTTPException: If URL is invalid or conversion fails
    """
    logger.info(f"Received conversion request for URL: {request.url}")

    # Get PDF service from app state
    pdf_service = app.state.pdf_service

    # Generate PDF
    pdf_bytes = await pdf_service.generate_pdf(request.url)

    logger.info(f"Successfully converted {request.url} to PDF")

    # Return PDF as streaming response
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": "attachment; filename=webpage.pdf",
            "Content-Type": "application/pdf",
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """
    Handle HTTP exceptions with structured error responses.

    Args:
        request: The request that caused the exception
        exc: The HTTPException that was raised

    Returns:
        JSONResponse: Structured error response
    """
    logger.error(f"HTTP error {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
