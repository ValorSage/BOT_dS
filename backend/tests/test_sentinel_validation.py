import pytest
import re
from urllib.parse import urlparse

# Import validated regex
from bot_management import TOKEN_REGEX
# Import validated url function
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "telegram_bot"))
from utils.validators import validate_url


def test_token_regex_validation():
    # Valid tokens
    assert TOKEN_REGEX.match("1234567890:AAEbadTokenThatDoesntActuallyExistABC") is not None
    assert TOKEN_REGEX.match("123:abc-ABC_123") is not None

    # Invalid tokens (SSRF / Path traversal / general bad formats)
    assert TOKEN_REGEX.match("../../../path/to/something") is None
    assert TOKEN_REGEX.match("1234567890:AAEbadToken/getMe") is None
    assert TOKEN_REGEX.match("1234567890:AAEbadToken:getMe") is None
    assert TOKEN_REGEX.match("invalid_token") is None
    assert TOKEN_REGEX.match("1234567890") is None
    assert TOKEN_REGEX.match(":AAEbadToken") is None


def test_url_scheme_validation():
    # Valid URLs
    assert validate_url("https://youtube.com/watch?v=123") is True
    assert validate_url("http://x.com/post/123") is True

    # Invalid URLs / Schemes
    assert validate_url("file:///etc/passwd") is False
    assert validate_url("file://localhost/etc/passwd") is False
    assert validate_url("ftp://example.com/file") is False
    assert validate_url("gopher://example.com") is False
    assert validate_url("javascript:alert(1)") is False
