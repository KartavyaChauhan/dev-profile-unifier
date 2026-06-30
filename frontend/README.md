# Dev Profile Unifier Frontend

Production React frontend for the Dev Profile Unifier FastAPI backend.

## Stack

- React 19
- TypeScript
- Vite
- TailwindCSS
- shadcn-style reusable UI primitives
- TanStack Query
- React Router
- Axios
- Recharts
- Lucide Icons

## Run

1. Install dependencies

```bash
npm install
```

2. Set backend URL (optional if backend runs on `http://localhost:8000`)

```bash
# .env.local
VITE_API_BASE_URL=http://localhost:8000
```

3. Start development server

```bash
npm run dev
```

4. Production build

```bash
npm run build
```

## Architecture

```text
src/
  api/
  components/
    common/
    navigation/
    theme/
    ui/
  features/
    admin/
    canonical/
    dashboard/
    health/
    metrics/
    pipeline/
    resolve/
  hooks/
  layouts/
  routes/
  types/
  utils/
```

## Implemented Pages

- Dashboard
- Resolve Profile
- Canonical Profiles (list + detail)
- Pipeline Runs
- Health
- Metrics
- Admin

## API Endpoints Consumed

- `POST /profiles/resolve`
- `GET /profiles`
- `GET /profiles/{id}`
- `GET /canonical/{id}`
- `GET /providers`
- `GET /jobs/{id}`
- `GET /health`
- `GET /metrics`
- `GET /admin/ingestions`
- `GET /admin/entity-resolution`
- `GET /admin/llm-summaries`
- `GET /admin/pipeline-runs`
- `GET /admin/errors`
