#!/usr/bin/env bash
# ============================================================
# Control Panel — PostgreSQL setup
# Usage: sudo bash prepare_postgres_ubuntu.sh [DB_NAME] [DB_USER] [DB_PASS]
# ============================================================
set -Eeuo pipefail

DB_NAME="${1:-control_panel_db}"
DB_USER="${2:-control_panel_user}"
DB_PASS="${3:-}"

if [[ -z "$DB_PASS" ]]; then
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    echo " Foydalanish: sudo bash prepare_postgres_ubuntu.sh DB_NOMI DB_USER 'KUCHLI_PAROL'" >&2
    echo " Misol:       sudo bash prepare_postgres_ubuntu.sh control_panel_db control_panel_user 'V3ryStr0ng!Pass'" >&2
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    exit 1
fi

[[ $EUID -eq 0 ]] || { echo "Root bilan ishga tushiring: sudo bash $0 ..." >&2; exit 1; }

echo "[postgres] PostgreSQL servisi ishga tushirilmoqda..."
systemctl enable postgresql
systemctl start postgresql

echo "[postgres] Rol va database yaratilmoqda: $DB_NAME / $DB_USER ..."
sudo -u postgres psql <<SQL
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = '$DB_USER') THEN
        CREATE ROLE "$DB_USER" WITH LOGIN PASSWORD '$DB_PASS';
        RAISE NOTICE 'Role created: $DB_USER';
    ELSE
        ALTER ROLE "$DB_USER" WITH PASSWORD '$DB_PASS';
        RAISE NOTICE 'Role password updated: $DB_USER';
    END IF;
END
\$\$;

SELECT 'CREATE DATABASE "$DB_NAME" OWNER "$DB_USER" ENCODING UTF8 LC_COLLATE ''en_US.UTF-8'' LC_CTYPE ''en_US.UTF-8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$DB_NAME')\gexec

GRANT ALL PRIVILEGES ON DATABASE "$DB_NAME" TO "$DB_USER";
SQL

# Grant schema access (PostgreSQL 15+)
sudo -u postgres psql -d "$DB_NAME" -c "GRANT ALL ON SCHEMA public TO \"$DB_USER\";" 2>/dev/null || true
sudo -u postgres psql -d "$DB_NAME" -c "ALTER DATABASE \"$DB_NAME\" OWNER TO \"$DB_USER\";" 2>/dev/null || true

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  [OK] PostgreSQL tayyor"
echo "  Database : $DB_NAME"
echo "  User     : $DB_USER"
echo ""
echo "  .env ga quyidagilarni yozing:"
echo "  DB_ENGINE=postgres"
echo "  POSTGRES_DB=$DB_NAME"
echo "  POSTGRES_USER=$DB_USER"
echo "  POSTGRES_PASSWORD=<sizning parolingiz>"
echo "  POSTGRES_HOST=127.0.0.1"
echo "  POSTGRES_PORT=5432"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
