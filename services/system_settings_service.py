"""
DataForge AI — System Settings Service
CRUD operations + seed data for persistent configuration.
On first startup, seeds all .env defaults into the database.
"""

import logging
from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import text

from src.models.system_setting_models import SystemSetting

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# Category Metadata
# ═══════════════════════════════════════════════════════════

CATEGORY_META = {
    "general":            {"display_name": "General",            "icon": "Settings",        "description": "Application name, environment, logging, and debug settings"},
    "ai_gateway":         {"display_name": "AI Gateway",         "icon": "Brain",           "description": "AI Gateway, provider API keys, virtual keys, and model settings"},
    "database":           {"display_name": "Database",           "icon": "Database",        "description": "Platform and client data PostgreSQL connection settings"},
    "storage":            {"display_name": "Object Storage",     "icon": "HardDrive",       "description": "MinIO / S3 object storage configuration for file uploads"},
    "redis":              {"display_name": "Cache & Queue",      "icon": "Zap",             "description": "Redis configuration for caching and Celery message broker"},
    "authentication":     {"display_name": "Authentication",     "icon": "Lock",            "description": "JWT tokens, Auth0, encryption keys, and security settings"},
    "file_processing":    {"display_name": "File Processing",    "icon": "FileUp",          "description": "Upload size limits, dataset row limits, and chunking configuration"},
    "workers":            {"display_name": "Workers & Tasks",    "icon": "Cpu",             "description": "Celery worker concurrency, timeouts, and Flower monitoring"},
    "address_validation": {"display_name": "Address Validation", "icon": "MapPin",          "description": "OpenStreetMap (OSM) geocoding and address validation settings"},
    "notifications":      {"display_name": "Notifications",      "icon": "Bell",            "description": "Slack, SMTP email, and notification channel configuration"},
    "monitoring":         {"display_name": "Monitoring",         "icon": "Activity",        "description": "Prometheus, Grafana, and ELK stack ports and credentials"},
    "network":            {"display_name": "Network & CORS",     "icon": "Globe",           "description": "API server, Nginx, CORS origins, and network port settings"},
    "oracle_discovery":   {"display_name": "Oracle Discovery",   "icon": "Radar",           "description": "Default REST API version and API families for Oracle endpoint discovery"},
}


# ═══════════════════════════════════════════════════════════
# Seed Data — maps every .env variable to the DB
# ═══════════════════════════════════════════════════════════

SEED_SETTINGS = [
    # ── General ───────────────────────────────────────────
    {"category": "general", "setting_key": "APP_NAME",    "setting_value": "DataForge AI - DASM",  "value_type": "string",  "display_name": "Application Name",    "description": "Display name of the application",     "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "general", "setting_key": "APP_VERSION", "setting_value": "1.0.0",                "value_type": "string",  "display_name": "Application Version", "description": "Semantic version of the application",  "is_secret": False, "is_readonly": True,  "display_order": 2},
    {"category": "general", "setting_key": "APP_ENV",     "setting_value": "development",          "value_type": "select",  "display_name": "Environment",         "description": "Runtime environment",                  "is_secret": False, "is_readonly": False, "display_order": 3, "select_options": "development,staging,production"},
    {"category": "general", "setting_key": "DEBUG",       "setting_value": "true",                 "value_type": "boolean", "display_name": "Debug Mode",          "description": "Enable debug logging and error details", "is_secret": False, "is_readonly": False, "display_order": 4},
    {"category": "general", "setting_key": "LOG_LEVEL",   "setting_value": "INFO",                 "value_type": "select",  "display_name": "Log Level",           "description": "Minimum log severity to capture",     "is_secret": False, "is_readonly": False, "display_order": 5, "select_options": "DEBUG,INFO,WARNING,ERROR,CRITICAL"},
    {"category": "general", "setting_key": "SQL_ECHO",    "setting_value": "false",                "value_type": "boolean", "display_name": "SQL Echo",            "description": "Log all SQL statements to console",   "is_secret": False, "is_readonly": False, "display_order": 6},
    {"category": "general", "setting_key": "LOG_FORMAT",  "setting_value": "json",                 "value_type": "select",  "display_name": "Log Format",          "description": "Structured log output format",         "is_secret": False, "is_readonly": False, "display_order": 7, "select_options": "json,text"},

    # ── AI Gateway ────────────────────────────────────────
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_PORT",              "setting_value": "8090",   "value_type": "number",   "display_name": "AI Gateway Port",              "description": "Port for the AI Gateway server",                "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_LOG_LEVEL",         "setting_value": "info",   "value_type": "select",   "display_name": "AI Gateway Log Level",         "description": "AI Gateway logging level",                      "is_secret": False, "is_readonly": False, "display_order": 2, "select_options": "debug,info,warn,error"},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_TIMEOUT_SECONDS",   "setting_value": "120",    "value_type": "number",   "display_name": "Request Timeout (s)",       "description": "Max seconds to wait for AI provider response",  "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_ENCRYPTION_KEY",    "setting_value": "",       "value_type": "password", "display_name": "Encryption Key",            "description": "Encryption key for API keys stored in AI Gateway (min 16 chars)", "is_secret": True,  "is_readonly": False, "display_order": 4},
    {"category": "ai_gateway", "setting_key": "ANTHROPIC_API_KEY",         "setting_value": "",       "value_type": "password", "display_name": "Anthropic API Key",         "description": "Claude API key from console.anthropic.com",     "is_secret": True,  "is_readonly": False, "display_order": 10},
    {"category": "ai_gateway", "setting_key": "OPENAI_API_KEY",            "setting_value": "",       "value_type": "password", "display_name": "OpenAI API Key",            "description": "GPT-4 API key from platform.openai.com",        "is_secret": True,  "is_readonly": False, "display_order": 11},
    {"category": "ai_gateway", "setting_key": "GOOGLE_AI_API_KEY",         "setting_value": "",       "value_type": "password", "display_name": "Google AI API Key",         "description": "Gemini API key from aistudio.google.com",       "is_secret": True,  "is_readonly": False, "display_order": 12},
    {"category": "ai_gateway", "setting_key": "AWS_ACCESS_KEY_ID",         "setting_value": "",       "value_type": "password", "display_name": "AWS Access Key ID",         "description": "AWS credentials for Bedrock Claude/Titan models", "is_secret": True,  "is_readonly": False, "display_order": 13},
    {"category": "ai_gateway", "setting_key": "AWS_SECRET_ACCESS_KEY",     "setting_value": "",       "value_type": "password", "display_name": "AWS Secret Access Key",     "description": "AWS secret key for Bedrock",                    "is_secret": True,  "is_readonly": False, "display_order": 14},
    {"category": "ai_gateway", "setting_key": "AWS_REGION",                "setting_value": "us-east-1", "value_type": "string", "display_name": "AWS Region",               "description": "AWS region for Bedrock service",                "is_secret": False, "is_readonly": False, "display_order": 15},
    {"category": "ai_gateway", "setting_key": "AZURE_OPENAI_API_KEY",      "setting_value": "",       "value_type": "password", "display_name": "Azure OpenAI API Key",      "description": "API key for Azure OpenAI service",              "is_secret": True,  "is_readonly": False, "display_order": 16},
    {"category": "ai_gateway", "setting_key": "AZURE_OPENAI_ENDPOINT",     "setting_value": "",       "value_type": "string",   "display_name": "Azure OpenAI Endpoint",     "description": "Azure OpenAI resource endpoint URL",            "is_secret": False, "is_readonly": False, "display_order": 17},
    {"category": "ai_gateway", "setting_key": "OLLAMA_PORT",               "setting_value": "11434",  "value_type": "number",   "display_name": "Ollama Port",               "description": "Local LLM (Ollama) server port",                "is_secret": False, "is_readonly": False, "display_order": 18},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_VK_FIELD_MAPPING",  "setting_value": "vk-dataforge-mapping-001",   "value_type": "string", "display_name": "VK: Field Mapping",   "description": "Virtual key for AI-assisted field mapping",     "is_secret": False, "is_readonly": False, "display_order": 30},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_VK_PROFILING",    "setting_value": "vk-dataforge-profiling-001", "value_type": "string", "display_name": "VK: Profiling",       "description": "Virtual key for AI data profiling",             "is_secret": False, "is_readonly": False, "display_order": 31},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_VK_DEDUP",        "setting_value": "vk-dataforge-dedup-001",     "value_type": "string", "display_name": "VK: Deduplication",   "description": "Virtual key for AI deduplication",              "is_secret": False, "is_readonly": False, "display_order": 32},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_VK_QUALITY",      "setting_value": "vk-dataforge-quality-001",   "value_type": "string", "display_name": "VK: Quality",         "description": "Virtual key for AI quality scoring",            "is_secret": False, "is_readonly": False, "display_order": 33},
    {"category": "ai_gateway", "setting_key": "AI_GATEWAY_VK_EMBEDDINGS",   "setting_value": "vk-dataforge-embeddings-001","value_type": "string", "display_name": "VK: Embeddings",      "description": "Virtual key for AI embeddings generation",      "is_secret": False, "is_readonly": False, "display_order": 34},

    # ── Database ──────────────────────────────────────────
    {"category": "database", "setting_key": "PLATFORM_DATABASE_URL",      "setting_value": "postgresql://dataforge:***@postgres:5432/dataforge_platform",        "value_type": "password", "display_name": "Platform DB URL",       "description": "PostgreSQL connection string for platform metadata",  "is_secret": True,  "is_readonly": True,  "display_order": 1},
    {"category": "database", "setting_key": "CLIENT_DATA_DATABASE_URL",   "setting_value": "postgresql://dataforge_client:***@postgres-clientdata:5432/dataforge_clientdata", "value_type": "password", "display_name": "Client Data DB URL",  "description": "PostgreSQL connection string for client data tables", "is_secret": True,  "is_readonly": True,  "display_order": 2},
    {"category": "database", "setting_key": "POSTGRES_PORT",              "setting_value": "5432",    "value_type": "number",   "display_name": "Platform DB Port",      "description": "PostgreSQL port for platform database",              "is_secret": False, "is_readonly": True,  "display_order": 3},
    {"category": "database", "setting_key": "CLIENTDATA_POSTGRES_PORT",   "setting_value": "5433",    "value_type": "number",   "display_name": "Client Data DB Port",   "description": "PostgreSQL port for client data database",           "is_secret": False, "is_readonly": True,  "display_order": 4},

    # ── Object Storage (MinIO) ────────────────────────────
    {"category": "storage", "setting_key": "MINIO_ROOT_USER",           "setting_value": "minioadmin",        "value_type": "string",   "display_name": "MinIO Username",        "description": "MinIO root access key",                     "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "storage", "setting_key": "MINIO_ROOT_PASSWORD",       "setting_value": "",                  "value_type": "password", "display_name": "MinIO Password",        "description": "MinIO root secret key",                     "is_secret": True,  "is_readonly": False, "display_order": 2},
    {"category": "storage", "setting_key": "MINIO_API_PORT",            "setting_value": "9000",              "value_type": "number",   "display_name": "MinIO API Port",        "description": "MinIO S3-compatible API port",              "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "storage", "setting_key": "MINIO_CONSOLE_PORT",        "setting_value": "9001",              "value_type": "number",   "display_name": "MinIO Console Port",    "description": "MinIO web console port",                    "is_secret": False, "is_readonly": False, "display_order": 4},
    {"category": "storage", "setting_key": "MINIO_BUCKET",              "setting_value": "dataforge-files",   "value_type": "string",   "display_name": "Default Bucket",        "description": "Default S3 bucket for file uploads",        "is_secret": False, "is_readonly": False, "display_order": 5},
    {"category": "storage", "setting_key": "MINIO_REGION",              "setting_value": "us-east-1",         "value_type": "string",   "display_name": "Region",                "description": "S3 region identifier",                      "is_secret": False, "is_readonly": False, "display_order": 6},
    {"category": "storage", "setting_key": "MINIO_EXTERNAL_ENDPOINT",   "setting_value": "localhost:9000",    "value_type": "string",   "display_name": "External Endpoint",     "description": "Publicly accessible MinIO endpoint",        "is_secret": False, "is_readonly": False, "display_order": 7},

    # ── Redis ─────────────────────────────────────────────
    {"category": "redis", "setting_key": "REDIS_PORT",     "setting_value": "6379",  "value_type": "number",   "display_name": "Redis Port",     "description": "Redis server port",             "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "redis", "setting_key": "REDIS_PASSWORD", "setting_value": "",      "value_type": "password", "display_name": "Redis Password", "description": "Redis authentication password",  "is_secret": True,  "is_readonly": False, "display_order": 2},

    # ── Authentication ────────────────────────────────────
    {"category": "authentication", "setting_key": "SECRET_KEY",                    "setting_value": "",      "value_type": "password", "display_name": "JWT Secret Key",        "description": "Secret key for signing JWT tokens",         "is_secret": True,  "is_readonly": False, "display_order": 1},
    {"category": "authentication", "setting_key": "ALGORITHM",                     "setting_value": "HS256", "value_type": "select",   "display_name": "JWT Algorithm",         "description": "Algorithm for JWT token signing",           "is_secret": False, "is_readonly": False, "display_order": 2, "select_options": "HS256,HS384,HS512,RS256"},
    {"category": "authentication", "setting_key": "ACCESS_TOKEN_EXPIRE_MINUTES",   "setting_value": "3600",  "value_type": "number",   "display_name": "Token Expiry (min)",    "description": "Access token expiration in minutes",        "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "authentication", "setting_key": "AUTH0_DOMAIN",                  "setting_value": "",      "value_type": "string",   "display_name": "Auth0 Domain",          "description": "Auth0 tenant domain (e.g. your-tenant.auth0.com)", "is_secret": False, "is_readonly": False, "display_order": 10},
    {"category": "authentication", "setting_key": "AUTH0_API_IDENTIFIER",          "setting_value": "https://api.dataforge.ai", "value_type": "string", "display_name": "Auth0 API Identifier", "description": "Auth0 API audience identifier", "is_secret": False, "is_readonly": False, "display_order": 11},
    {"category": "authentication", "setting_key": "AUTH0_ALGORITHMS",              "setting_value": "RS256", "value_type": "string",   "display_name": "Auth0 Algorithm",       "description": "Auth0 token signing algorithm",             "is_secret": False, "is_readonly": False, "display_order": 12},
    {"category": "authentication", "setting_key": "AUTH0_ISSUER",                  "setting_value": "",      "value_type": "string",   "display_name": "Auth0 Issuer URL",      "description": "Auth0 issuer URL for token validation",     "is_secret": False, "is_readonly": False, "display_order": 13},
    {"category": "authentication", "setting_key": "AUTH0_CLIENT_ID",               "setting_value": "",       "value_type": "string",   "display_name": "Auth0 Client ID",       "description": "Auth0 SPA application client ID",                                          "is_secret": False, "is_readonly": False, "display_order": 14},
    {"category": "authentication", "setting_key": "AUTH0_ENABLED",                "setting_value": "false",  "value_type": "boolean",  "display_name": "Auth0 SSO Enabled",     "description": "Master toggle — enable Auth0 SSO login",                                   "is_secret": False, "is_readonly": False, "display_order": 15},
    {"category": "authentication", "setting_key": "SSO_JIT_PROVISIONING",         "setting_value": "false",  "value_type": "boolean",  "display_name": "SSO JIT Provisioning",  "description": "Auto-create user accounts on first SSO login",                             "is_secret": False, "is_readonly": False, "display_order": 16},
    {"category": "authentication", "setting_key": "SSO_DEFAULT_ROLE_CODE",        "setting_value": "TEAM_MEMBER", "value_type": "string", "display_name": "SSO Default Role",   "description": "Default role assigned to JIT-provisioned SSO users",                       "is_secret": False, "is_readonly": False, "display_order": 17},
    {"category": "authentication", "setting_key": "LOCAL_LOGIN_ENABLED",          "setting_value": "true",   "value_type": "boolean",  "display_name": "Local Login Enabled",   "description": "Show username/password login form (disable for SSO-only mode)",            "is_secret": False, "is_readonly": False, "display_order": 18},
    {"category": "authentication", "setting_key": "DATAFORGE_ENCRYPTION_PASSWORD", "setting_value": "",      "value_type": "password", "display_name": "Encryption Password",   "description": "Master password for encrypting sensitive data", "is_secret": True, "is_readonly": False, "display_order": 20},
    {"category": "authentication", "setting_key": "DATAFORGE_ENCRYPTION_SALT",     "setting_value": "",      "value_type": "password", "display_name": "Encryption Salt",       "description": "Salt value for encryption key derivation",  "is_secret": True,  "is_readonly": False, "display_order": 21},

    # ── Session Timeout ─────────────────────────────────
    {"category": "authentication", "setting_key": "SESSION_TOKEN_TTL_MINUTES",        "setting_value": "60", "value_type": "number", "display_name": "Access Token Lifetime (min)",      "description": "JWT access token validity period. Range: 5-1440.",                              "is_secret": False, "is_readonly": False, "display_order": 30},
    {"category": "authentication", "setting_key": "SESSION_IDLE_TIMEOUT_MINUTES",     "setting_value": "30", "value_type": "number", "display_name": "Idle Timeout (min)",                "description": "Auto-logout after inactivity. 0 = disabled (only token TTL applies). Range: 0-480.", "is_secret": False, "is_readonly": False, "display_order": 31},
    {"category": "authentication", "setting_key": "SESSION_WARNING_BUFFER_MINUTES",   "setting_value": "2",  "value_type": "number", "display_name": "Session Warning Lead Time (min)",   "description": "Show 'session expiring' dialog this many minutes before idle timeout.",         "is_secret": False, "is_readonly": False, "display_order": 32},

    # ── File Processing ───────────────────────────────────
    {"category": "file_processing", "setting_key": "MAX_FILE_SIZE_MB",      "setting_value": "50",    "value_type": "number",  "display_name": "Max File Size (MB)",   "description": "Maximum upload file size in megabytes",           "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "file_processing", "setting_key": "MAX_ROWS_PER_DATASET",  "setting_value": "10000", "value_type": "number",  "display_name": "Max Rows per Dataset", "description": "Maximum rows allowed per dataset upload",         "is_secret": False, "is_readonly": False, "display_order": 2},
    {"category": "file_processing", "setting_key": "CHUNK_SIZE",            "setting_value": "1000",  "value_type": "number",  "display_name": "Processing Chunk Size","description": "Number of rows to process per batch chunk",       "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "file_processing", "setting_key": "PROMOTION_THRESHOLD",  "setting_value": "60.0",  "value_type": "number",  "display_name": "Promotion Threshold (%)", "description": "Minimum readiness score for file promotion recommendation", "is_secret": False, "is_readonly": False, "display_order": 10},

    # ── Workers & Tasks ───────────────────────────────────
    {"category": "workers", "setting_key": "WORKER_CONCURRENCY",          "setting_value": "4",    "value_type": "number",   "display_name": "Worker Concurrency",     "description": "Number of concurrent Celery worker processes",   "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "workers", "setting_key": "CELERY_MAX_TASKS_PER_CHILD",  "setting_value": "100",  "value_type": "number",   "display_name": "Max Tasks per Worker",   "description": "Tasks before worker recycles (memory leak prevention)", "is_secret": False, "is_readonly": False, "display_order": 2},
    {"category": "workers", "setting_key": "CELERY_TASK_TIME_LIMIT",      "setting_value": "600",  "value_type": "number",   "display_name": "Hard Time Limit (s)",    "description": "Maximum seconds a task can run before being killed", "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "workers", "setting_key": "CELERY_TASK_SOFT_TIME_LIMIT", "setting_value": "540",  "value_type": "number",   "display_name": "Soft Time Limit (s)",    "description": "Seconds before SoftTimeLimitExceeded is raised",    "is_secret": False, "is_readonly": False, "display_order": 4},
    {"category": "workers", "setting_key": "MAX_CONCURRENT_RULE_EXECUTIONS", "setting_value": "2", "value_type": "number", "display_name": "Max Concurrent Rule Executions", "description": "Maximum rule execution tasks that can run in parallel. Additional tasks are queued and start when a slot opens.", "is_secret": False, "is_readonly": False, "display_order": 5},
    {"category": "workers", "setting_key": "FLOWER_PORT",                 "setting_value": "5555", "value_type": "number",   "display_name": "Flower Port",            "description": "Celery Flower monitoring dashboard port",           "is_secret": False, "is_readonly": False, "display_order": 10},
    {"category": "workers", "setting_key": "FLOWER_USER",                 "setting_value": "admin","value_type": "string",   "display_name": "Flower Username",        "description": "Flower dashboard login username",                   "is_secret": False, "is_readonly": False, "display_order": 11},
    {"category": "workers", "setting_key": "FLOWER_PASSWORD",             "setting_value": "",     "value_type": "password", "display_name": "Flower Password",        "description": "Flower dashboard login password",                   "is_secret": True,  "is_readonly": False, "display_order": 12},

    # ── Address Validation ────────────────────────────────
    {"category": "address_validation", "setting_key": "ENABLE_OSM_VALIDATION",  "setting_value": "false", "value_type": "boolean", "display_name": "Enable OSM Validation",  "description": "Use OpenStreetMap Nominatim for address validation", "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "address_validation", "setting_key": "USE_OSM_FALLBACK",       "setting_value": "false", "value_type": "boolean", "display_name": "Use OSM Fallback",       "description": "Fall back to OSM when primary validation fails",    "is_secret": False, "is_readonly": False, "display_order": 2},
    {"category": "address_validation", "setting_key": "OSM_VALIDATION_TIMEOUT", "setting_value": "5",     "value_type": "number",  "display_name": "Validation Timeout (s)", "description": "Timeout for OSM API requests in seconds",           "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "address_validation", "setting_key": "SKIP_ADDRESS_VALIDATION","setting_value": "true",  "value_type": "boolean", "display_name": "Skip Validation",        "description": "Completely skip address validation on upload",      "is_secret": False, "is_readonly": False, "display_order": 4},

    # ── Notifications ─────────────────────────────────────
    {"category": "notifications", "setting_key": "SLACK_WEBHOOK_URL", "setting_value": "",                    "value_type": "password", "display_name": "Slack Webhook URL", "description": "Slack incoming webhook URL for alerts",   "is_secret": True,  "is_readonly": False, "display_order": 1},
    {"category": "notifications", "setting_key": "SLACK_CHANNEL",     "setting_value": "#dataforge-alerts",   "value_type": "string",   "display_name": "Slack Channel",     "description": "Slack channel for alert messages",       "is_secret": False, "is_readonly": False, "display_order": 2},
    {"category": "notifications", "setting_key": "SLACK_USERNAME",    "setting_value": "DataForge-DASM",      "value_type": "string",   "display_name": "Bot Username",      "description": "Display name for Slack bot messages",    "is_secret": False, "is_readonly": False, "display_order": 3},

    # ── SMTP Email ───────────────────────────────────────
    {"category": "notifications", "setting_key": "SMTP_ENABLED",             "setting_value": "false",                         "value_type": "boolean",  "display_name": "Email Notifications",       "description": "Enable SMTP email delivery for notifications",                    "is_secret": False, "is_readonly": False, "display_order": 10},
    {"category": "notifications", "setting_key": "SMTP_HOST",                "setting_value": "smtp.office365.com",            "value_type": "string",   "display_name": "SMTP Host",                 "description": "SMTP server hostname",                                            "is_secret": False, "is_readonly": False, "display_order": 11},
    {"category": "notifications", "setting_key": "SMTP_PORT",                "setting_value": "587",                           "value_type": "number",   "display_name": "SMTP Port",                 "description": "SMTP server port (587 for STARTTLS, 465 for SSL)",                "is_secret": False, "is_readonly": False, "display_order": 12},
    {"category": "notifications", "setting_key": "SMTP_USE_TLS",             "setting_value": "true",                          "value_type": "boolean",  "display_name": "Use STARTTLS",              "description": "Enable STARTTLS encryption for SMTP connection",                  "is_secret": False, "is_readonly": False, "display_order": 13},
    {"category": "notifications", "setting_key": "SMTP_AUTH_METHOD",          "setting_value": "oauth2",                        "value_type": "select",   "display_name": "Authentication Method",     "description": "SMTP authentication method",                                      "is_secret": False, "is_readonly": False, "display_order": 14, "select_options": "basic,oauth2"},
    {"category": "notifications", "setting_key": "SMTP_USERNAME",             "setting_value": "DataForgeAI@ethxsoftcon.com",   "value_type": "string",   "display_name": "SMTP Username",             "description": "SMTP login username (usually the sender email address)",           "is_secret": False, "is_readonly": False, "display_order": 15},
    {"category": "notifications", "setting_key": "SMTP_PASSWORD",             "setting_value": "",                              "value_type": "password", "display_name": "SMTP Password / App Password", "description": "SMTP password or App Password (for basic auth method)",        "is_secret": True,  "is_readonly": False, "display_order": 16},
    {"category": "notifications", "setting_key": "SMTP_OAUTH2_TENANT_ID",    "setting_value": "",                              "value_type": "string",   "display_name": "OAuth2 Tenant ID",          "description": "Azure AD tenant ID for OAuth2 SMTP auth (reuse Teams tenant)",    "is_secret": False, "is_readonly": False, "display_order": 17},
    {"category": "notifications", "setting_key": "SMTP_OAUTH2_CLIENT_ID",    "setting_value": "",                              "value_type": "string",   "display_name": "OAuth2 Client ID",          "description": "Azure AD app registration client ID for SMTP OAuth2",             "is_secret": False, "is_readonly": False, "display_order": 18},
    {"category": "notifications", "setting_key": "SMTP_OAUTH2_CLIENT_SECRET","setting_value": "",                              "value_type": "password", "display_name": "OAuth2 Client Secret",      "description": "Azure AD app registration client secret for SMTP OAuth2",         "is_secret": True,  "is_readonly": False, "display_order": 19},
    {"category": "notifications", "setting_key": "SMTP_FROM_EMAIL",           "setting_value": "DataForgeAI@ethxsoftcon.com",   "value_type": "string",   "display_name": "From Email",                "description": "Sender email address for outgoing notifications",                 "is_secret": False, "is_readonly": False, "display_order": 20},
    {"category": "notifications", "setting_key": "SMTP_FROM_NAME",            "setting_value": "DataForge AI",                  "value_type": "string",   "display_name": "From Name",                 "description": "Display name for the sender in email clients",                    "is_secret": False, "is_readonly": False, "display_order": 21},

    # ── Monitoring ────────────────────────────────────────
    {"category": "monitoring", "setting_key": "ENABLE_METRICS",         "setting_value": "true",  "value_type": "boolean",  "display_name": "Enable Metrics",        "description": "Enable Prometheus metrics collection",        "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "monitoring", "setting_key": "PROMETHEUS_PORT",        "setting_value": "9091",  "value_type": "number",   "display_name": "Prometheus Port",       "description": "Prometheus metrics scrape port",              "is_secret": False, "is_readonly": False, "display_order": 2},
    {"category": "monitoring", "setting_key": "GRAFANA_PORT",           "setting_value": "3000",  "value_type": "number",   "display_name": "Grafana Port",          "description": "Grafana dashboard port",                      "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "monitoring", "setting_key": "GRAFANA_ADMIN_USER",     "setting_value": "admin", "value_type": "string",   "display_name": "Grafana Admin User",    "description": "Grafana administrator username",              "is_secret": False, "is_readonly": False, "display_order": 4},
    {"category": "monitoring", "setting_key": "GRAFANA_ADMIN_PASSWORD", "setting_value": "",      "value_type": "password", "display_name": "Grafana Admin Password","description": "Grafana administrator password",              "is_secret": True,  "is_readonly": False, "display_order": 5},
    {"category": "monitoring", "setting_key": "GRAFANA_ROOT_URL",       "setting_value": "http://localhost:3000", "value_type": "string", "display_name": "Grafana Root URL", "description": "Public URL for Grafana dashboards",      "is_secret": False, "is_readonly": False, "display_order": 6},
    {"category": "monitoring", "setting_key": "ELASTICSEARCH_PORT",     "setting_value": "9200",  "value_type": "number",   "display_name": "Elasticsearch Port",    "description": "Elasticsearch HTTP API port",                 "is_secret": False, "is_readonly": False, "display_order": 10},
    {"category": "monitoring", "setting_key": "LOGSTASH_PORT",          "setting_value": "5000",  "value_type": "number",   "display_name": "Logstash Port",         "description": "Logstash input port for structured logs",     "is_secret": False, "is_readonly": False, "display_order": 11},
    {"category": "monitoring", "setting_key": "KIBANA_PORT",            "setting_value": "5601",  "value_type": "number",   "display_name": "Kibana Port",           "description": "Kibana dashboard port",                       "is_secret": False, "is_readonly": False, "display_order": 12},

    # ── Network & CORS ────────────────────────────────────
    {"category": "network", "setting_key": "API_HOST",         "setting_value": "0.0.0.0",                                           "value_type": "string", "display_name": "API Host",          "description": "Bind address for the API server",         "is_secret": False, "is_readonly": True,  "display_order": 1},
    {"category": "network", "setting_key": "API_PORT",         "setting_value": "8000",                                              "value_type": "number", "display_name": "API Port",          "description": "FastAPI server port",                     "is_secret": False, "is_readonly": False, "display_order": 2},
    {"category": "network", "setting_key": "METRICS_PORT",     "setting_value": "9090",                                              "value_type": "number", "display_name": "Metrics Port",      "description": "Prometheus metrics endpoint port",        "is_secret": False, "is_readonly": False, "display_order": 3},
    {"category": "network", "setting_key": "NGINX_HTTP_PORT",  "setting_value": "80",                                                "value_type": "number", "display_name": "Nginx HTTP Port",   "description": "Nginx reverse proxy HTTP port",           "is_secret": False, "is_readonly": False, "display_order": 4},
    {"category": "network", "setting_key": "NGINX_HTTPS_PORT", "setting_value": "443",                                               "value_type": "number", "display_name": "Nginx HTTPS Port",  "description": "Nginx reverse proxy HTTPS port",          "is_secret": False, "is_readonly": False, "display_order": 5},
    {"category": "network", "setting_key": "CORS_ORIGINS",     "setting_value": "http://localhost:3000,http://localhost:8000,http://localhost:80", "value_type": "string", "display_name": "CORS Origins", "description": "Comma-separated list of allowed CORS origins", "is_secret": False, "is_readonly": False, "display_order": 6},

    # ── Oracle Discovery ─────────────────────────────────
    {"category": "oracle_discovery", "setting_key": "DEFAULT_REST_API_VERSION", "setting_value": "11.13.18.05", "value_type": "string", "display_name": "Default REST API Version", "description": "Default Oracle Fusion REST API version for endpoint discovery",                          "is_secret": False, "is_readonly": False, "display_order": 1},
    {"category": "oracle_discovery", "setting_key": "DEFAULT_API_FAMILIES",     "setting_value": "fscmRestApi,hcmRestApi,crmRestApi", "value_type": "string", "display_name": "API Families to Discover", "description": "Comma-separated Oracle REST API families (fscmRestApi, hcmRestApi, crmRestApi)", "is_secret": False, "is_readonly": False, "display_order": 2},
    {"category": "oracle_discovery", "setting_key": "DEFAULT_DISCOVERY_TYPE",   "setting_value": "rest",        "value_type": "select", "display_name": "Default Discovery Type",   "description": "Default protocol for endpoint discovery", "select_options": "rest,soap,both",              "is_secret": False, "is_readonly": False, "display_order": 3},
]


# ═══════════════════════════════════════════════════════════
# Service Functions
# ═══════════════════════════════════════════════════════════

def get_setting_value(db: Session, category: str, setting_key: str, default: str = "") -> str:
    """Read a single setting value. Returns default if not found."""
    setting = (
        db.query(SystemSetting)
        .filter(SystemSetting.category == category, SystemSetting.setting_key == setting_key)
        .first()
    )
    return setting.setting_value if setting else default


def ensure_worker_concurrency_settings(db: Session) -> int:
    """Upsert worker concurrency settings for existing installs."""
    new_keys = [s for s in SEED_SETTINGS
                if s["category"] == "workers" and s["setting_key"] == "MAX_CONCURRENT_RULE_EXECUTIONS"]
    inserted = 0
    for s in new_keys:
        exists = db.query(SystemSetting).filter(
            SystemSetting.category == s["category"],
            SystemSetting.setting_key == s["setting_key"],
        ).first()
        if not exists:
            db.add(SystemSetting(
                category=s["category"],
                setting_key=s["setting_key"],
                setting_value=s.get("setting_value", ""),
                value_type=s.get("value_type", "string"),
                display_name=s.get("display_name"),
                description=s.get("description"),
                is_secret=s.get("is_secret", False),
                is_readonly=s.get("is_readonly", False),
                select_options=s.get("select_options"),
                display_order=s.get("display_order", 0),
            ))
            inserted += 1
    if inserted:
        db.commit()
        logger.info(f"Upserted {inserted} worker concurrency settings.")
    return inserted


def ensure_oracle_discovery_settings(db: Session) -> int:
    """Upsert oracle_discovery settings for existing installs where table is already seeded."""
    oracle_seeds = [s for s in SEED_SETTINGS if s["category"] == "oracle_discovery"]
    inserted = 0
    for s in oracle_seeds:
        exists = db.query(SystemSetting).filter(
            SystemSetting.category == s["category"],
            SystemSetting.setting_key == s["setting_key"],
        ).first()
        if not exists:
            db.add(SystemSetting(
                category=s["category"],
                setting_key=s["setting_key"],
                setting_value=s.get("setting_value", ""),
                value_type=s.get("value_type", "string"),
                display_name=s.get("display_name"),
                description=s.get("description"),
                is_secret=s.get("is_secret", False),
                is_readonly=s.get("is_readonly", False),
                select_options=s.get("select_options"),
                display_order=s.get("display_order", 0),
            ))
            inserted += 1
    if inserted:
        db.commit()
        logger.info(f"Upserted {inserted} oracle_discovery settings.")
    return inserted


def ensure_smtp_settings(db: Session) -> int:
    """Upsert SMTP email notification settings for existing installs."""
    smtp_seeds = [s for s in SEED_SETTINGS
                  if s["category"] == "notifications" and s["setting_key"].startswith("SMTP_")]
    inserted = 0
    for s in smtp_seeds:
        exists = db.query(SystemSetting).filter(
            SystemSetting.category == s["category"],
            SystemSetting.setting_key == s["setting_key"],
        ).first()
        if not exists:
            db.add(SystemSetting(
                category=s["category"],
                setting_key=s["setting_key"],
                setting_value=s.get("setting_value", ""),
                value_type=s.get("value_type", "string"),
                display_name=s.get("display_name"),
                description=s.get("description"),
                is_secret=s.get("is_secret", False),
                is_readonly=s.get("is_readonly", False),
                select_options=s.get("select_options"),
                display_order=s.get("display_order", 0),
            ))
            inserted += 1
    if inserted:
        db.commit()
        logger.info(f"Upserted {inserted} SMTP notification settings.")
    return inserted


def ensure_auth0_settings(db: Session) -> int:
    """Upsert Auth0 SSO settings for existing installs."""
    auth0_keys = {"AUTH0_CLIENT_ID", "AUTH0_ENABLED", "SSO_JIT_PROVISIONING",
                  "SSO_DEFAULT_ROLE_CODE", "LOCAL_LOGIN_ENABLED"}
    auth0_seeds = [s for s in SEED_SETTINGS
                   if s["category"] == "authentication" and s["setting_key"] in auth0_keys]
    inserted = 0
    for s in auth0_seeds:
        exists = db.query(SystemSetting).filter(
            SystemSetting.category == s["category"],
            SystemSetting.setting_key == s["setting_key"],
        ).first()
        if not exists:
            db.add(SystemSetting(
                category=s["category"],
                setting_key=s["setting_key"],
                setting_value=s.get("setting_value", ""),
                value_type=s.get("value_type", "string"),
                display_name=s.get("display_name"),
                description=s.get("description"),
                is_secret=s.get("is_secret", False),
                is_readonly=s.get("is_readonly", False),
                select_options=s.get("select_options"),
                display_order=s.get("display_order", 0),
            ))
            inserted += 1
    if inserted:
        db.commit()
        logger.info(f"Upserted {inserted} Auth0 SSO settings.")
    return inserted


def ensure_session_timeout_settings(db: Session) -> int:
    """Upsert session timeout settings for existing installs."""
    session_keys = {"SESSION_TOKEN_TTL_MINUTES", "SESSION_IDLE_TIMEOUT_MINUTES",
                    "SESSION_WARNING_BUFFER_MINUTES"}
    session_seeds = [s for s in SEED_SETTINGS
                     if s["category"] == "authentication" and s["setting_key"] in session_keys]
    inserted = 0
    for s in session_seeds:
        exists = db.query(SystemSetting).filter(
            SystemSetting.category == s["category"],
            SystemSetting.setting_key == s["setting_key"],
        ).first()
        if not exists:
            db.add(SystemSetting(
                category=s["category"],
                setting_key=s["setting_key"],
                setting_value=s.get("setting_value", ""),
                value_type=s.get("value_type", "string"),
                display_name=s.get("display_name"),
                description=s.get("description"),
                is_secret=s.get("is_secret", False),
                is_readonly=s.get("is_readonly", False),
                select_options=s.get("select_options"),
                display_order=s.get("display_order", 0),
            ))
            inserted += 1
    if inserted:
        db.commit()
        logger.info(f"Upserted {inserted} session timeout settings.")
    return inserted


def seed_settings(db: Session) -> int:
    """Seed default settings if table is empty. Returns count of inserted rows."""
    # Always ensure new settings exist (for existing installs)
    ensure_oracle_discovery_settings(db)
    ensure_worker_concurrency_settings(db)
    ensure_smtp_settings(db)

    ensure_auth0_settings(db)
    ensure_session_timeout_settings(db)

    existing = db.query(SystemSetting).count()
    if existing > 0:
        logger.info(f"System settings already seeded ({existing} rows). Skipping.")
        return 0

    count = 0
    for s in SEED_SETTINGS:
        setting = SystemSetting(
            category=s["category"],
            setting_key=s["setting_key"],
            setting_value=s.get("setting_value", ""),
            value_type=s.get("value_type", "string"),
            display_name=s.get("display_name"),
            description=s.get("description"),
            is_secret=s.get("is_secret", False),
            is_readonly=s.get("is_readonly", False),
            select_options=s.get("select_options"),
            display_order=s.get("display_order", 0),
        )
        db.add(setting)
        count += 1

    db.commit()
    logger.info(f"Seeded {count} system settings.")
    return count


def get_categories(db: Session) -> list:
    """Return list of categories with counts."""
    rows = db.execute(
        text("SELECT category, COUNT(*) as cnt FROM system_settings GROUP BY category ORDER BY category")
    ).fetchall()

    result = []
    for row in rows:
        cat = row[0]
        meta = CATEGORY_META.get(cat, {"display_name": cat.replace("_", " ").title(), "icon": "Settings", "description": ""})
        result.append({
            "category": cat,
            "display_name": meta["display_name"],
            "icon": meta["icon"],
            "setting_count": row[1],
        })
    return result


def get_settings_by_category(db: Session, category: str, mask_secrets: bool = True) -> Optional[dict]:
    """Return all settings for a given category."""
    meta = CATEGORY_META.get(category)
    if not meta:
        return None

    settings = (
        db.query(SystemSetting)
        .filter(SystemSetting.category == category)
        .order_by(SystemSetting.display_order, SystemSetting.setting_key)
        .all()
    )

    items = []
    for s in settings:
        val = s.setting_value
        if mask_secrets and s.is_secret and val:
            # Show last 4 chars for non-empty secrets
            if len(val) > 8:
                val = "•" * 12 + val[-4:]
            else:
                val = "•" * 8
        items.append({
            "id": str(s.id),
            "category": s.category,
            "setting_key": s.setting_key,
            "setting_value": val,
            "value_type": s.value_type,
            "display_name": s.display_name,
            "description": s.description,
            "is_secret": s.is_secret,
            "is_readonly": s.is_readonly,
            "select_options": s.select_options,
            "display_order": s.display_order,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            "updated_by": s.updated_by,
        })

    return {
        "category": category,
        "display_name": meta["display_name"],
        "icon": meta["icon"],
        "description": meta["description"],
        "settings": items,
    }


def get_all_settings(db: Session, mask_secrets: bool = True) -> List[dict]:
    """Return all settings grouped by category."""
    results = []
    for cat_key in CATEGORY_META:
        cat_data = get_settings_by_category(db, cat_key, mask_secrets=mask_secrets)
        if cat_data and cat_data["settings"]:
            results.append(cat_data)
    return results


def update_setting(db: Session, setting_id: str, new_value: str, updated_by: str = None) -> Optional[SystemSetting]:
    """Update a single setting by ID."""
    setting = db.query(SystemSetting).filter(SystemSetting.id == setting_id).first()
    if not setting:
        return None
    if setting.is_readonly:
        raise ValueError(f"Setting '{setting.setting_key}' is read-only and cannot be modified.")

    setting.setting_value = new_value
    setting.updated_at = datetime.now(timezone.utc)
    setting.updated_by = updated_by
    db.commit()
    db.refresh(setting)
    return setting


def bulk_update_category(db: Session, category: str, updates: dict, updated_by: str = None) -> List[SystemSetting]:
    """Bulk update settings for a category. updates = { "KEY": "value", ... }"""
    settings = (
        db.query(SystemSetting)
        .filter(SystemSetting.category == category)
        .all()
    )

    key_map = {s.setting_key: s for s in settings}
    updated = []

    for key, value in updates.items():
        setting = key_map.get(key)
        if not setting:
            logger.warning(f"Unknown setting key: {category}.{key}")
            continue
        if setting.is_readonly:
            logger.warning(f"Skipping read-only setting: {category}.{key}")
            continue
        # Don't overwrite secrets with masked values
        if setting.is_secret and value and "•" in value:
            continue

        setting.setting_value = value
        setting.updated_at = datetime.now(timezone.utc)
        setting.updated_by = updated_by
        updated.append(setting)

    if updated:
        db.commit()
        for s in updated:
            db.refresh(s)

    logger.info(f"Bulk updated {len(updated)} settings in category '{category}'")
    return updated
