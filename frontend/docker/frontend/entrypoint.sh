#!/bin/sh
# ═══════════════════════════════════════════════════════════
# DataForge AI — Runtime Environment Injection
# Injects VITE_API_URL into the built index.html at container startup
# This allows the same Docker image to work across environments
# ═══════════════════════════════════════════════════════════

set -e

INDEX_FILE="/usr/share/nginx/html/index.html"

# Only inject if the env var is set AND index.html exists
if [ -n "$VITE_API_URL" ] && [ -f "$INDEX_FILE" ]; then
  echo "🔧 Injecting API URL: $VITE_API_URL"
  
  # Insert a script tag before </head> that sets the runtime config
  sed -i "s|</head>|<script>window.__DATAFORGE_API_URL__=\"${VITE_API_URL}\";</script></head>|" "$INDEX_FILE"
  
  echo "✅ Runtime config injected into index.html"
else
  echo "ℹ️  No VITE_API_URL set — using same-origin API calls (proxy mode)"
fi

# Create a simple health endpoint for the nginx health check
mkdir -p /usr/share/nginx/html
cat > /usr/share/nginx/html/health <<EOF
{"status": "ok", "service": "dataforge-frontend"}
EOF
