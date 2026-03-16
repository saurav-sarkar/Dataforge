#!/usr/bin/env python3
"""
generate_deployment_html.py

Generates an EMAIL-SAFE HTML deployment announcement
for DEV environment from:
  - .env
  - docker-compose.yml

Output:
  Announce-Deployment.html
"""

import re
import yaml
from datetime import datetime

ENV_FILE = ".env"
COMPOSE_FILE = "docker-compose.yml"
OUTPUT_FILE = "Announce-DataForgeAI-Deployment.html"


# -------------------------------------------------
# Helpers
# -------------------------------------------------
def load_env(path):
    env = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            env[key.strip()] = val.strip()
    return env


def expand_vars(value, env):
    """Replace ${VAR} with value from .env"""
    def repl(match):
        return env.get(match.group(1), match.group(0))
    return re.sub(r"\$\{([^}]+)\}", repl, value)


def normalize_ports(ports, env):
    results = []
    for p in ports or []:
        if isinstance(p, str):
            p = expand_vars(p, env)
            parts = p.split(":")
            if len(parts) == 2:
                results.append(f"{parts[0]} → {parts[1]}")
            elif len(parts) == 3:
                results.append(f"{parts[1]} → {parts[2]}")
    return ", ".join(results) if results else "—"


# -------------------------------------------------
# Load Configuration
# -------------------------------------------------
env = load_env(ENV_FILE)

with open(COMPOSE_FILE, "r", encoding="utf-8") as f:
    compose = yaml.safe_load(f)

services = compose.get("services", {})
now = datetime.now().strftime("%d %b %Y %H:%M")


# -------------------------------------------------
# Build Docker Services Table
# -------------------------------------------------
service_rows = ""
for name, cfg in services.items():
    ports = normalize_ports(cfg.get("ports"), env)
    image = cfg.get("image", "")
    container = cfg.get("container_name", name)
    health = "Yes" if "healthcheck" in cfg else "No"

    service_rows += f"""
<tr>
  <td>{name}</td>
  <td>{container}</td>
  <td>{image}</td>
  <td>{ports}</td>
  <td>{health}</td>
</tr>
"""


# -------------------------------------------------
# Application Credentials Table
# -------------------------------------------------
credentials_table = f"""
<h3>Application Login Credentials (DEV)</h3>
<table width="100%" border="1" cellpadding="6" cellspacing="0">
<tr style="background:#e6e6e6;">
<th>Application</th>
<th>URL</th>
<th>Username</th>
<th>Password</th>
<th>Notes</th>
</tr>

<tr>
<td><b>DataForge AI – DASM</b></td>
<td>http://localhost:{env.get("API_PORT")}</td>
<td><b>Admin</b></td>
<td><b>Admin</b></td>
<td>Default application admin user</td>
</tr>

<tr>
<td>Flower</td>
<td>http://localhost:{env.get("FLOWER_PORT")}</td>
<td>{env.get("FLOWER_USER", "admin")}</td>
<td>{env.get("FLOWER_PASSWORD")}</td>
<td>Celery task monitoring</td>
</tr>

<tr>
<td>Grafana</td>
<td>http://localhost:{env.get("GRAFANA_PORT")}</td>
<td>{env.get("GRAFANA_ADMIN_USER")}</td>
<td>{env.get("GRAFANA_ADMIN_PASSWORD")}</td>
<td>Metrics dashboards</td>
</tr>

<tr>
<td>MinIO Console</td>
<td>http://localhost:{env.get("MINIO_CONSOLE_PORT")}</td>
<td>{env.get("MINIO_ROOT_USER")}</td>
<td>{env.get("MINIO_ROOT_PASSWORD")}</td>
<td>Object storage</td>
</tr>
</table>
"""


# -------------------------------------------------
# EMAIL-SAFE HTML
# -------------------------------------------------
html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>DEV Deployment Announcement</title>
</head>

<body style="font-family:Segoe UI, Arial, sans-serif; background:#ffffff; color:#000000;">

<table width="100%" cellpadding="0" cellspacing="0">
<tr>
<td align="center">

<table width="900" cellpadding="10" cellspacing="0" style="border:1px solid #cccccc;">

<tr style="background:#f2f2f2;">
<td>
<b>Deployment Announcement – DataForge AI (DASM)</b><br>
Environment: <b>DEV</b><br>
Generated: {now}
</td>
</tr>

<tr>
<td>

<p>Hello Team,</p>

<p>
The <b>DataForge AI – DASM</b> application has been successfully deployed in the <b>DEV environment</b>.
Below are the complete access details and credentials.
</p>

<h3>Application Access</h3>
<table width="100%" border="1" cellpadding="6" cellspacing="0">
<tr><td>Backend API</td><td>http://localhost:{env.get("API_PORT")}</td></tr>
<tr><td>Swagger</td><td>http://localhost:{env.get("API_PORT")}/docs</td></tr>
<tr><td>Flower</td><td>http://localhost:{env.get("FLOWER_PORT")}</td></tr>
<tr><td>Grafana</td><td>http://localhost:{env.get("GRAFANA_PORT")}</td></tr>
<tr><td>MinIO Console</td><td>http://localhost:{env.get("MINIO_CONSOLE_PORT")}</td></tr>
</table>

<br>
{credentials_table}
<br>

<h3>Database Credentials</h3>
<table width="100%" border="1" cellpadding="6" cellspacing="0">
<tr><td>Platform DB</td><td>{env.get("PLATFORM_DATABASE_URL")}</td></tr>
<tr><td>Client DB</td><td>{env.get("CLIENT_DATA_DATABASE_URL")}</td></tr>
</table>

<br>

<h3>Docker Services</h3>
<table width="100%" border="1" cellpadding="6" cellspacing="0">
<tr style="background:#e6e6e6;">
<th>Service</th>
<th>Container</th>
<th>Image</th>
<th>Ports</th>
<th>Healthcheck</th>
</tr>
{service_rows}
</table>

<br>

<h3>Health Check Commands</h3>
<pre>
docker ps
docker inspect --format='{{.Name}} => {{.State.Health.Status}}' $(docker ps -q)
</pre>

<p>
<b>DEV use only.</b> All credentials are default and must not be used in higher environments.
</p>

<p>
Regards,<br>
<b>Software Configuration Team</b>
</p>

</td>
</tr>

</table>

</td>
</tr>
</table>

</body>
</html>
"""

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Email-ready HTML generated: {OUTPUT_FILE}")
