"""Undoing decisions, and reading the activity log through the API."""

import re

from helpers import export, export_files, process, upload
from test_accounts import ADMIN, _account, _as, server  # noqa: F401  (fixture)

V1 = "/api/v1"
TEXT = "Étaient présents Jean Dupont et Claire Moreau. M. Dupont confirme.\n"


def _setup(client, project):
    pid = project["id"]
    upload(client, pid, "a.txt", TEXT.encode())
    process(client, pid)
    people = {e["value"]: e for e in client.get(f"{V1}/projects/{pid}/entities", params={"category": "PER"}).json()}
    return pid, people


def _cr(client, pid):
    return next(iter(export_files(client, pid, export(client, pid)["id"]).values()))


def test_merge_can_be_undone(client, project):
    pid, people = _setup(client, project)
    partial, full = people["Dupont"], people["Jean Dupont"]
    client.post(f"{V1}/projects/{pid}/entities/{partial['id']}/merge", json={"target_id": full["id"]})
    assert f"M. {full['pseudonym']}" in _cr(client, pid)
    assert client.post(f"{V1}/projects/{pid}/entities/{partial['id']}/unmerge").status_code == 204
    out = _cr(client, pid)
    assert f"M. {partial['pseudonym']}" in out  # own pseudonym again
    after = {e["value"]: e for e in client.get(f"{V1}/projects/{pid}/entities").json()}
    assert after["Dupont"]["suggestions"] and after["Dupont"]["merged_into_id"] is None
    r = client.post(f"{V1}/projects/{pid}/entities/{partial['id']}/unmerge")
    assert r.status_code == 409 and r.json()["error"]["code"] == "nothing_to_undo"


def test_rejected_suggestion_can_be_reopened(client, project):
    pid, people = _setup(client, project)
    suggestion = people["Dupont"]["suggestions"][0]["id"]
    client.post(f"{V1}/projects/{pid}/suggestions/{suggestion}/reject")
    rejected = {e["value"]: e for e in client.get(f"{V1}/projects/{pid}/entities").json()}
    assert rejected["Dupont"]["suggestions"] == []
    assert client.post(f"{V1}/projects/{pid}/suggestions/{suggestion}/reopen").status_code == 204
    again = {e["value"]: e for e in client.get(f"{V1}/projects/{pid}/entities").json()}
    assert [s["id"] for s in again["Dupont"]["suggestions"]] == [suggestion]
    assert client.post(f"{V1}/projects/{pid}/suggestions/{suggestion}/reopen").status_code == 409


def test_excluded_document_comes_back_when_the_issue_is_reopened(client, project):
    pid = project["id"]
    upload(client, pid, "data.json", '{"Jean Dupont": {"age": 41}}'.encode())  # a key that is a name: blocking
    process(client, pid)
    issue = client.get(f"{V1}/projects/{pid}/issues").json()[0]
    client.post(f"{V1}/projects/{pid}/issues/{issue['id']}/resolve", json={"action": "exclude_document"})
    assert client.get(f"{V1}/projects/{pid}/summary").json()["documents"]["excluded"] == 1
    assert client.post(f"{V1}/projects/{pid}/issues/{issue['id']}/reopen").status_code == 204
    summary = client.get(f"{V1}/projects/{pid}/summary").json()
    assert summary["documents"]["excluded"] == 0 and summary["problems"]["count"] == 1


def test_split_is_undone_by_merging_back(client, project):
    pid, people = _setup(client, project)
    from datacool.db import session_factory
    from datacool.entity_resolution.models import EntityOccurrence

    with session_factory()() as s:
        occ = s.query(EntityOccurrence).filter_by(entity_id=people["Jean Dupont"]["id"]).first()
    split = client.post(f"{V1}/projects/{pid}/occurrences/{occ.id}/split").json()
    assert split["split_from"] == people["Jean Dupont"]["id"]
    client.post(f"{V1}/projects/{pid}/entities/{split['entity_id']}/merge", json={"target_id": split["split_from"]})
    assert people["Jean Dupont"]["pseudonym"] in _cr(client, pid)


def test_audit_log_by_api_has_no_values_and_a_consistent_chain(client, project):
    pid, people = _setup(client, project)
    client.post(f"{V1}/projects/{pid}/entities/{people['Dupont']['id']}/merge",
                json={"target_id": people["Jean Dupont"]["id"]})
    client.post(f"{V1}/projects/{pid}/entities/{people['Dupont']['id']}/unmerge")
    page = client.get(f"{V1}/projects/{pid}/audit/events", params={"limit": 3}).json()
    assert len(page["events"]) == 3 and page["next_after_seq"] == page["events"][-1]["seq"]
    events, after = [], 0
    while True:
        page = client.get(f"{V1}/projects/{pid}/audit/events", params={"after_seq": after, "limit": 2}).json()
        events += page["events"]
        if page["next_after_seq"] is None:
            break
        after = page["next_after_seq"]
    actions = [e["action"] for e in events]
    assert {"entity.merged", "entity.unmerged", "project.processed"} <= set(actions)
    assert all(e["actor"] == "local" for e in events)
    dump = str(events)
    assert not re.search(r"Dupont|Moreau|a\.txt", dump)
    every = client.get(f"{V1}/audit/events", params={"limit": 500}).json()["events"]
    assert all(b["prev_hash"] == a["hash"] for a, b in zip(every, every[1:], strict=False))  # chained
    merged = client.get(f"{V1}/audit/events", params={"action_prefix": "entity."}).json()["events"]
    assert {e["action"] for e in merged} == {"entity.merged", "entity.unmerged"}


def test_audit_read_scope(server):  # noqa: F811
    auditor = _account(server, "auditeur", ["audit:read"])
    worker = _account(server, "traitement", ["documents"])
    assert server.get(f"{V1}/audit/events", headers=_as(auditor)).status_code == 200
    assert server.get(f"{V1}/audit/verify", headers=_as(auditor)).json()["intact"] is True
    r = server.get(f"{V1}/audit/events", headers=_as(worker))
    assert r.status_code == 403 and r.json()["error"]["details"]["required"] == "audit:read"
    actors = {e["actor"] for e in server.get(f"{V1}/audit/events", headers=_as(auditor)).json()["events"]}
    assert "bootstrap-admin" in actors  # account creations, done by the bootstrap admin
