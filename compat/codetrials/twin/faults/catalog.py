"""Required v5.0 fault catalog."""

from codetrials.twin.faults.schema import FaultCategory

FAULT_CATALOG: tuple[FaultCategory, ...] = tuple(FaultCategory)
