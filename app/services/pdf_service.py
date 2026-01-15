from playwright.async_api import Browser, TimeoutError as PlaywrightTimeout
from fastapi import HTTPException
import logging

from app.utils.validators import validate_url
from app.config import settings

logger = logging.getLogger(__name__)


class PDFService:
    """Service for generating PDFs from web pages using Playwright."""

    def __init__(self, browser: Browser):
        """
        Initialize the PDF service.

        Args:
            browser: Playwright browser instance to use for PDF generation
        """
        self.browser = browser

    async def generate_pdf(self, url: str) -> bytes:
        """
        Generate a PDF from the given URL.

        Args:
            url: The URL of the web page to convert

        Returns:
            PDF file content as bytes

        Raises:
            HTTPException: If URL is invalid or PDF generation fails
        """
        # Validate URL and check for SSRF
        validate_url(url)

        # Create isolated browser context
        context = await self.browser.new_context()
        page = await context.new_page()

        try:
            logger.info(f"Navigating to URL: {url}")

            # Navigate to URL with timeout
            try:
                await page.goto(url, timeout=settings.default_timeout, wait_until="networkidle")
            except PlaywrightTimeout:
                raise HTTPException(
                    status_code=504,
                    detail=f"Timeout while loading page. Maximum timeout is {settings.default_timeout}ms",
                )
            except Exception as e:
                logger.error(f"Error navigating to {url}: {str(e)}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to load page: {str(e)}",
                )

            # Generate PDF with configured options
            try:
                logger.info(f"Generating PDF for URL: {url}")
                pdf_options = {
                    "format": settings.default_pdf_format,
                    "print_background": settings.default_print_background,
                }
                pdf_bytes = await page.pdf(**pdf_options)
                logger.info(f"PDF generated successfully for URL: {url}")
                return pdf_bytes

            except Exception as e:
                logger.error(f"Error generating PDF for {url}: {str(e)}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to generate PDF: {str(e)}",
                )

        finally:
            # Always cleanup the context
            await context.close()
