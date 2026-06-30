# Release Evidence Mapping

CodeTrials can map a release's public-safe evidence to common secure-software-development and
change-management control families. **This is assistance, not certification.** It shows which
controls a release's evidence helps satisfy; it is not an audit opinion and does not certify
compliance.

## Frameworks

Internal mappings are provided for:

- **NIST SSDF**-style controls (PW.7, PW.8, PS.3, RV.1).
- **SOC 2**-style change-management controls (CC8.1, CC7.2, CC7.3, CC7.4).
- **ISO 27001**-style software-change controls (A.8.32, A.8.28, A.5.37).
- **PCI**-style change evidence for payment changes (6.3.2, 6.5.1, 10.2).

## What maps to what

Each control is associated with the public-safe evidence kind that helps satisfy it — for
example, a verified validation proof supports SSDF PW.7 and ISO A.8.28; CODEOWNERS approval
supports SOC 2 CC8.1; a signed release attestation supports SSDF PS.3, ISO A.5.37, and PCI 10.2;
a monitor pack supports SOC 2 CC7.2; a rollback plan supports SOC 2 CC7.4.

## Commands

```bash
codetrials release-assurance compliance map latest --framework ssdf
codetrials release-assurance compliance map latest --framework soc2
codetrials release-assurance compliance map latest --framework iso27001
codetrials release-assurance compliance map latest --framework pci
codetrials release-assurance compliance report latest --out compliance-evidence.html
```

Every report carries the disclaimer that the mapping is compliance assistance only and not a
certification or audit opinion. No raw evidence content is included — only control IDs,
descriptions, evidence categories, and satisfied/unsatisfied status.
