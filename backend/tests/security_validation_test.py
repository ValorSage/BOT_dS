import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "backend"))
sys.path.insert(0, str(project_root / "telegram_bot"))

import pytest
from bot_management import validate_bot_token
from utils.validators import validate_url


def test_validate_bot_token_valid():
    assert validate_bot_token("1234567890:AAEbadTokenThatDoesntActuallyExistABC") is True
    assert validate_bot_token("123456:A-Bc_d") is True


def test_validate_bot_token_invalid():
    # Path traversal / SSRF attempts
    assert validate_bot_token("../relative/path") is False
    assert validate_bot_token("123456:../../path") is False
    assert validate_bot_token("123456:AAE@attacker.com") is False
    assert validate_bot_token("short") is False
    assert validate_bot_token("") is False


def test_validate_url_schemes():
    # Valid schemes
    assert validate_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ") is True
    assert validate_url("http://twitter.com/status/123") is True

    # Invalid/dangerous schemes (SSRF, LFI attempts)
    assert validate_url("file:///etc/passwd") is False
    assert validate_url("ftp://example.com/file") is False
    assert validate_url("gopher://example.com") is False
    assert validate_url("php://filter/read=convert.base64-encode/resource=index.php") is False
