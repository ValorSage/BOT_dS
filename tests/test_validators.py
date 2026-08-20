import pytest
from utils.validators import validate_url, is_supported_platform, extract_platform_name, sanitize_filename


def test_validate_url_valid_http_and_https():
    """Verify that standard HTTP and HTTPS URLs pass validation."""
    assert validate_url("http://youtube.com/watch?v=12345") is True
    assert validate_url("https://youtube.com/watch?v=12345") is True
    assert validate_url("HTTPS://EXAMPLE.COM/PATH") is True
    assert validate_url("HTTP://LOCALHOST:8000/test") is True


def test_validate_url_rejects_unsafe_schemes():
    """Verify that non-HTTP/HTTPS schemes (file, ftp, gopher, javascript, data, etc.) are rejected."""
    assert validate_url("file:///etc/passwd") is False
    assert validate_url("file://localhost/etc/passwd") is False
    assert validate_url("ftp://example.com/file.txt") is False
    assert validate_url("gopher://example.com") is False
    assert validate_url("javascript:alert(1)") is False
    assert validate_url("data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==") is False
    assert validate_url("dict://example.com") is False
    assert validate_url("ldap://example.com") is False


def test_validate_url_invalid_formats():
    """Verify that malformed or incomplete URLs are rejected."""
    assert validate_url("youtube.com/watch?v=12345") is False
    assert validate_url("http://") is False
    assert validate_url("https://") is False
    assert validate_url("not_a_url") is False
    assert validate_url("") is False


def test_is_supported_platform():
    """Verify platform detection helper."""
    assert is_supported_platform("https://www.youtube.com/watch?v=abc") is True
    assert is_supported_platform("https://unsupported-site.com/video") is False


def test_extract_platform_name():
    """Verify platform name extraction."""
    assert extract_platform_name("https://youtube.com/watch?v=abc") == "YouTube"
    assert extract_platform_name("https://x.com/user/status/123") == "Twitter/X"
    assert extract_platform_name("https://unknown-platform.com") is None


def test_sanitize_filename():
    """Verify filename sanitization removes illegal characters."""
    assert sanitize_filename("test/file:name?.mp4") == "testfilename.mp4"
    assert sanitize_filename("   .  ") == "download"
