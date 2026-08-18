from utils.validators import validate_url, is_supported_platform, extract_platform_name, sanitize_filename


def test_validate_url_valid_schemes():
    assert validate_url("http://youtube.com/watch?v=123") is True
    assert validate_url("https://youtube.com/watch?v=123") is True


def test_validate_url_disallowed_schemes():
    assert validate_url("file:///etc/passwd") is False
    assert validate_url("ftp://example.com/file.txt") is False
    assert validate_url("gopher://example.com") is False
    assert validate_url("javascript:alert(1)") is False
    assert validate_url("data:text/html;base64,1234") is False


def test_validate_url_invalid_urls():
    assert validate_url("not_a_url") is False
    assert validate_url("") is False
    assert validate_url("http://") is False


def test_sanitize_filename():
    assert sanitize_filename("test/file:name?.mp4") == "testfilename.mp4"
