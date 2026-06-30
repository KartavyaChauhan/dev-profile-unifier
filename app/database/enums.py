"""Database enums used by the persistence layer."""

from __future__ import annotations

from enum import StrEnum


class IngestionRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    PARTIAL = "partial"
    CANCELED = "canceled"


class TriggerType(StrEnum):
    API_REQUEST = "api_request"
    SCHEDULED = "scheduled"
    MANUAL = "manual"
    REPROCESSING = "reprocessing"


class CanonicalPersonStatus(StrEnum):
    ACTIVE = "active"
    MERGED = "merged"
    SUPPRESSED = "suppressed"
    NEEDS_REVIEW = "needs_review"


class LinkStatus(StrEnum):
    ACTIVE = "active"
    REJECTED = "rejected"
    UNLINKED = "unlinked"
    NEEDS_REVIEW = "needs_review"


class LinkActorType(StrEnum):
    SYSTEM = "system"
    HUMAN = "human"
    IMPORT = "import"


class ResolutionRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"


class CandidateType(StrEnum):
    PROFILE_TO_PROFILE = "profile_to_profile"
    PROFILE_TO_PERSON = "profile_to_person"
    PERSON_TO_PERSON = "person_to_person"


class ResolutionDecision(StrEnum):
    MATCH = "match"
    POSSIBLE_MATCH = "possible_match"
    NO_MATCH = "no_match"
    NEEDS_REVIEW = "needs_review"
    AUTO_LINKED = "auto_linked"
    REJECTED = "rejected"
    MANUAL_OVERRIDE = "manual_override"


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELED = "canceled"
