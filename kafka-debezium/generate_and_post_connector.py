# ...existing code...
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

# read from env with sensible defaults for Docker Compose
db_host = os.getenv("POSTGRES_HOST", "postgres")
db_port = os.getenv("POSTGRES_PORT", "5432")
db_user = os.getenv("POSTGRES_USER", "postgres")
db_pass = os.getenv("POSTGRES_PASSWORD", "postgres")
db_name = os.getenv("POSTGRES_DB", "banking")

connect_url = os.getenv("CONNECT_URL", "http://localhost:8083")
connect_health_url = connect_url.rstrip("/") + "/"

if db_host in ("localhost", "127.0.0.1"):
    print("Warning: POSTGRES_HOST is set to localhost. From Debezium (container) use the compose service name (e.g. 'postgres').")

if not all([db_user, db_pass, db_name]):
    raise SystemExit("Missing POSTGRES_USER, POSTGRES_PASSWORD or POSTGRES_DB in environment.")

# quick reachability check for Connect REST API
try:
    resp = requests.get(connect_health_url, timeout=5)
    if resp.status_code >= 400:
        print(f"Warning: Connect returned status {resp.status_code}")
except requests.exceptions.RequestException:
    raise SystemExit(f"Failed to reach Debezium Connect at {connect_url}. Is the Connect service running and port forwarded? Try: docker compose up -d connect && docker compose logs -f connect")

connector_config = {
    "name": "postgres-connector",
    "config": {
        "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
        "database.hostname": db_host,
        "database.port": db_port,
        "database.user": db_user,
        "database.password": db_pass,
        "database.dbname": db_name,
        "topic.prefix": "banking_server",
        "table.include.list": "banking.customers,banking.accounts,banking.transactions",
        "plugin.name": "pgoutput",
        "slot.name": "banking_slot",
        "publication.autocreate.mode": "filtered",
        "tombstones.on.delete": "false",
        "decimal.handling.mode": "double",
    },
}

url = connect_url.rstrip("/") + "/connectors"
headers = {"Content-Type": "application/json"}

try:
    response = requests.post(url, headers=headers, data=json.dumps(connector_config), timeout=10)
except requests.exceptions.RequestException as e:
    raise SystemExit(f"Failed to reach Debezium Connect at {url}: {e}")

if response.status_code == 201:
    print("✅ Connector created successfully!")
elif response.status_code == 409:
    print("⚠️ Connector already exists.")
else:
    print(f"❌ Failed to create connector ({response.status_code}): {response.text}")
# ...existing code...