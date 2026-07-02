# Incident Causal Evidence Graph

The causal evidence graph is a compact public-safe graph that helps reviewers inspect how an
incident signal, service category, monitor category, release candidate, and AI-change evidence
relate. Nodes are category labels, not private records.

Node kinds include incident, service, signal, monitor, release candidate, AI change, and timeline
evidence. Edges record relationships such as affected, monitored by, occurred after, touched by
change, and validated by.

The graph is evidence organization, not mathematical causality. It should be read with the
attribution confidence, counter-evidence hashes, missing evidence, and limitations. Final incident
conclusions remain owned by the operating team.

