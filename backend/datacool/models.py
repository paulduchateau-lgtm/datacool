"""Registers every ORM model so ``Base.metadata`` knows all tables."""

from datacool.accounts.models import ServiceAccount  # noqa: F401
from datacool.audit.models import AuditEvent  # noqa: F401
from datacool.documents.models import Document  # noqa: F401
from datacool.entity_resolution.models import (  # noqa: F401
    DictionaryTerm,
    Entity,
    EntityAlias,
    EntityExternalRef,
    EntityOccurrence,
    EntitySuggestion,
)
from datacool.exports.models import Export  # noqa: F401
from datacool.idempotency.models import IdempotencyRecord  # noqa: F401
from datacool.jobs.models import Job  # noqa: F401
from datacool.policies.models import Policy, PolicyVersion  # noqa: F401
from datacool.projects.models import Project  # noqa: F401
from datacool.structured.models import ColumnGroup, ColumnRule  # noqa: F401
from datacool.transmissions.models import Transmission  # noqa: F401
from datacool.validation.models import ValidationResult  # noqa: F401
from datacool.vault.models import Mapping, MappingVersion, ProjectKey  # noqa: F401
