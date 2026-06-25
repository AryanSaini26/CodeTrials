# Auth (SSO / OIDC beta)

CodeTrials has an enterprise auth foundation. Local token auth always works;
OIDC is the implemented SSO beta. Magic-link and SAML are placeholders.

## Modes

`local-token`, `email-magic-link`, `oidc`, `saml-placeholder`.

## Configure OIDC

```bash
codetrials auth configure oidc --allowed-domain example.com
```

Secrets are **never** stored in config — only the names of the environment
variables that hold them:

```yaml
mode: oidc
oidc:
  issuer_url_env: CODETRIALS_OIDC_ISSUER_URL
  client_id_env: CODETRIALS_OIDC_CLIENT_ID
  client_secret_env: CODETRIALS_OIDC_CLIENT_SECRET
  allowed_domains:
    - example.com
```

## Login and identity

```bash
export CODETRIALS_OIDC_CLIENT_SECRET=...   # mock provider or real IdP
codetrials auth login --id-token <jwt>     # or --token-file path
codetrials auth whoami
codetrials auth doctor
```

`auth login` verifies the signed ID token, maps the email domain to org
membership (a domain outside `allowed_domains` is rejected, so unauthorized users
cannot access org reports), and starts a local session.

The local verifier is HS256 for the beta/mock provider; production deployments
swap in a JWKS verifier. SSO/OIDC is beta.
