from codetrials.risk.secrets import scan_and_redact


def test_quoted_assignment_redacts_complete_literal() -> None:
    for value in ("'fictional value'", '"fictional value"', r'"fictional \"value\""'):
        result = scan_and_redact(f"+password = {value}\n+next line", "sample")
        assert result.text == "+[REDACTED:secret_assignment]\n+next line"
        assert len(result.matches) == 1


def test_empty_assignments_do_not_consume_next_line() -> None:
    fixture = "TOKEN=''\nSECRET=\nnext_line"
    assert scan_and_redact(fixture, "sample").text == fixture
