# Next Week Plan

## If I Had One More Week

The current system fulfills the assignment requirements end-to-end, including multi-provider ingestion, entity resolution, canonical profile generation, Gemini enrichment, observability, REST APIs, and a production-style dashboard.

Given an additional week, I would focus on improving the system in the following priority order.

---

## 1. Smarter Entity Resolution (Highest Priority)

The current weighted rule-based engine performs well for deterministic and moderately ambiguous cases. However, the confidence weights are manually designed.

My first priority would be replacing manually tuned weights with a learned ranking model trained on labeled profile pairs. This would improve matching accuracy while reducing manual tuning as more providers are added.

Expected impact:

- Higher precision and recall
- Reduced false positives
- Better handling of ambiguous identities

---

## 2. Asynchronous Pipeline Execution

Currently, profile resolution executes synchronously.

For production-scale workloads, I would move ingestion and enrichment into background workers using Celery or a Redis-backed job queue. The frontend would receive a job ID and stream progress until completion.

Expected impact:

- Faster API response times
- Better scalability
- Improved user experience

---

## 3. Caching External APIs

Repeated requests for the same developer currently trigger fresh API calls.

Introducing Redis caching with configurable expiration would significantly reduce external API usage while improving response latency and helping stay within provider rate limits.

Expected impact:

- Lower latency
- Reduced API quota consumption
- Better resilience during traffic spikes

---

## 4. Semantic Profile Matching

Current entity resolution primarily relies on structured fields such as usernames, websites, locations, and technology overlap.

I would extend this using vector embeddings for biographies, project descriptions, repositories, and articles, allowing semantic similarity to contribute to identity matching.

Expected impact:

- Better handling of incomplete or noisy profile data
- Improved matching across heterogeneous platforms

---

## 5. Additional Data Sources

The architecture was intentionally designed to support new providers with minimal changes.

Potential additions include:

- LinkedIn (subject to API availability)
- GitLab
- Kaggle
- Medium
- LeetCode
- Codeforces

Because providers implement a shared interface, integrating additional platforms would primarily involve implementing a new client and mapper.

---

## 6. Production Observability

The current dashboard provides useful operational metrics, but production deployments typically require richer monitoring.

Future improvements would include:

- Prometheus metrics
- Grafana dashboards
- Distributed tracing with OpenTelemetry
- Structured centralized logging
- Alerting for provider failures and latency spikes

---

## 7. Security and Authentication

The current project is intentionally lightweight for the assignment.

For production deployment, I would add:

- JWT authentication
- Role-based access control (RBAC)
- API rate limiting
- Request quotas
- Audit logging
- Secret management through cloud providers

---

## 8. CI/CD Pipeline

Finally, I would automate the development workflow using GitHub Actions.

The pipeline would include:

- Ruff
- MyPy
- Pytest
- Frontend build
- Docker image creation
- Automatic deployment to Render

This would ensure every commit is validated before deployment.

---

# Closing Thoughts

The current implementation prioritizes correctness, maintainability, explainability, and extensibility over prematurely optimizing for scale.

If given another week, my focus would shift from adding new features to improving scalability, automation, observability, and matching accuracy while preserving the modular architecture already established.