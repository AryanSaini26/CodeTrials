# CodeTrials v3.2 — UI Reference Map

References are inspiration, not copies. No assets, logos, or copy are lifted.

| Reference | What we borrow | How it maps to CodeTrials |
| --- | --- | --- |
| Primate clarity | one narrow headline, simple 3-step workflow, evidence returned where the user works | Hero headline "Security and trust evidence for AI coding agents"; connect → observe → prove; proof chips and evidence hashes shown inline. |
| Linear polish | premium dark product UI, real product previews, team/agent workflows | Dark graphite console, `ProductConsolePreview` that looks real, source-free session/incident/evidence views. |
| Snyk security credibility | serious security language, privacy, trust, risk prioritization | Risk buckets, privacy-boundary card, Trust Center gaps, recommended-next-action rail. |
| CodeTrials identity | source-free traces, ADR incidents, Trust Center gaps, proof hashes, signed evidence | The Evidence Graph is the signature visual; proof viewer and reports gallery make evidence tangible. |

## Route → component map

| Route | Primary components |
| --- | --- |
| `/` | LandingHero, ProductConsolePreview, PrivacyBoundaryCard, ReportCard, StatusPill |
| `/demo` | ThreatTimeline, DemoStepPanel, AgentRiskGraph |
| `/demo/risky-agent-session` | ThreatTimeline (risky session), DemoStepPanel |
| `/demo/mcp-tool-risk` | AgentRiskGraph (MCP tool risk), DemoStepPanel |
| `/console` | console layout (left nav, StatusPill bar, RecommendedActionRail) |
| `/console/setup` | StatusPill grid, RecommendedActionRail |
| `/console/sessions` | session table, RiskBadge, ProofChip, HashChip |
| `/console/incidents` | IncidentTimeline, RiskBadge, ProofChip |
| `/console/trust` | TrustScoreCard, gap list |
| `/console/evidence` | EvidencePanel, ProofChip grid, HashChip list |
| `/reports` | ReportCard gallery |
| `/proof` | ProofViewer, HashChip list |
| `/docs/start-here` | prose + StatusPill + command snippets |
