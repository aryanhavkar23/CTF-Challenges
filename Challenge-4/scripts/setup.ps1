# BLACK LEDGER - PostgreSQL Database & Role Setup (Local Only)
# Prompts interactively for the local postgres superuser password via psql.
# Never hardcodes or stores superuser credentials.

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $ProjectRoot ".env"

if (-not (Test-Path $EnvFile)) {
    Write-Error ".env file not found at $EnvFile. Copy .env.example to .env first."
}

$EnvVars = @{}
Get-Content $EnvFile | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
        $EnvVars[$matches[1].Trim()] = $matches[2].Trim()
    }
}

$DbHost = if ($EnvVars["POSTGRES_HOST"]) { $EnvVars["POSTGRES_HOST"] } else { "127.0.0.1" }
$DbPort = if ($EnvVars["POSTGRES_PORT"]) { $EnvVars["POSTGRES_PORT"] } else { "5432" }
$DbName = if ($EnvVars["POSTGRES_DB"]) { $EnvVars["POSTGRES_DB"] } else { "black_ledger" }
$DbUser = if ($EnvVars["POSTGRES_USER"]) { $EnvVars["POSTGRES_USER"] } else { "black_ledger_user" }
$DbPass = $EnvVars["POSTGRES_PASSWORD"]

if (-not $DbPass) {
    Write-Error "POSTGRES_PASSWORD is empty in .env"
}

$EscapedPass = $DbPass.Replace("'", "''")

$Sql = @"
DO `$`$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = '$DbUser') THEN
        CREATE ROLE $DbUser WITH LOGIN PASSWORD '$EscapedPass';
    ELSE
        ALTER ROLE $DbUser WITH LOGIN PASSWORD '$EscapedPass';
    END IF;
END
`$`$;

SELECT 'CREATE DATABASE $DbName OWNER $DbUser'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$DbName')\gexec

GRANT ALL PRIVILEGES ON DATABASE $DbName TO $DbUser;
"@

Write-Host "Creating role '$DbUser' and database '$DbName' on $DbHost`:$DbPort..."
Write-Host "You may be prompted by psql for your local 'postgres' superuser password."
$Sql | psql -h $DbHost -p $DbPort -U postgres -v ON_ERROR_STOP=1

Write-Host "Applying initial schema migration..."
$env:PGPASSWORD = $DbPass
try {
    psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -v ON_ERROR_STOP=1 -f (Join-Path $ProjectRoot "database\migrations\001_initial_schema.sql")
} finally {
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}

Write-Host "Seeding deterministic fictional dataset..."
& (Join-Path $ProjectRoot "backend\.venv\Scripts\python.exe") (Join-Path $ProjectRoot "database\seeds\seed_data.py")

Write-Host "BLACK LEDGER database setup complete."
