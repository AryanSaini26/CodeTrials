"""All rows pass. Only descriptions and ordering vary."""

import os


def test_shipping(subtests):
    rows = {
        "original": ["slow", "express"],
        "front": ["pickup", "slow", "express"],
        "back": ["slow", "express", "pickup"],
        "repeat": ["slow", "slow"],
        "swap": ["express", "slow"],
    }
    for service in rows[os.environ["ROW"]]:
        with subtests.test(service=service):
            assert service
