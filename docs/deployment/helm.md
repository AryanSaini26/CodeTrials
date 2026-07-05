# Helm deployment (v2.3)

```bash
codetrials enterprise deploy bundle --target helm --out deploy/helm/codetrials/
codetrials enterprise deploy validate deploy/helm/codetrials/
```

Generates `Chart.yaml`, `values.yaml`, `templates/deployment.yaml`, `templates/service.yaml`,
and `README.md`.

## Install

```bash
kubectl create secret generic codetrials-secret --from-literal=CODETRIALS_AGENTOPS_KEY=...
helm install codetrials ./codetrials --set existingSecret=codetrials-secret
```

Secrets are supplied via an existing Kubernetes Secret; `values.yaml` contains placeholders
only. Self-hosted and local-first.
