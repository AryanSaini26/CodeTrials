from typing import Any

from chat import replay


def observe(inputs: dict[str, Any]) -> dict[str, int]:
    return replay(inputs, disconnect=True, fixed=True)
