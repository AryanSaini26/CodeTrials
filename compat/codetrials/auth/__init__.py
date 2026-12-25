"""Enterprise auth foundation: local token, OIDC (beta), and identity mapping."""

from codetrials.auth.config import (
    AUTH_MODES,
    AuthConfig,
    OIDCConfig,
    load_auth_config,
    save_auth_config,
)
from codetrials.auth.doctor import AuthCheck, auth_doctor
from codetrials.auth.oidc import (
    Identity,
    OIDCError,
    make_mock_id_token,
    map_membership,
    verify_id_token,
)
from codetrials.auth.session import clear_session, load_session, save_session

__all__ = [
    "AUTH_MODES",
    "AuthCheck",
    "AuthConfig",
    "Identity",
    "OIDCConfig",
    "OIDCError",
    "auth_doctor",
    "clear_session",
    "load_auth_config",
    "load_session",
    "make_mock_id_token",
    "map_membership",
    "save_auth_config",
    "save_session",
    "verify_id_token",
]
