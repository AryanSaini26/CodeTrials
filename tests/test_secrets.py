from codetrials.risk import scan_and_redact


def test_detects_and_redacts_supported_secret_shapes() -> None:
    secret = "sk-abcdefghijklmnopqrstuvwxyz123456"
    result = scan_and_redact(f"API_KEY={secret}\n", "log")

    assert result.matches
    assert secret not in result.text
    assert "[REDACTED:" in result.text
    assert all(secret not in match.kind for match in result.matches)


def test_private_key_is_fully_redacted() -> None:
    text = "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"
    result = scan_and_redact(text, "patch")

    assert "abc" not in result.text
    assert result.matches[0].kind == "private_key"
