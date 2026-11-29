"""Reading and changing a project's policy, versioned.

Each change increments ``version`` and stores an immutable snapshot. Exports
and transmissions record the version they used. A change that affects
detection (what is looked for, NER engine or labels) only applies to
documents after a re-detection, which the caller has to request.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.accounts.actor import current as current_actor
from datacool.audit import service as audit
from datacool.ner.catalog import MODELS, split_variant
from datacool.policies.models import Policy, PolicyVersion
from datacool.policies.templates import CATEGORIES, TRANSFORMATIONS
from datacool.projects.service import get_project

_ONLY_FOR = {"range": {"MNT"}, "shift": {"DATE"}}
_PROTECTIVE = {"token", "range", "delete", "shift"}


class PolicyError(ValueError):
    def __init__(self, problems: list[dict]) -> None:
        super().__init__("invalid_policy")
        self.problems = problems


def project_policy(session: Session, project_id: str) -> Policy:
    project = get_project(session, project_id)
    return session.get(Policy, project.default_policy_id)


def snapshot(session: Session, policy: Policy) -> None:
    exists = session.scalar(select(PolicyVersion.id).where(PolicyVersion.policy_id == policy.id,
                                                           PolicyVersion.version == policy.version))
    if exists is None:
        actor = current_actor.get()
        session.add(PolicyVersion(policy_id=policy.id, version=policy.version, rules=dict(policy.rules),
                                  ner=dict(policy.ner or {}), human_review_required=policy.human_review_required,
                                  actor_id=actor.id if actor else None))
        session.flush()


def validate(rules: dict, ner: dict) -> list[dict]:
    problems = []
    if set(rules) != set(CATEGORIES):
        problems.append({"field": "rules", "code": "categories_must_be_complete"})
    for category, rule in rules.items():
        t = rule.get("transformation")
        if t not in TRANSFORMATIONS:
            problems.append({"field": f"rules.{category}.transformation", "code": "unknown_transformation"})
        elif t in _ONLY_FOR and category not in _ONLY_FOR[t]:
            problems.append({"field": f"rules.{category}.transformation", "code": "transformation_not_allowed"})
        if not isinstance(rule.get("detect"), bool):
            problems.append({"field": f"rules.{category}.detect", "code": "boolean_required"})
        elif not rule["detect"] and t != "keep":
            problems.append({"field": f"rules.{category}.detect", "code": "undetected_must_be_keep"})
    if split_variant(str(ner.get("model")))[0] not in MODELS:  # a catalogued model or its ONNX variant
        problems.append({"field": "ner.model", "code": "unknown_model"})
    threshold = ner.get("threshold")
    if not isinstance(threshold, int | float) or not 0.3 <= threshold <= 0.95:
        problems.append({"field": "ner.threshold", "code": "threshold_out_of_range"})
    labels = ner.get("labels")
    if not isinstance(labels, dict) or len(labels) > 12:
        problems.append({"field": "ner.labels", "code": "labels_invalid"})
    else:
        for label, category in labels.items():
            if not (2 <= len(label) <= 40) or category not in CATEGORIES:
                problems.append({"field": "ner.labels", "code": "label_invalid"})
    return problems


def update(session: Session, project_id: str, rules: dict, ner: dict, human_review_required: bool | None) -> dict:
    policy = project_policy(session, project_id)
    rules = {c: {"if_uncertain": "distinct_token", **r} for c, r in rules.items()}
    problems = validate(rules, ner)
    if problems:
        raise PolicyError(problems)
    snapshot(session, policy)  # the version being replaced, if it had none (older projects)
    redetect = (_detection(policy.rules) != _detection(rules)) or (policy.ner or {}) != ner
    weakened = sorted(c for c in CATEGORIES if policy.rules.get(c, {}).get("transformation") in _PROTECTIVE
                      and rules[c]["transformation"] == "keep")
    policy.rules, policy.ner = rules, ner
    if human_review_required is not None:
        policy.human_review_required = human_review_required
    policy.version += 1
    snapshot(session, policy)
    audit.record(session, "policy.updated", project_id=project_id, object_type="policy", object_id=policy.id,
                 version=policy.version, redetection_needed=redetect, categories_left_in_clear=len(weakened))
    session.commit()
    return {"version": policy.version, "redetection_needed": redetect, "categories_left_in_clear": weakened}


def history(session: Session, project_id: str) -> list[PolicyVersion]:
    policy = project_policy(session, project_id)
    snapshot(session, policy)
    session.commit()
    return list(session.scalars(select(PolicyVersion).where(PolicyVersion.policy_id == policy.id)
                                .order_by(PolicyVersion.version)))


def _detection(rules: dict) -> dict:
    return {c: r.get("detect") for c, r in rules.items()}
