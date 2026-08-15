"""Backend tests for Telegram Bot Dashboard"""
import os
import io
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://telegram-dl-3.preview.emergentagent.com').rstrip('/')
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def s():
    return requests.Session()


# ============ BOT MANAGEMENT ============

class TestBotManagement:
    def test_get_bot_config(self, s):
        r = s.get(f"{API}/bot/config", timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is True
        assert "data" in j and isinstance(j["data"], dict)

    def test_bot_status_no_token(self, s):
        # Clear token first via direct mongo? Instead check current status - may be true/false
        r = s.get(f"{API}/bot/status", timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is True
        assert "connected" in j["data"]

    def test_test_token_short_invalid(self, s):
        r = s.post(f"{API}/bot/test-token", json={"bot_token": "short"}, timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is False
        assert "message" in j

    def test_test_token_malformed_pattern(self, s):
        # Invalid pattern format (e.g., path traversal or non-numeric prefix)
        r = s.post(f"{API}/bot/test-token", json={"bot_token": "../invalid_token_pattern_here"}, timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is False
        assert "message" in j

    def test_config_update_malformed_token_rejected(self, s):
        # Malformed token in config update should return HTTP 400
        r = s.post(f"{API}/bot/config", json={"bot_token": "../invalid_token_pattern_here"}, timeout=15)
        assert r.status_code == 400

    def test_test_token_fake_wellformatted(self, s):
        r = s.post(f"{API}/bot/test-token",
                   json={"bot_token": "1234567890:AAEbadTokenThatDoesntActuallyExistABC"},
                   timeout=30)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is False
        # Should mention Unauthorized or similar Telegram error
        assert "message" in j

    def test_upload_image_valid_png(self, s):
        # Minimal 1x1 PNG
        png = bytes.fromhex(
            "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
            "890000000d49444154789c626001000000050001a5f645400000000049454e44ae426082"
        )
        files = {"file": ("test.png", png, "image/png")}
        r = s.post(f"{API}/bot/upload-image", files=files, timeout=15)
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["success"] is True
        assert j["data"]["image"].startswith("data:image/png;base64,")

    def test_upload_image_non_image_rejected(self, s):
        files = {"file": ("test.txt", b"hello", "text/plain")}
        r = s.post(f"{API}/bot/upload-image", files=files, timeout=15)
        assert r.status_code == 400

    def test_upload_image_svg_rejected(self, s):
        # SVG can contain scripts (Stored XSS) and should be rejected
        svg = b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>"
        files = {"file": ("test.svg", svg, "image/svg+xml")}
        r = s.post(f"{API}/bot/upload-image", files=files, timeout=15)
        assert r.status_code == 400

    def test_config_update_unsafe_image_prefix_rejected(self, s):
        # Unsafe prefix (e.g. text/html) should be rejected to prevent XSS / malicious data URIs
        r = s.post(f"{API}/bot/config", json={
            "bot_token": "1234567890:AAEbadTokenThatDoesntActuallyExistABC",
            "bot_image": "data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg=="
        }, timeout=15)
        assert r.status_code == 400

    def test_post_config_without_token(self, s):
        # First clear any stored token by checking - if config has token stored from prior tests, this may pass.
        # Use empty update; endpoint reads existing config token.
        # To simulate "no token stored", we can send an obviously bad token in payload and expect Telegram to fail (400).
        r = s.post(f"{API}/bot/config", json={}, timeout=15)
        # If DB has no token, should be 400 "Bot Token مطلوب". If has token, may be 400 for invalid token.
        assert r.status_code == 400

    def test_sync_from_telegram_no_token(self, s):
        # This depends on stored token; if stored, may return 400 with "Unauthorized". Either way it should be 400.
        r = s.post(f"{API}/bot/sync-from-telegram", timeout=15)
        assert r.status_code == 400


# ============ MONITORING ============

class TestMonitoring:
    def test_system(self, s):
        r = s.get(f"{API}/monitoring/system", timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is True
        d = j["data"]
        assert isinstance(d["services"], list)
        assert "total_gb" in d["disk"] and "used_gb" in d["disk"] and "percent_used" in d["disk"]
        assert "total_mb" in d["memory"] and "used_mb" in d["memory"] and "percent_used" in d["memory"]
        assert "active_downloads" in d["temp_files"]
        assert "total_size_mb" in d["temp_files"]
        assert "sessions" in d["temp_files"]

    def test_services(self, s):
        r = s.get(f"{API}/monitoring/services", timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is True
        assert isinstance(j["data"], list)

    def test_downloads(self, s):
        r = s.get(f"{API}/monitoring/downloads", timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is True
        assert "active_downloads" in j["data"]
        assert "sessions" in j["data"]

    def test_downloads_history(self, s):
        r = s.get(f"{API}/monitoring/downloads/history", timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is True

    def test_downloads_history_invalid_limits(self, s):
        # Limit > 100 or < 1 should be rejected to prevent Denial of Service or invalid queries
        r_large = s.get(f"{API}/monitoring/downloads/history?limit=101", timeout=15)
        assert r_large.status_code == 400

        r_small = s.get(f"{API}/monitoring/downloads/history?limit=0", timeout=15)
        assert r_small.status_code == 400

    def test_stop_backend_forbidden(self, s):
        r = s.post(f"{API}/monitoring/services/backend/stop", timeout=15)
        assert r.status_code == 400

    def test_restart_frontend_allowed(self, s):
        r = s.post(f"{API}/monitoring/services/frontend/restart", timeout=30)
        # Should succeed (200) - just restarts frontend
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["success"] is True

    def test_service_whitelist(self, s):
        r = s.post(f"{API}/monitoring/services/notallowed/restart", timeout=15)
        assert r.status_code == 400

    def test_action_whitelist(self, s):
        r = s.post(f"{API}/monitoring/services/backend/notallowed", timeout=15)
        assert r.status_code == 400

    def test_cleanup(self, s):
        r = s.post(f"{API}/monitoring/cleanup", timeout=15)
        assert r.status_code == 200
        j = r.json()
        assert j["success"] is True
