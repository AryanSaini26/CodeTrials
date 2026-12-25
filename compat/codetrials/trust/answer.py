"""Trust questionnaire answer engine (Phase 16).

Generates **evidence-backed** questionnaire answers from a control evaluation. Every answer carries
confidence, supporting controls, supporting evidence hashes, limitations, missing evidence, and
recommended remediation. Answers that cannot be supported are marked insufficient — never
overclaimed.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"


def _control_map(evaluation: dict[str, object]) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    for raw in cast("list[object]", evaluation.get("results", []) or []):
        if isinstance(raw, dict):
            result = cast("dict[str, object]", raw)
            out[str(result.get("control_id"))] = result
    return out


def _answer_one(
    question: dict[str, object], controls: dict[str, dict[str, object]]
) -> dict[str, object]:
    control_ids = [str(c) for c in cast("list[object]", question.get("controls", []) or [])]
    supporting: list[str] = []
    evidence_hashes: list[str] = []
    stale = 0
    missing: list[str] = []
    for control_id in control_ids:
        result = controls.get(control_id)
        status = str(result.get("status")) if result else "missing"
        if status == "satisfied":
            supporting.append(control_id)
            evidence_hashes.extend(
                str(h) for h in cast(
                    "list[object]", (result or {}).get("evidence_hashes", []) or []))
        elif status == "stale":
            supporting.append(control_id)
            stale += 1
            evidence_hashes.extend(
                str(h) for h in cast(
                    "list[object]", (result or {}).get("evidence_hashes", []) or []))
        else:
            missing.append(control_id)

    total = len(control_ids)
    if not supporting:
        answer = "Insufficient evidence to answer affirmatively."
        confidence = "low"
        reason_codes = ["TRUST_QUESTIONNAIRE_INSUFFICIENT_EVIDENCE"]
    elif len(supporting) == total and not stale:
        answer = "Yes — supported by verifiable control evidence."
        confidence = "high"
        reason_codes = []
    elif stale:
        answer = "Partially — supporting evidence exists but some is stale."
        confidence = "medium"
        reason_codes = ["TRUST_EVIDENCE_STALE"]
    else:
        answer = "Partially — some supporting controls lack evidence."
        confidence = "medium"
        reason_codes = ["TRUST_QUESTIONNAIRE_INSUFFICIENT_EVIDENCE"]

    limitations: list[str] = []
    if missing:
        limitations.append(f"{len(missing)} supporting control(s) lack evidence.")
    if stale:
        limitations.append("Some supporting evidence is stale.")

    return {
        "question_id": question.get("question_id"),
        "question_category": question.get("question_category"),
        "answer": answer,
        "confidence": confidence,
        "supporting_controls": supporting,
        "supporting_evidence_hashes": sorted(set(evidence_hashes))[:8],
        "limitations": limitations,
        "missing_evidence": missing,
        "recommended_remediation": (
            f"Provide evidence for: {', '.join(missing)}" if missing else "None."),
        "reason_codes": reason_codes,
    }


def answer_questionnaire(
    questionnaire: dict[str, object], evaluation: dict[str, object]
) -> dict[str, object]:
    """Generate evidence-backed answers for a questionnaire."""
    controls = _control_map(evaluation)
    questions = cast("list[dict[str, object]]", questionnaire.get("questions", []) or [])
    answers = [_answer_one(q, controls) for q in questions]
    supported = sum(1 for a in answers if a["confidence"] == "high")
    unsupported = sum(1 for a in answers if a["confidence"] == "low")
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_questionnaire_answers",
        "profile": questionnaire.get("profile"),
        "answer_count": len(answers),
        "supported": supported,
        "partial": len(answers) - supported - unsupported,
        "unsupported": unsupported,
        "answers": answers,
    }
    result["answers_hash"] = hash_obj(answers)
    result["answers_id"] = make_id("cttrustans", result["answers_hash"])
    if find_forbidden_keys(result):  # pragma: no cover - defensive
        result["answers"] = []
        result["redaction_applied"] = True
    return result


def render_markdown(result: dict[str, object], questionnaire: dict[str, object]) -> str:
    text_by_id = {
        str(q.get("question_id")): str(q.get("text"))
        for q in cast("list[dict[str, object]]", questionnaire.get("questions", []) or [])}
    lines = [
        f"# Security questionnaire answers — {result.get('profile')}",
        "",
        f"Supported: {result.get('supported')} · partial: {result.get('partial')} · "
        f"unsupported: {result.get('unsupported')} (of {result.get('answer_count')})",
        "",
    ]
    for answer in cast("list[dict[str, object]]", result.get("answers", []) or []):
        qid = str(answer.get("question_id"))
        lines.append(f"## {text_by_id.get(qid, qid)}")
        lines.append("")
        lines.append(f"- **Answer:** {answer.get('answer')}")
        lines.append(f"- **Confidence:** {answer.get('confidence')}")
        supporting = cast("list[object]", answer.get("supporting_controls", []) or [])
        supporting_text = ", ".join(str(c) for c in supporting) or "none"
        lines.append(f"- **Supporting controls:** {supporting_text}")
        limitations = cast("list[object]", answer.get("limitations", []) or [])
        if limitations:
            lines.append(f"- **Limitations:** {'; '.join(str(x) for x in limitations)}")
        lines.append("")
    lines.append("_Evidence-backed answers. No overclaims; unsupported items are flagged._")
    return "\n".join(lines) + "\n"


def explain_answers(result: dict[str, object]) -> dict[str, object]:
    return {
        "profile": result.get("profile"),
        "supported": result.get("supported"),
        "partial": result.get("partial"),
        "unsupported": result.get("unsupported"),
        "forbidden_keys": find_forbidden_keys(result),
    }
