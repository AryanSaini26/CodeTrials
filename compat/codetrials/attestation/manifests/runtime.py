"""Deterministic, signed Runtime Reference Manifest v1."""

from __future__ import annotations

from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.signing import FixtureProvider, SigningProvider

_SECRET_KEYS = frozenset({"secret", "password", "token", "api_key", "private_key", "credential"})


class ModelIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider_category: str
    family_category: str
    artifact_digest: str
    adapter_digest: str | None = None
    quantization_category: str = "unspecified"
    runtime_engine_digest: str


class ToolBundleIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    descriptor_hashes: list[str]
    mcp_server_hashes: list[str] = Field(default_factory=list)
    allowed_categories: list[str]
    plugin_digests: list[str] = Field(default_factory=list)
    permission_profile: str


class RuntimeManifestInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_identity_hash: str
    artifact_digest: str
    model: ModelIdentity
    tools: ToolBundleIdentity
    configuration: dict[str, object]
    policy: dict[str, object]
    dependency_manifest_digest: str
    passport_hash: str
    agent_card_hash: str
    authority_hash: str
    expected_platform: str
    expected_tee: str
    debug_allowed: bool = False
    minimum_tcb: str
    valid_from: str
    valid_until: str
    limitations: list[str] = Field(default_factory=list)


class RuntimeReferenceManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    manifest_version: Literal["1"] = "1"
    runtime_id: str
    agent_identity_hash: str
    artifact_digest: str
    model_digest: str
    tool_bundle_digest: str
    configuration_digest: str
    policy_digest: str
    dependency_manifest_digest: str
    passport_hash: str
    agent_card_hash: str
    authority_hash: str
    expected_platform: str
    expected_tee: str
    debug_allowed: bool
    minimum_tcb: str
    valid_from: str
    valid_until: str
    limitations: list[str]
    signer: dict[str, object]
    signature: str
    privacy: str = "source-free Runtime Reference Manifest; hashes and categories only"

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_runtime_manifest(
    value: RuntimeManifestInput,
    provider: SigningProvider | None = None,
) -> RuntimeReferenceManifest:
    """Build a deterministic manifest after recursively excluding secret-valued fields."""

    signer = provider or FixtureProvider()
    configuration = _without_secrets(value.configuration)
    policy = _without_secrets(value.policy)
    components = {
        "artifact": value.artifact_digest,
        "model": value.model.model_dump(mode="json"),
        "tools": value.tools.model_dump(mode="json"),
        "configuration": configuration,
        "policy": policy,
        "authority": value.authority_hash,
    }
    unsigned = RuntimeReferenceManifest(
        runtime_id=make_id("runtime", [components, value.valid_from, value.valid_until]),
        agent_identity_hash=value.agent_identity_hash,
        artifact_digest=value.artifact_digest,
        model_digest=hash_obj(value.model.model_dump(mode="json")),
        tool_bundle_digest=hash_obj(value.tools.model_dump(mode="json")),
        configuration_digest=hash_obj(configuration),
        policy_digest=hash_obj(policy),
        dependency_manifest_digest=value.dependency_manifest_digest,
        passport_hash=value.passport_hash,
        agent_card_hash=value.agent_card_hash,
        authority_hash=value.authority_hash,
        expected_platform=value.expected_platform,
        expected_tee=value.expected_tee,
        debug_allowed=value.debug_allowed,
        minimum_tcb=value.minimum_tcb,
        valid_from=value.valid_from,
        valid_until=value.valid_until,
        limitations=sorted(set(value.limitations)),
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_runtime_manifest(
    manifest: RuntimeReferenceManifest,
    provider: SigningProvider,
) -> bool:
    return provider.verify(manifest.signed_payload(), manifest.signature)


def compare_runtime_manifests(
    expected: RuntimeReferenceManifest,
    observed: RuntimeReferenceManifest,
) -> dict[str, object]:
    fields = {
        "image_change": "artifact_digest",
        "model_change": "model_digest",
        "tool_change": "tool_bundle_digest",
        "configuration_change": "configuration_digest",
        "policy_change": "policy_digest",
        "authority_change": "authority_hash",
        "platform_change": "expected_platform",
    }
    changes = [
        name
        for name, field in fields.items()
        if getattr(expected, field) != getattr(observed, field)
    ]
    return {
        "schema_version": "4.8",
        "status": "match" if not changes else "mismatch",
        "changes": changes,
        "expected_manifest_hash": hash_obj(expected.signed_payload()),
        "observed_manifest_hash": hash_obj(observed.signed_payload()),
    }


def _without_secrets(value: object) -> object:
    if isinstance(value, dict):
        mapping = cast("dict[object, object]", value)
        return {
            str(key): _without_secrets(item)
            for key, item in sorted(mapping.items(), key=lambda pair: str(pair[0]))
            if str(key).lower() not in _SECRET_KEYS
        }
    if isinstance(value, list):
        return [_without_secrets(item) for item in cast("list[object]", value)]
    return value
