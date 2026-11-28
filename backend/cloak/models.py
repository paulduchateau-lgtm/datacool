"""Registers every ORM model so ``Base.metadata`` knows all tables."""

from cloak.audit.models import AuditEvent  # noqa: F401
from cloak.documents.models import Document  # noqa: F401
from cloak.entity_resolution.models import Entity, EntityAlias, EntityOccurrence  # noqa: F401
from cloak.exports.models import Export  # noqa: F401
from cloak.jobs.models import Job  # noqa: F401
from cloak.policies.models import Policy  # noqa: F401
from cloak.projects.models import Project  # noqa: F401
from cloak.validation.models import ValidationResult  # noqa: F401
from cloak.vault.models import Mapping, MappingVersion, ProjectKey  # noqa: F401
