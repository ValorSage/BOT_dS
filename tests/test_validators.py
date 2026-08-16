import pytest
from telegram_bot.utils.validators import validate_url, is_supported_platform, extract_platform_name, sanitize_filename


def test_validate_url_http_and_https():
    assert validate_url("http://youtube.com/watch?v=abc") is True
    assert validate_url("https://youtube.com/watch?v=abc") is True
    assert validate_url("HTTPS://YOUTUBE.COM/WATCH?V=ABC") is True


def test_validate_url_disallowed_schemes():
    assert validate_url("file://localhost/etc/passwd") is False
    assert validate_url("ftp://example.com/file.mp4") is False
    assert validate_url("gopher://example.com") is False
    assert validate_url("javascript:alert(1)") is False
    assert validate_url("data:text/html;base64,123") is False


def test_validate_url_invalid_formats():
    assert validate_url("not_a_url") is False
    assert validate_url("http://") is False
    assert validate_url("") is False


def test_is_supported_platform():
    assert is_supported_platform("https://www.youtube.com/watch?v=123") is True
    assert is_supported_platform("https://unsupported-site.com/video") is False


def test_extract_platform_name():
    assert extract_platform_name("https://youtu.be/123") == "YouTube"
    assert extract_platform_name("https://unknown.com") is None


def test_sanitize_filename():
    assert sanitize_filename("test/file:name?.mp4") == "testfilename.mp4"
