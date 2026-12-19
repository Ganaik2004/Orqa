import base64
import hashlib
import hmac

from orqa.daemon.auth import mint_token, new_secret, verify_token


def test_new_secret_is_64_hex_chars():
    secret = new_secret()
    assert len(secret) == 64
    assert all(c in "0123456789abcdef" for c in secret)


def test_new_secret_is_different_every_time():
    assert new_secret() != new_secret()


def test_mint_token_has_two_parts_joined_by_a_dot():
    parts = mint_token({"who": "cli"}, new_secret()).split(".")
    assert len(parts) == 2


def test_verify_returns_payload_for_a_valid_token():
    secret = new_secret()
    token = mint_token({"who": "cli"}, secret)
    assert verify_token(token, secret) == {"who": "cli"}


def test_verify_rejects_a_token_signed_with_a_different_secret():
    token = mint_token({"who": "cli"}, new_secret())
    assert verify_token(token, new_secret()) is None


def test_verify_rejects_tampered_payload():
    secret = new_secret()
    token = mint_token({"who": "cli"}, secret)
    payload_b64, sig = token.split(".")
    forged_b64 = base64.urlsafe_b64encode(b'{"who":"evil"}').decode().rstrip("=")
    assert verify_token(f"{forged_b64}.{sig}", secret) is None


def test_verify_rejects_a_token_with_no_dot():
    assert verify_token("no-dot-here", new_secret()) is None


def test_verify_rejects_payload_that_is_not_json():
    secret = new_secret()
    not_json_b64 = base64.urlsafe_b64encode(b"hello world").decode().rstrip("=")
    sig = hmac.new(secret.encode(), not_json_b64.encode(), hashlib.sha256).hexdigest()
    assert verify_token(f"{not_json_b64}.{sig}", secret) is None