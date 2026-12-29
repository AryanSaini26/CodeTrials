"""A deliberately broken persistence path. Same-release controls should reject it."""

from ticket import observe  # noqa: F401
from ticket import prepare as complete


def prepare(seed):
    state = complete(seed)
    if state:
        state.pop("team", None)
    return state
