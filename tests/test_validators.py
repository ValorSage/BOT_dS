import pytest
try:
    from telegram_bot.utils.validators import validate_url, is_supported_platform, extract_platform_name, sanitize_filename
except ModuleNotFoundError:
    from utils.validators import validate_url, is_supported_platform, extract_platform_name, sanitize_filename


def test_validate_url_valid_http_https():
    assert validate_url("http://youtube.com/watch?v=123") is True
    assert validate_url("https://instagram.com/p/123") is True
    assert validate_url("HTTP://EXAMPLE.COM/PATH") is True
    assert validate_url("HTTPS://EXAMPLE.COM/PATH") is True


def test_validate_url_invalid_schemes():
    # Security: Non-HTTP/HTTPS schemes must be rejected to prevent SSRF or local file access
    assert validate_url("file:///etc/passwd") is False
    assert validate_url("ftp://example.com/file") is False
    assert validate_url("gopher://example.com") is False
    assert validate_url("javascript:alert(1)") is False
    assert validate_url("data:text/html;base64,PHNjcmlwdD4=") is False


def test_validate_url_malformed():
    assert validate_url("not_a_url") is False
    assert validate_url("http://") is False
    assert validate_url("") is False
