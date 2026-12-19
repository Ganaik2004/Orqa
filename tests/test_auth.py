import base64
import hashlib
import hmac

from orqa.daemon.auth import BROWSER_TTL_MS, AuthState, TokenScope, VerifyReason, mint_token, new_secret, now_ms, verify_token


def _hand_sign(text: bytes, secret: str) -> str:
    """Sign raw payload bytes with the daemon's own recipe (for
forged-shape cards)."""
    b64 = base64.urlsafe_b64encode(text).decode().rstrip("=")
    sig = hmac.new(secret.encode(), b64.encode(),
hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def test_new_secret_is_64_hex_chars():
    secret = new_secret()
    assert len(secret) == 64
    assert all(c in "0123456789abcdef" for c in secret)


def test_new_secret_is_different_every_time():
    assert new_secret() != new_secret()


def test_mint_token_has_two_parts_joined_by_a_dot():
    parts = mint_token(TokenScope.CLI, new_secret()).split(".")
    assert len(parts) == 2


def test_verify_returns_payload_for_a_valid_cli_token():
    secret = new_secret()
    result = verify_token(mint_token(TokenScope.CLI, secret), secret, browser_epoch=0)
    assert result.ok is True
    assert result.payload["scope"] == "cli"
    assert "exp" not in result.payload


def test_verify_returns_payload_for_a_valid_browser_token():
    secret = new_secret()
    result = verify_token(
        mint_token(TokenScope.BROWSER, secret, browser_epoch=2), secret, browser_epoch=2
    )
    assert result.ok is True
    assert result.payload["scope"] == "browser"
    assert result.payload["epoch"] == 2
    assert result.payload["exp"] is not None


def test_verify_rejects_a_token_signed_with_a_different_secret():
    token = mint_token(TokenScope.CLI, new_secret())
    result = verify_token(token, new_secret(), browser_epoch=0)
    assert result.reason == VerifyReason.INVALID_SIGNATURE


def test_verify_rejects_tampered_payload():
    secret = new_secret()
    token = mint_token(TokenScope.CLI, secret)
    payload_b64, sig = token.split(".")
    forged_b64 = base64.urlsafe_b64encode(b'{"iat":1,"scope":"cli"}' ).decode().rstrip("=")
    result = verify_token(f"{forged_b64}.{sig}", secret, browser_epoch=0)
    assert result.reason == VerifyReason.INVALID_SIGNATURE


def test_verify_rejects_a_token_with_no_dot():
    result = verify_token("no-dot-here", new_secret(), browser_epoch=0)
    assert result.reason == VerifyReason.MALFORMED


def test_verify_rejects_payload_that_is_not_json():
    secret = new_secret()
    result = verify_token(_hand_sign(b"hello world", secret), secret, browser_epoch=0)
    assert result.reason == VerifyReason.MALFORMED


def test_verify_rejects_payload_that_is_json_but_not_a_dict():
    secret = new_secret()
    result = verify_token(_hand_sign(b"[1,2,3]", secret), secret, browser_epoch=0)
    assert result.reason == VerifyReason.MALFORMED


def test_expired_browser_token_is_refused_with_expired_reason():
    secret = new_secret()
    token = mint_token(TokenScope.BROWSER, secret, browser_epoch=0, exp_ms=now_ms() - 1000)
    result = verify_token(token, secret, browser_epoch=0)
    assert result.reason == VerifyReason.EXPIRED


def test_browser_token_with_wrong_epoch_is_refused():
    secret = new_secret()
    token = mint_token(TokenScope.BROWSER, secret, browser_epoch=3)
    result = verify_token(token, secret, browser_epoch=4)
    assert result.reason == VerifyReason.EPOCH_MISMATCH


def test_browser_token_missing_exp_is_malformed():
    secret = new_secret()
    token = _hand_sign(b'{"iat":1,"scope":"browser","epoch":0}',
secret)
    result = verify_token(token, secret, browser_epoch=0)
    assert result.reason == VerifyReason.MALFORMED


def test_cli_token_carrying_exp_is_malformed():
    secret = new_secret()
    token = _hand_sign(b'{"iat":1,"scope":"cli","exp":9999999999999}', secret)
    result = verify_token(token, secret, browser_epoch=0)
    assert result.reason == VerifyReason.MALFORMED


def test_cli_token_is_not_affected_by_epoch():
    secret = new_secret()
    result = verify_token(mint_token(TokenScope.CLI, secret), secret, browser_epoch=999)
    assert result.ok is True


def test_browser_expiry_is_capped_at_seven_days():
    secret = new_secret()
    token = mint_token(
        TokenScope.BROWSER,
        secret,
        browser_epoch=0,
        exp_ms=now_ms() + 100 * 24 * 60 * 60 * 1000,
    )
    result = verify_token(token, secret, browser_epoch=0)
    assert result.ok is True
    assert result.payload["exp"] <= now_ms() + BROWSER_TTL_MS


def test_unknown_scope_is_malformed():
    secret = new_secret()
    result = verify_token(_hand_sign(b'{"iat":1,"scope":"admin"}', secret), secret, browser_epoch=0)
    assert result.reason == VerifyReason.MALFORMED

def test_auth_state_mints_with_its_own_secret_and_epoch():
    auth = AuthState(new_secret(), browser_epoch=5)
    token = auth.mint(TokenScope.BROWSER)
    result = auth.verify(token)
    assert result.ok is True
    assert result.payload["epoch"] == 5


def test_auth_state_verify_uses_the_held_secret():
    auth = AuthState(new_secret(), browser_epoch=0)
    token = auth.mint(TokenScope.CLI)
    stranger = AuthState(new_secret(), browser_epoch=0)
    assert stranger.verify(token).reason == VerifyReason.INVALID_SIGNATURE


def test_auth_state_mint_can_cap_expiry():
    auth = AuthState(new_secret(), browser_epoch=0)
    token = auth.mint(TokenScope.BROWSER, exp_ms=now_ms() - 1000)
    assert auth.verify(token).reason == VerifyReason.EXPIRED