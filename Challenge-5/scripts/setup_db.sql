-- InjectCRM Local PostgreSQL Setup Script
-- Run as a PostgreSQL superuser (e.g., postgres).
-- Passwords are supplied via psql variables or interactive prompts (never hardcoded):
--
--   Option A (Interactive prompt):
--     psql -U postgres -f scripts/setup_db.sql
--
--   Option B (Non-interactive psql variables):
--     psql -U postgres -v app_password='<APP_PW>' -v ctf_password='<CTF_PW>' -f scripts/setup_db.sql

\if :{?app_password}
\else
\prompt 'Enter local password for injectcrm_app role: ' app_password
\endif

\if :{?ctf_password}
\else
\prompt 'Enter local password for injectcrm_ctf role: ' ctf_password
\endif

SET injectcrm.app_password = :'app_password';
SET injectcrm.ctf_password = :'ctf_password';

-- 1. Create application and restricted CTF roles (if they do not already exist)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'injectcrm_app') THEN
        EXECUTE format(
            'CREATE ROLE injectcrm_app WITH LOGIN PASSWORD %L',
            current_setting('injectcrm.app_password')
        );
    END IF;
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'injectcrm_ctf') THEN
        EXECUTE format(
            'CREATE ROLE injectcrm_ctf WITH LOGIN PASSWORD %L',
            current_setting('injectcrm.ctf_password')
        );
    END IF;
END
$$;

-- 2. Create database
SELECT 'CREATE DATABASE injectcrm OWNER injectcrm_app'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'injectcrm')\gexec

\connect injectcrm

-- 3. Lock down public schema and grant app role full privileges on public schema
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO injectcrm_app;

-- 4. Grant restricted read-only access for Stage 1 CTF search role
-- Note: Table-level SELECT on customers is granted after Alembic migrations create the tables,
-- via scripts/grant_ctf_permissions.sql.
GRANT USAGE ON SCHEMA public TO injectcrm_ctf;
ALTER DEFAULT PRIVILEGES FOR ROLE injectcrm_app IN SCHEMA public REVOKE ALL ON TABLES FROM injectcrm_ctf;
