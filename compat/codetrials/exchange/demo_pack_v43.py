"""Complete v4.3 demo pack (v4.3, Trial 048).

Writes a self-contained, source-free demo pack for the External Agent Trust Pilot: the bilateral
trusted demo, the adversarial attack-suite report, the performance report, real sample artifacts (a
signed Assurance Passport, an Action Permit, and a Decision Receipt), the pilot offer/MAP/gates, and
three demo scripts. Every artifact is labelled; the pack requires no external account and resets
deterministically.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exchange import bilateral, permits_v2, pilot_offer, receipts_v2
from codetrials.exchange.common import hash_obj
from codetrials.exchange.privacy import assert_exchange_public_artifact, contained_output_path

_THREE_MINUTE = (
    "# Three-minute v4.3 demo\n\n"
    "1. `codetrials exchange bilateral-demo --scenario trusted` — vendor signs, enterprise "
    "verifies "
    "with the public key only, admits an MCP read and a GitHub PR write.\n"
    "2. Show the signed Decision Receipt; `codetrials-verify receipt.dsse.json --public-key <hex>` "
    "verifies it offline.\n"
    "3. `codetrials exchange attack-suite-v43` — every adversarial case fails closed.\n"
)
_TEN_MINUTE = (
    "# Ten-minute v4.3 demo\n\n"
    "Walk the bilateral flow end to end: vendor key + issuer metadata, passport mint, enterprise "
    "trust bundle import, MCP + GitHub admission, permit issue/consume, Decision Receipt, offline "
    "verification, then the attack suite and observed-vs-target performance.\n"
)
_THIRTY_MINUTE = (
    "# Thirty-minute technical v4.3 demo\n\n"
    "As the ten-minute demo, plus: key rotation and revocation, posture-degradation revoke, "
    "pre-merge re-evaluation, the pilot appliance (`codetrials exchange pilot-appliance`), the "
    "onboarding doctor, run-once orchestrator, and the security-review package.\n"
)


def build_demo_pack_summary() -> dict[str, object]:
    """Assemble the source-free v4.3 demo-pack summary with real sample artifacts."""
    vendor = bilateral.build_vendor()
    passport = vendor.mint_passport()
    demo = bilateral.run_bilateral_demo()
    attack = bilateral.run_attack_suite()
    performance = bilateral.performance_report(iterations=5)

    permit = permits_v2.issue_permit(permits_v2.PermitClaims(
        iss="enterprise", sub="sha256:agent", aud="enterprise-github", jti="demo-jti",
        iat="2026-08-01T12:05:00Z", nbf="2026-08-01T12:05:00Z", exp="2026-08-01T12:07:00Z",
        passport_hash="sha256:pp", policy_hash="sha256:pol", action_profile="github_metadata_read",
        resource_hash=hash_obj({"r": "repo"}), scope=("repository_read",)),
        bilateral.build_enterprise().signer)
    receipt = receipts_v2.build_receipt(receipts_v2.ReceiptSpec(
        receipt_id="demo-rc", admission_request_hash="sha256:req",
        subject_agent_hash="sha256:agent",
        passport_hash="sha256:pp", evidence_manifest_hash="sha256:ev", policy_hash="sha256:pol",
        action_category="read", resource_category_hash="sha256:res", decision="admit",
        reason_codes=("EXCHANGE_PASSPORT_VALID",), relying_party_issuer="enterprise"),
        bilateral.build_enterprise().signer)

    summary: dict[str, object] = {
        "schema_version": "1.0",
        "release": "v4.3 External Agent Trust Pilot Runtime",
        "bilateral_demo": demo,
        "attack_suite": attack,
        "performance": performance,
        "sample_passport": passport,
        "sample_action_permit": permit,
        "sample_decision_receipt": receipt,
        "offer": pilot_offer.pilot_offer(),
        "map": pilot_offer.pilot_map(),
        "decision_gates": pilot_offer.decision_gates(),
        "public_key_hex": str(vendor.signer.public_material()["public_key_hex"]),
        "label": "local_demo",
        "sample": True,
        "privacy": "source-free v4.3 demo pack; hashes, buckets, reason codes, and signatures only",
    }
    assert_exchange_public_artifact(summary, source="v43-demo-pack.json")
    return summary


def write_demo_pack(out_dir: Path) -> Path:
    """Write the full v4.3 demo pack (source-free, privacy-checked) under ``out_dir``."""
    root = out_dir.parent if out_dir.name else out_dir
    target = contained_output_path(root, out_dir)
    target.mkdir(parents=True, exist_ok=True)

    summary = build_demo_pack_summary()
    json_artifacts: dict[str, object] = {
        "v43-demo-pack.json": summary,
        "bilateral-demo.json": summary["bilateral_demo"],
        "attack-suite.json": summary["attack_suite"],
        "performance.json": summary["performance"],
        "sample-passport.dsse.json": summary["sample_passport"],
        "sample-action-permit.json": summary["sample_action_permit"],
        "sample-decision-receipt.dsse.json": summary["sample_decision_receipt"],
        "pilot-offer.json": summary["offer"],
        "pilot-map.json": summary["map"],
        "pilot-gates.json": summary["decision_gates"],
    }
    for name, payload in json_artifacts.items():
        path = contained_output_path(target, target / name)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for name, text in (
        ("three-minute-script.md", _THREE_MINUTE), ("ten-minute-script.md", _TEN_MINUTE),
        ("thirty-minute-script.md", _THIRTY_MINUTE),
    ):
        (contained_output_path(target, target / name)).write_text(text, encoding="utf-8")
    reset = (
        "#!/usr/bin/env bash\n# Deterministic reset: the demo pack is regenerated from fixtures.\n"
        "rm -rf \"$(dirname \"$0\")\"/*.json\n")
    (contained_output_path(target, target / "reset.sh")).write_text(reset, encoding="utf-8")
    return target
