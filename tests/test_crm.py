from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.crm import CrmStore


def test_add_and_list_leads(tmp_path: Path) -> None:
    store = CrmStore(tmp_path)
    lead = store.add_lead(name="Dana", email="dana@acme.test", company="Acme", team_size="20")
    assert lead.status == "new"
    leads = store.list_leads()
    assert len(leads) == 1
    assert leads[0].company == "Acme"


def test_update_lead(tmp_path: Path) -> None:
    store = CrmStore(tmp_path)
    lead = store.add_lead(company="Acme")
    updated = store.update_lead(lead.id, status="qualified", notes="had intro call")
    assert updated.status == "qualified"
    assert updated.notes == "had intro call"


def test_update_unknown_lead_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        CrmStore(tmp_path).update_lead("nope", status="x")


def test_create_and_list_pilots(tmp_path: Path) -> None:
    store = CrmStore(tmp_path)
    pilot = store.create_pilot(
        "Acme", plan="team-beta", success_criteria="block rate visible", next_step="kickoff"
    )
    assert pilot.status == "active"
    assert pilot.company == "Acme"
    pilots = store.list_pilots()
    assert len(pilots) == 1
    assert pilots[0].next_step == "kickoff"
