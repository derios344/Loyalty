from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("clave12345")
    assert hashed != "clave12345"
    assert verify_password("clave12345", hashed)
    assert not verify_password("otra-clave", hashed)


def test_token_roundtrip():
    token = create_access_token(42)
    assert decode_access_token(token) == 42


def test_invalid_token_returns_none():
    assert decode_access_token("no-es-un-token") is None