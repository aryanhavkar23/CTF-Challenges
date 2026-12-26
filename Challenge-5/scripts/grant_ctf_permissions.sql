-- Run after Alembic migrations (`alembic upgrade head`) as postgres or injectcrm_app:
--   psql -U postgres -d injectcrm -f scripts/grant_ctf_permissions.sql

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM injectcrm_ctf;
GRANT SELECT (id, full_name, email, company, phone, status, account_tier, notes, is_hidden, assigned_rep_id, created_at)
    ON TABLE customers TO injectcrm_ctf;
