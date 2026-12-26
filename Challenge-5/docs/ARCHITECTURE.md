# InjectCRM Architecture

## Overview

InjectCRM uses a **modular monolith** architecture with a React SPA frontend, a FastAPI REST backend, and a PostgreSQL relational database.

```
React + Vite SPA (localhost:5173)
        │  /api/* (Vite dev proxy + Bearer JWT)
        ▼
FastAPI Backend (localhost:8000)
  ├── /api/auth       ──► JWT issuance & user profile
  ├── /api/customers  ──► CRM customer listing, dashboard, Stage 1 search
  ├── /api/challenges ──► Stage metadata, flag verification, progress
  └── /api/settings   ──► ADMIN-only system configuration
        │
        ├──► Primary Pool (injectcrm_app) ──► All tables
        └──► Isolated Pool (injectcrm_ctf) ──► SELECT-only on `customers`
```

## Database Design

All schema migrations are managed by **Alembic** in `database/migrations/`.

Core tables:
- `roles` — `ADMIN`, `SALES_MANAGER`, `SALES_REPRESENTATIVE`
- `users` — CRM user accounts with bcrypt password hashes and foreign key to `roles`
- `customers` — Fictional CRM accounts (`is_hidden` separates standard records from the Stage 1 target)
- `leads` — Fictional sales leads (used for Dashboard KPIs in Phase 1; Stage 2 target in Phase 2)
- `challenge_stages` — Metadata and unlock status for the 5 planned stages
- `challenge_flags` — Server-side flag values and educational explanations (isolated from CRM business tables)
- `challenge_progress` — Per-user completion state, attempt counter, and UTC timestamps

## Authentication & RBAC Flow

1. `POST /api/auth/login` verifies credentials against bcrypt hashes in `users` and issues an HS256 JWT containing `sub` (email) and `role`.
2. Protected routes use `get_current_user` and `require_roles(...)` in `backend/app/core/deps.py`.
3. Role restrictions are enforced on the backend:
   - `SALES_REPRESENTATIVE` sees only assigned visible customers on `GET /api/customers`.
   - `ADMIN` and `SALES_MANAGER` see all visible customers on `GET /api/customers`.
   - `GET /api/settings` is restricted strictly to `ADMIN`.

## Challenge Tracking

`GET /api/challenges` returns stage metadata and per-user completion status without ever exposing `challenge_flags`. `POST /api/challenges/submit` validates submitted flags on the server, increments `attempts`, records `completed_at` in UTC, and returns root-cause and remediation notes upon success.
