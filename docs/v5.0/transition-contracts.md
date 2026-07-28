# Transition contracts and composition

Transition Contract v1 is a typed, source-free relation with one or more possible and failure
outcomes. More than one outcome is explicitly nondeterministic. Resource read/write sets support
conservative concurrent composition: read/write or write/write overlap is a conflict; disjoint
transitions are independent. Participant crash/recovery transitions and environment interference
are represented separately so they remain selectable during exploration.

Completeness reporting counts modeled and nondeterministic transitions and lists every unmodeled
outcome and limitation. An incomplete report is never interpreted as safety.
