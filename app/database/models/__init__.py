"""ORM model exports.

Importing this module loads every mapped class so Alembic can see them through
``Base.metadata``.
"""

from app.database.models.audit_event import AuditEvent
from app.database.models.canonical_person import CanonicalPerson
from app.database.models.canonical_person_profile import CanonicalPersonProfile
from app.database.models.canonical_person_version import CanonicalPersonVersion
from app.database.models.data_source import DataSource
from app.database.models.entity_resolution_candidate import EntityResolutionCandidate
from app.database.models.entity_resolution_run import EntityResolutionRun
from app.database.models.entity_resolution_signal import EntityResolutionSignal
from app.database.models.external_profile import ExternalProfile
from app.database.models.external_profile_attribute import ExternalProfileAttribute
from app.database.models.ingestion_run import IngestionRun
from app.database.models.job_event import JobEvent
from app.database.models.llm_summary import LLMSummary
from app.database.models.raw_external_response import RawExternalResponse

__all__ = [
    "AuditEvent",
    "CanonicalPerson",
    "CanonicalPersonProfile",
    "CanonicalPersonVersion",
    "DataSource",
    "EntityResolutionCandidate",
    "EntityResolutionRun",
    "EntityResolutionSignal",
    "ExternalProfile",
    "ExternalProfileAttribute",
    "IngestionRun",
    "JobEvent",
    "LLMSummary",
    "RawExternalResponse",
]
