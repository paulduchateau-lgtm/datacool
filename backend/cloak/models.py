"""Registers every ORM model so ``Base.metadata`` knows all tables."""

from cloak.accounts.models import ServiceAccount  # noqa: F401
from cloak.audit.models import AuditEvent  # noqa: F401
from cloak.documents.models import Document  # noqa: F401
from cloak.entity_resolution.models import (  # noqa: F401
    DictionaryTerm,
    Entity,
    EntityAlias,
    EntityExternalRef,
    EntityOccurrence,
    EntitySuggestion,
)
from cloak.exports.models import Export  # noqa: F401
from cloak.idempotency.models import IdempotencyRecord  # noqa: F401
from cloak.jobs.models import Job  # noqa: F401
from cloak.policies.models import Policy, PolicyVersion  # noqa: F401
from cloak.projects.models import Project  # noqa: F401
from cloak.structured.models import ColumnGroup, ColumnRule  # noqa: F401
from cloak.transmissions.models import Transmission  # noqa: F401
from cloak.validation.models import ValidationResult  # noqa: F401
from cloak.vault.models import Mapping, MappingVersion, ProjectKey  # noqa: F401
