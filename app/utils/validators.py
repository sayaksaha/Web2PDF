import ipaddress
import socket
from urllib.parse import urlparse
from fastapi import HTTPException


def validate_url(url: str) -> None:
    """
    Validate URL and protect against SSRF attacks.

    Args:
        url: The URL to validate

    Raises:
        HTTPException: If URL is invalid or blocked
    """
    # Parse the URL
    try:
        parsed = urlparse(url)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid URL format")

    # Check scheme
    if parsed.scheme not in ["http", "https"]:
        raise HTTPException(
            status_code=400, detail="Only http and https schemes are allowed"
        )

    # Check if hostname is present
    if not parsed.hostname:
        raise HTTPException(status_code=400, detail="URL must have a valid hostname")

    hostname = parsed.hostname.lower()

    # Block localhost variations
    if hostname in ["localhost", "127.0.0.1", "0.0.0.0", "[::1]", "::1"]:
        raise HTTPException(
            status_code=400, detail="Access to localhost is not allowed"
        )

    # Resolve hostname to IP and check if it's a private IP
    try:
        ip_address = socket.gethostbyname(hostname)
        ip_obj = ipaddress.ip_address(ip_address)

        # Block private IP ranges
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
            raise HTTPException(
                status_code=400,
                detail="Access to private/internal IP addresses is not allowed",
            )

        # Block reserved IP ranges
        if ip_obj.is_reserved:
            raise HTTPException(
                status_code=400, detail="Access to reserved IP addresses is not allowed"
            )

    except socket.gaierror:
        # DNS resolution failed - let it through, Playwright will handle the error
        pass
    except ValueError:
        # Invalid IP format - shouldn't happen but let Playwright handle it
        pass
