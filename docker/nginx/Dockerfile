# ═══════════════════════════════════════════════════════════
# DataForge AI — Nginx Reverse Proxy
# Routes: /api/* → api:8000, /ai/* → ai-gateway:8080, /* → frontend:3001
# ═══════════════════════════════════════════════════════════

FROM nginx:alpine

# Copy nginx configuration
COPY nginx.conf /etc/nginx/nginx.conf
COPY conf.d/ /etc/nginx/conf.d/

# Expose ports
EXPOSE 80 443

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
