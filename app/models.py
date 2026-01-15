from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional


class ConvertRequest(BaseModel):
    """Request model for URL to PDF conversion."""

    url: str

    @field_validator("url")
    @classmethod
    def validate_url_scheme(cls, v: str) -> str:
        """Validate that URL uses http or https scheme."""
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v


class ErrorResponse(BaseModel):
    """Standardized error response model."""

    error: str
    detail: Optional[str] = None
    status_code: int


class HealthResponse(BaseModel):
    """Health check response model."""

    status: str
    service: str
    version: str = "1.0.0"
