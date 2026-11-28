"""Project policy through the API: validation, versions, effects."""

import copy

from helpers import export, export_files, process, upload
from test_accounts import ADMIN, _account, _as, server  # noqa: F401  (fixture)

V1 = "/api/v1"
TEXT = "Réunion avec Jean Dupont le 12 mars 2026.\n"


def _policy(c, pid):
    return c.get(f"{V1}/projects/{pid}/policy").json()


def _put(c, pid, rules, ner, **extra):
    return c.put(f"{V1}/projects/{pid}/policy", json={"rules": rules, "ner": ner, **extra})


def test_versioned_change_applies_to_exports_and_transmissions(client, project):
    pid = project["id"]
    p = _policy(client, pid)
    assert p["version"] == 1 and p["rules"]["DATE"]["transformation"] == "keep"
    rules = copy.deepcopy(p["rules"])
    rules["DATE"] = {"detect": True, "transformation": "shift"}
    r = _put(client, pid, rules, p["ner"])
    assert r.json() == {"version": 2, "redetection_needed": True, "categories_left_in_clear": []}
    upload(client, pid, "a.txt", TEXT.encode())
    process(client, pid)
    out = next(iter(export_files(client, pid, export(client, pid)["id"]).values()))
    assert "12 mars 2026" not in out  # dates now shifted
    t = client.post(f"{V1}/projects/{pid}/transmissions", json={"text": TEXT}).json()
    assert t["policy_version"] == 2
    history = client.get(f"{V1}/projects/{pid}/policy/versions").json()
    assert [v["version"] for v in history] == [1, 2]
    assert history[0]["rules"]["DATE"]["transformation"] == "keep"  # what version 1 was, kept


def test_invalid_policies_are_refused_with_reasons(client, project):
    pid = project["id"]
    p = _policy(client, pid)
    rules = copy.deepcopy(p["rules"])
    rules["PER"] = {"detect": True, "transformation": "range"}
    rules["ORG"] = {"detect": False, "transformation": "token"}
    del rules["TEL"]
    r = _put(client, pid, rules, {**p["ner"], "model": "inconnu", "threshold": 2})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_policy"
    codes = {pb["code"] for pb in r.json()["error"]["details"]["problems"]}
    assert codes == {"transformation_not_allowed", "undetected_must_be_keep", "categories_must_be_complete",
                     "unknown_model", "threshold_out_of_range"}
    assert _policy(client, pid)["version"] == 1


def test_leaving_a_category_in_clear_is_reported(client, project):
    pid = project["id"]
    p = _policy(client, pid)
    rules = copy.deepcopy(p["rules"])
    rules["PER"] = {"detect": True, "transformation": "keep"}
    assert _put(client, pid, rules, p["ner"]).json()["categories_left_in_clear"] == ["PER"]
    t = client.post(f"{V1}/projects/{pid}/transmissions", json={"text": TEXT}).json()
    assert "Jean Dupont" in t["text"]  # the policy says so, and the audit log records it


def test_business_labels_and_redetection(client, project):
    pid = project["id"]
    upload(client, pid, "a.txt", TEXT.encode())
    process(client, pid)
    p = _policy(client, pid)
    ner = {**p["ner"], "labels": {**p["ner"]["labels"], "site industriel": "LOC"}}
    assert _put(client, pid, p["rules"], ner).json()["redetection_needed"] is True
    summary = process(client, pid)  # without redetect: nothing to do
    assert summary["documents"]["ready"] == 1
    r = client.post(f"{V1}/projects/{pid}/process", params={"redetect": "true"})
    assert r.status_code == 202
    from helpers import wait_job

    assert wait_job(client, r.json()["job_id"])["status"] == "succeeded"
    assert _policy(client, pid)["ner"]["labels"]["site industriel"] == "LOC"


def test_changing_the_policy_needs_policy_write(server):  # noqa: F811
    pid = server.post(f"{V1}/projects", json={"name": "x"}, headers=_as(ADMIN)).json()["id"]
    reader = _account(server, "lecteur-politique", ["registry:read"])
    p = server.get(f"{V1}/projects/{pid}/policy", headers=_as(reader)).json()
    r = server.put(f"{V1}/projects/{pid}/policy", json={"rules": p["rules"], "ner": p["ner"]}, headers=_as(reader))
    assert r.status_code == 403 and r.json()["error"]["details"]["required"] == "policy:write"
