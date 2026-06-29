# Secret broker

Prevents accidental or malicious access to secrets and redacts secret-like output.

- **Classes**: `env_secret | cloud_key | ssh_key | api_token | database_url | jwt |
  private_key | credential_file | unknown_secret_like`.
- Environment variables and secret-like files are **deny-by-default**.
- Command output, network payloads, and artifacts are scanned and **redacted** before they
  can leave the cell.
- Detection matches secret *shapes* (AWS keys, GitHub/Slack/model-provider tokens, JWTs,
  database URLs, private keys). All test material uses **fake** secrets only.
- Public reports carry only the secret class and a hash — never the value.

CLI: `kernel secrets scan <file>`, `kernel secrets latest`, `kernel secrets explain <id>`.
