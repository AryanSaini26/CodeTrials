from pathlib import Path

ROOT = Path(__file__).parents[1]
DOCS = ROOT / "docs/v5.1"


def test_phase0_documents_define_product_and_reuse_boundaries() -> None:
    required = (
        "integration-map.md",
        "product-rfc.md",
        "memory-security-boundaries.md",
        "architecture.md",
        "implementation-plan.md",
        "progress.md",
    )
    assert all((DOCS / name).is_file() for name in required)
    integration = (DOCS / "integration-map.md").read_text(encoding="utf-8")
    for owner in (
        "context_firewall",
        "transactions",
        "twin",
        "signals",
        "incident",
        "exchange.signing",
        "external_verify",
    ):
        assert owner in integration
    assert "generic graph database" in integration
    assert "No conversation history" in integration


def test_rfc_and_honesty_boundary_separate_authority_from_truth() -> None:
    rfc = (DOCS / "product-rfc.md").read_text(encoding="utf-8")
    for term in (
        "Memory Object",
        "Origin",
        "Derivation",
        "Authority",
        "Influence",
        "Context Pack",
        "Influence Receipt",
        "Repair Record",
    ):
        assert term in rfc
    boundary = (DOCS / "memory-security-boundaries.md").read_text(
        encoding="utf-8"
    )
    assert "Signatures prove origin and integrity, not truth" in boundary
    assert "Similarity is not authority" in boundary
    assert "LLM cannot change a deterministic verdict" in boundary


def test_north_star_preserves_origin_and_selectively_repairs() -> None:
    architecture = (DOCS / "architecture.md").read_text(encoding="utf-8")
    assert "trusted-tool echo" in architecture
    assert "authority floor" in architecture
    assert "recursively quarantined" in architecture
    assert "preserving unrelated project memory" in architecture
    progress = (DOCS / "progress.md").read_text(encoding="utf-8")
    assert all(f"- [x] {ticket:03d}" in progress for ticket in range(1, 6))
