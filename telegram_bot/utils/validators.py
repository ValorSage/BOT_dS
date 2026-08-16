import re
from urllib.parse import urlparse
from typing import Optional
from config.constants import SUPPORTED_PLATFORMS


def validate_url(url: str) -> bool:
    """
    Validate if string is a valid HTTP/HTTPS URL
    
    Args:
        url: URL string to validate
        
    Returns:
        True if valid URL with http/https scheme, False otherwise
    """
    try:
        result = urlparse(url)
        # Security: Strictly restrict scheme to http or https to prevent SSRF and protocol exploitation (e.g. file://)
        allowed_schemes = ('http', 'https')
        return bool(result.scheme and result.netloc and result.scheme.lower() in allowed_schemes)
    except Exception:
        return False


def is_supported_platform(url: str) -> bool:
    """
    Check if URL is from a supported platform
    
    Args:
        url: URL to check
        
    Returns:
        True if platform is supported, False otherwise
    """
    url_lower = url.lower()
    return any(platform in url_lower for platform in SUPPORTED_PLATFORMS)


def extract_platform_name(url: str) -> Optional[str]:
    """
    Extract platform name from URL
    
    Args:
        url: URL to extract platform from
        
    Returns:
        Platform name or None
    """
    url_lower = url.lower()
    
    if 'youtube.com' in url_lower or 'youtu.be' in url_lower:
        return 'YouTube'
    elif 'twitter.com' in url_lower or 'x.com' in url_lower:
        return 'Twitter/X'
    elif 'facebook.com' in url_lower or 'fb.watch' in url_lower:
        return 'Facebook'
    elif 'instagram.com' in url_lower:
        return 'Instagram'
    elif 'tiktok.com' in url_lower:
        return 'TikTok'
    elif 'vimeo.com' in url_lower:
        return 'Vimeo'
    elif 'dailymotion.com' in url_lower:
        return 'Dailymotion'
    elif 'reddit.com' in url_lower:
        return 'Reddit'
    elif 'twitch.tv' in url_lower:
        return 'Twitch'
    
    return None


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Remove leading/trailing spaces and dots
    filename = filename.strip('. ')
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]
    return filename or 'download'
