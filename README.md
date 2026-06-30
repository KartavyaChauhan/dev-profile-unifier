# Dev Profile Unifier

> AI-powered developer identity resolution platform that aggregates fragmented developer profiles across multiple public platforms into a unified canonical profile using deterministic matching, probabilistic scoring, and LLM-assisted verification.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Production-green)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB)
![Postgres](https://img.shields.io/badge/PostgreSQL-Supabase-green)
![License](https://img.shields.io/badge/License-MIT-orange)

---

# Table of Contents

- Overview
- Features
- Architecture
- Technology Stack
- Project Structure
- System Workflow
- Database Design
- Entity Resolution
- Canonical Profile Generation
- Gemini Verification
- REST API
- Dashboard
- Observability
- Testing
- Local Setup
- Deployment
- AI Assistance
- Future Improvements

---

# Overview

Developers usually have multiple online identities spread across platforms like GitHub, Stack Overflow, Dev.to, and Hacker News. Every platform exposes only part of the developer's profile.

GitHub shows repositories and programming languages.

Stack Overflow shows technical expertise.

Dev.to shows articles and interests.

Hacker News shows discussions and community engagement.

This project combines those fragmented identities into a **single canonical developer profile**.

The system was developed as the submission for the **Effiflo AI Data Engineer Take Home Assignment** and focuses heavily on:

- scalable architecture
- schema design
- explainable entity resolution
- observability
- extensibility
- production-ready backend practices

---

# Key Features

## Multi-provider ingestion

Supports all four required providers.

| Provider | Status |
|----------|--------|
| GitHub REST API | ✅ |
| Stack Overflow | ✅ |
| Dev.to | ✅ |
| Hacker News (Algolia) | ✅ |

Each provider independently supports

- profile retrieval
- activity retrieval
- metadata collection
- raw response persistence
- normalized mapping

---

## Generic ingestion framework

Instead of writing GitHub-specific code everywhere, the project introduces a provider-neutral ingestion architecture.

```
Provider Client
        │
        ▼
Provider Mapper
        │
        ▼
Generic Orchestrator
        │
        ▼
Repository Layer
        │
        ▼
Database
```

Adding another provider only requires implementing

- Client
- Mapper

and registering it with the orchestrator.

No orchestration logic changes are required.

---

## Explainable Entity Resolution

Profiles are compared using multiple independent signals.

Examples include

- username similarity
- GitHub links
- personal website
- display name
- location
- company
- bio similarity
- technology overlap

Each signal contributes a weighted score.

Unlike black-box matching, every decision includes an explanation.

Example

```json
{
  "decision": "MATCH",
  "confidence": 91,
  "signals": [
    {
      "type": "github_link",
      "score": 40
    },
    {
      "type": "username",
      "score": 35
    },
    {
      "type": "location",
      "score": 16
    }
  ]
}
```

---

## LLM Assisted Verification

When deterministic rules cannot confidently determine identity, the system invokes **Google Gemini 2.5 Flash**.

Gemini evaluates

- profile descriptions
- technical interests
- websites
- locations
- programming activity
- profile consistency

and returns

- confidence
- decision
- reasoning

This significantly reduces false positives while avoiding unnecessary LLM usage.

---

## Canonical Profiles

Multiple external accounts belonging to the same person are merged into one canonical profile.

```
GitHub

+

StackOverflow

+

Dev.to

+

HackerNews

↓

Canonical Person
```

The canonical profile stores

- merged attributes
- source provenance
- confidence score
- version history
- timestamps

---

## Version History

Every canonical profile update creates a new version.

Benefits include

- audit trail
- rollback support
- historical comparison
- reproducibility

---

## Dashboard

The project also includes a React dashboard providing

- Pipeline monitoring
- Canonical Profiles
- Profile Resolution
- Metrics
- Health Checks
- Provider Status
- Admin views

---

# Architecture

```
                 React Dashboard
                        │
                        ▼
                 FastAPI REST API
                        │
                        ▼
           Identity Pipeline Orchestrator
                        │
      ┌───────────┬────────────┬────────────┬───────────┐
      ▼           ▼            ▼            ▼
   GitHub   StackOverflow    Dev.to   Hacker News
      │           │            │            │
      └───────────┴────────────┴────────────┘
                        │
                        ▼
             Generic Ingestion Framework
                        │
                        ▼
            Entity Resolution Engine
                        │
            ┌───────────┴───────────┐
            ▼                       ▼
      High Confidence         Medium Confidence
            │                       │
            ▼                       ▼
   Canonical Builder         Gemini Verification
            │                       │
            └───────────┬───────────┘
                        ▼
                 Canonical Profile
                        │
                        ▼
                    PostgreSQL
                     (Supabase)
```

---

# Technology Stack

## Backend

- Python 3.11
- FastAPI
- SQLAlchemy 2
- Pydantic v2
- PostgreSQL
- Alembic
- HTTPX

---

## Frontend

- React
- TypeScript
- Vite
- TailwindCSS
- React Query
- React Router
- Recharts

---

## AI

- Google Gemini 2.5 Flash

---

## Database

- PostgreSQL
- Supabase

---

## Tooling

- Pytest
- Ruff
- MyPy

---

# Project Structure

```text
app/
├── admin/
├── api/
├── canonical/
├── dashboard/
├── database/
├── devto/
├── entity_resolution/
├── gemini/
├── github/
├── hackernews/
├── ingestion/
├── pipeline/
├── stackoverflow/
├── utils/

frontend/
├── src/
│   ├── api/
│   ├── components/
│   ├── hooks/
│   ├── layouts/
│   ├── pages/
│   └── routes/

scripts/
tests/
```

---

# High Level Workflow

The complete request lifecycle is shown below.

```
User Request

      │

      ▼

FastAPI

      │

      ▼

Pipeline Orchestrator

      │

      ▼

Parallel Provider Ingestion

      │

      ▼

Raw Response Storage

      │

      ▼

Normalization

      │

      ▼

Entity Resolution

      │

      ├───────────────┐
      │               │
      ▼               ▼

MATCH          REVIEW

 │                │

 ▼                ▼

Canonical     Gemini

 Builder     Verification

      │

      ▼

Canonical Profile

      │

      ▼

REST API + Dashboard
```

---

# Design Principles

The project was designed around the following principles.

- Provider independence
- Explainable decisions
- Reproducible pipelines
- Versioned canonical entities
- Raw data preservation
- Strong separation of concerns
- Extensibility for future providers
- Production-oriented architecture

# Database Design

One of the primary goals of this project was to build a schema that can continue to evolve as new providers are introduced without requiring structural changes.

Instead of designing the database around individual providers, it is centered around **developer identities**.

The schema separates four distinct concerns:

1. Raw external responses
2. Normalized provider profiles
3. Identity resolution
4. Canonical developer profiles

This separation ensures reproducibility, auditability, and extensibility.

---

# Database Schema

```
                    ingestion_runs
                           │
                           │
            ┌──────────────┴──────────────┐
            │                             │
            ▼                             ▼
 raw_external_responses         external_profiles
                                        │
                                        │
                                        ▼
                         external_profile_attributes
                                        │
                                        ▼
                         entity_resolution_runs
                                        │
                                        ▼
                        profile_match_candidates
                                        │
                                        ▼
                           canonical_people
                                        │
               ┌────────────────────────┴────────────────────────┐
               ▼                                                 ▼
 canonical_person_profiles                         canonical_person_versions
                                        │
                                        ▼
                                 llm_summaries
```

---

# Why This Schema?

Most identity resolution systems make the mistake of storing only normalized data.

This project intentionally stores **both** raw and normalized representations.

This allows

- debugging parser issues
- reprocessing historical data
- changing normalization logic
- reproducing previous runs
- auditing LLM decisions

without making another external API request.

---

# Core Tables

## ingestion_runs

Tracks every ingestion request.

Stores

- request id
- provider
- trigger source
- status
- execution time
- timestamps
- failure reason

This table provides a complete audit trail of every ingestion performed.

---

## raw_external_responses

Stores the original provider responses exactly as returned.

Nothing is modified.

Example

```
GitHub JSON

↓

Stored unchanged
```

Benefits

- reproducibility
- debugging
- parser improvements
- historical snapshots

If normalization logic changes tomorrow, profiles can simply be rebuilt from these stored responses.

---

## external_profiles

Represents the normalized version of each provider profile.

Every provider is converted into a common representation.

Example

```
GitHub

↓

{
    username,
    display_name,
    website,
    company,
    location,
    bio
}
```

Stack Overflow

↓

Same structure

Dev.to

↓

Same structure

Hacker News

↓

Same structure

This makes downstream processing completely provider independent.

---

## external_profile_attributes

Stores provider-specific attributes that do not naturally fit into the profile table.

Examples include

GitHub

- repositories
- languages
- organizations

Stack Overflow

- reputation
- badges
- tags

Dev.to

- articles
- article tags

Hacker News

- submissions
- comments
- discussed topics

Instead of adding dozens of nullable columns, the system stores attributes as flexible key-value records.

This makes the schema future-proof.

---

## entity_resolution_runs

Every identity resolution attempt creates a record.

It stores

- compared profiles
- confidence
- decision
- execution time
- LLM involvement

This provides complete explainability.

---

## profile_match_candidates

Stores pairwise comparison results.

Example

```
GitHub Profile A

↓

Stack Overflow Profile B

↓

Confidence = 91

↓

Decision = MATCH
```

Each comparison stores

- confidence
- contributing signals
- reasoning
- deterministic flag
- timestamps

This table makes identity resolution fully auditable.

---

## canonical_people

Represents the unified developer identity.

Everything downstream references this table instead of provider-specific identities.

Example

```
Linus Torvalds

↓

Canonical Person
```

Instead of

GitHub User

Stack Overflow User

Dev.to User

Hacker News User

existing independently, they are linked to a single canonical entity.

---

## canonical_person_profiles

Stores relationships between

Canonical Person

↓

External Profiles

Example

```
Canonical Person

↓

GitHub Profile

↓

Stack Overflow Profile

↓

Dev.to Profile
```

This table preserves lineage.

Nothing is lost during merging.

---

## canonical_person_versions

Every canonical update creates a new immutable version.

Benefits

- historical snapshots
- rollback support
- auditing
- version comparison

Version history was intentionally chosen over in-place updates because identity resolution decisions may improve over time.

---

## llm_summaries

Stores every Gemini verification and profile summary.

Each record contains

- model
- prompt version
- response
- reasoning
- confidence
- latency
- token usage

Persisting LLM outputs improves reproducibility and avoids unnecessary repeated model calls.

---

# Entity Resolution Strategy

This project intentionally avoids relying solely on an LLM.

Instead, it follows a three-stage decision pipeline.

```
Profiles

      │

      ▼

Deterministic Rules

      │

      ▼

Weighted Scoring

      │

      ▼

Confidence

      │

 ┌────┴────┐

 ▼         ▼

MATCH    REVIEW

            │

            ▼

       Gemini

            │

            ▼

 Final Decision
```

This dramatically reduces both latency and LLM cost.

---

# Stage 1 — Deterministic Matching

Some signals are considered definitive.

Examples

| Signal | Score |
|---------|------:|
| Same GitHub URL | +100 |
| Same Email | +100 |
| Same Personal Website | +90 |
| Dev.to links GitHub profile | +100 |

Any sufficiently strong deterministic signal immediately produces a MATCH.

No LLM invocation is required.

---

# Stage 2 — Weighted Scoring

When deterministic evidence is unavailable, independent scoring components evaluate similarity.

Implemented scorers include

- Username
- Display Name
- Website
- Company
- Bio
- Tech Stack
- Location
- GitHub Links

Each scorer returns

```json
{
  "score": 20,
  "reason": "Company matches"
}
```

The resolver aggregates every score.

Example

| Signal | Score |
|---------|------:|
| Username | +35 |
| Company | +15 |
| Website | +25 |
| Bio | +10 |
| Different Country | -15 |

Final Confidence

```
70
```

Unlike hardcoded logic, every scorer is independent.

Adding a new rule only requires implementing another scorer.

No resolver modifications are needed.

---

# Negative Scoring

Not every signal should increase confidence.

Negative evidence is equally important.

Examples

| Signal | Score |
|---------|------:|
| Different Countries | -20 |
| Different Websites | -15 |
| Different Display Names | -40 |
| Different Companies | -15 |

This significantly reduces false positive merges.

---

# Explainability

Every resolution includes complete reasoning.

Example

```json
{
  "confidence": 88,
  "decision": "MATCH",
  "signals": [
    {
      "type": "username",
      "score": 35
    },
    {
      "type": "website",
      "score": 30
    },
    {
      "type": "location",
      "score": 23
    }
  ]
}
```

Instead of simply saying

```
Confidence = 88
```

the system can explain exactly why the profiles were merged.

This greatly improves debugging and trust in automated decisions.

---

# Gemini Verification

Only profiles with ambiguous confidence are forwarded to Gemini.

Current thresholds

| Confidence | Action |
|------------|--------|
| ≥ 85 | Automatic Match |
| 55–84 | Gemini Verification |
| < 55 | No Match |

This hybrid strategy minimizes LLM cost while still improving difficult cases.

Gemini receives

- profile summaries
- bios
- websites
- locations
- technologies
- scoring signals

and returns

- final decision
- updated confidence
- reasoning
- explanation

The complete response is persisted for auditing.

---

# Major Architectural Decisions

## Generic Provider Architecture

Providers implement a shared interface.

```
Provider Client

Provider Mapper

↓

Generic Orchestrator
```

Adding a fifth provider requires no orchestration changes.

---

## Separation of Concerns

Each layer has a single responsibility.

- Client → HTTP communication
- Mapper → Normalization
- Repository → Database
- Service → Business logic
- Pipeline → Workflow orchestration

No layer depends on provider-specific implementation details.

---

## Idempotent Ingestion

Repeated ingestion of the same profile updates existing records rather than creating duplicates.

This guarantees deterministic behavior across repeated executions.

---

## Raw Data Preservation

Raw responses are never discarded.

This enables

- replay
- debugging
- schema evolution
- normalization improvements

without additional API requests.

---

# REST API

The backend exposes production-oriented REST APIs built with FastAPI.

---

## Resolve Developer Profile

### POST `/profiles/resolve`

Starts the complete identity resolution pipeline.

### Request

```json
{
  "identifier": "torvalds"
}
```

### Pipeline

```
Identifier

↓

Provider Ingestion

↓

Normalization

↓

Entity Resolution

↓

Canonical Builder

↓

Gemini (if required)

↓

Response
```

### Response

```json
{
    "canonical_person_id":"...",
    "decision":"MATCH",
    "confidence":97.4
}
```

---

## Get Canonical Profile

### GET `/profiles/{id}`

Returns

- canonical profile
- merged attributes
- linked provider profiles
- confidence
- Gemini summary
- version information

---

## Health Endpoint

### GET `/health`

Returns

- database status
- provider availability
- Gemini status
- uptime
- latency metrics

---

## Metrics Endpoint

### GET `/metrics`

Returns

- total ingestions
- provider API usage
- average latency
- provider failures
- LLM usage
- estimated token cost

---

## Admin Endpoints

The dashboard also exposes administrative endpoints for monitoring.

Examples

```
GET /admin/ingestions

GET /admin/entity-resolution

GET /admin/pipeline-runs

GET /admin/errors

GET /admin/llm-summaries
```

---

# Dashboard

A React + TypeScript dashboard was built to visualize the complete pipeline.

Pages include

- Dashboard
- Resolve Profile
- Canonical Profiles
- Pipeline Runs
- Metrics
- Health
- Admin

---

## Dashboard Features

- live provider status
- charts
- latency metrics
- request statistics
- profile search
- canonical profile viewer
- pipeline history
- version history
- responsive layout
- loading states
- request cancellation
- timeout handling

---

# Observability

One of the project goals was to treat the application like a production service.

The system records metrics throughout every stage of execution.

Metrics currently tracked include

- total provider requests
- provider failures
- average ingestion time
- pipeline duration
- GitHub rate limits
- Gemini latency
- Gemini token usage
- estimated AI cost
- canonical profiles created
- entity resolution runs
- successful vs failed requests

This information is exposed through both the REST API and the dashboard.

---

# Running Locally

## Clone Repository

```bash
git clone https://github.com/<your-username>/dev-profile-unifier.git

cd dev-profile-unifier
```

---

## Backend Setup

Create a virtual environment

```bash
python -m venv .venv
```

Activate

Windows

```bash
.venv\Scripts\activate
```

Linux/macOS

```bash
source .venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Run database migrations

```bash
alembic upgrade head
```

Start backend

```bash
uvicorn app.main:app --reload
```

Backend runs on

```
http://localhost:8000
```

---

## Frontend Setup

```
cd frontend
```

Install dependencies

```bash
npm install
```

Run development server

```bash
npm run dev
```

Build production assets

```bash
npm run build
```

---

# Environment Variables

Create a `.env` file using `.env.example`.

Example

```env
DATABASE_URL=

SUPABASE_URL=
SUPABASE_KEY=

GITHUB_TOKEN=

STACKEXCHANGE_KEY=

GEMINI_API_KEY=

GITHUB_BASE_URL=https://api.github.com
STACKOVERFLOW_BASE_URL=https://api.stackexchange.com/2.3
DEVTO_BASE_URL=https://dev.to/api
HACKERNEWS_BASE_URL=https://hn.algolia.com/api/v1
```

---

# Testing

The project includes

- unit tests
- API tests
- smoke tests
- ingestion verification
- pipeline verification
- canonical profile verification
- Gemini verification

Run all tests

```bash
python -m pytest -q
```

Static analysis

```bash
python -m mypy app
```

Linting

```bash
python -m ruff check .
```

Build frontend

```bash
npm run build
```

---

# Deployment

The application is designed for deployment on **Render** using the free tier.

Deployment consists of

- FastAPI backend
- React frontend
- Supabase PostgreSQL
- Gemini API
- External provider APIs

No paid services are required.

---

# AI Assistance

AI tools were used throughout the development process to accelerate implementation while maintaining full ownership of the architectural decisions.

### ChatGPT

ChatGPT was primarily used during the planning and design phases to:

- understand and decompose the project requirements
- discuss architecture alternatives
- reason about database schema design
- refine the entity resolution strategy
- validate system design decisions
- review implementation approaches
- assist with debugging complex issues
- improve technical documentation

### OpenAI Codex

OpenAI Codex served as the primary implementation assistant during development.

It was used to:

- generate implementation code from well-defined architectural specifications
- scaffold modules following the planned architecture
- refactor existing components
- implement repetitive boilerplate
- assist in writing tests
- perform static analysis driven fixes
- improve code quality through iterative refinement

All generated code was manually reviewed, integrated, tested, and validated before being accepted.

The overall architecture, system decomposition, database design, workflow decisions, verification strategy, and testing process remained engineering-driven rather than prompt-driven.

---

# Trade-offs

Every engineering project involves balancing complexity with maintainability.

Some deliberate trade-offs made during development include:

- Rule-based entity resolution is used before invoking an LLM to minimize latency and API costs.
- Raw provider responses are stored despite increased storage usage because reproducibility and auditability are more valuable than storage savings.
- Provider-specific modules remain isolated behind common interfaces, making future integrations significantly easier.
- Canonical profiles are versioned instead of updated in-place, allowing historical tracking and rollback.
- Generic orchestration was prioritized over provider-specific optimizations to maximize extensibility.

---

