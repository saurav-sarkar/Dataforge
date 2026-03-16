"""
DataForge AI - Structured Logging Configuration
Integrates with ELK Stack (Elasticsearch, Logstash, Kibana)

This module provides structured logging with:
- JSON formatted logs for Logstash
- Contextual information (user, request_id, etc.)
- Multiple handlers (console, file, logstash)
- Performance tracking
"""
import logging
import logging.handlers
import os
import sys
import json
import traceback
from datetime import datetime
from typing import Any, Dict, Optional
from contextvars import ContextVar
from functools import wraps
import time

# Context variables for request tracking
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
user_id_var: ContextVar[Optional[str]] = ContextVar('user_id', default=None)


class StructuredFormatter(logging.Formatter):
    """
    JSON formatter for structured logging.
    Outputs logs in JSON format for easy parsing by Logstash.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "process_id": record.process,
            "thread_id": record.thread,
            "thread_name": record.threadName,
        }
        
        # Add context variables if available
        request_id = request_id_var.get()
        if request_id:
            log_data["request_id"] = request_id
        
        user_id = user_id_var.get()
        if user_id:
            log_data["user_id"] = user_id
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info)
            }
        
        # Add extra fields passed to logger
        if hasattr(record, 'extra_fields'):
            log_data.update(record.extra_fields)
        
        # Add any custom attributes
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'created', 'filename', 'funcName',
                          'levelname', 'lineno', 'module', 'msecs', 'message', 
                          'pathname', 'process', 'processName', 'relativeCreated',
                          'thread', 'threadName', 'exc_info', 'exc_text', 'stack_info',
                          'extra_fields']:
                if not key.startswith('_'):
                    try:
                        json.dumps(value)  # Test if serializable
                        log_data[key] = value
                    except (TypeError, ValueError):
                        log_data[key] = str(value)
        
        return json.dumps(log_data)


class ConsoleFormatter(logging.Formatter):
    """
    Colored console formatter for development.
    Provides readable output with colors.
    """
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record: logging.LogRecord) -> str:
        """Format with colors for console"""
        color = self.COLORS.get(record.levelname, self.RESET)
        
        # Format: [TIMESTAMP] LEVEL - logger - message
        log_message = (
            f"{color}[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] "
            f"{record.levelname:<8}{self.RESET} - "
            f"{record.name} - {record.getMessage()}"
        )
        
        # Add request_id if available
        request_id = request_id_var.get()
        if request_id:
            log_message += f" [req_id: {request_id}]"
        
        # Add exception if present
        if record.exc_info:
            log_message += f"\n{self.formatException(record.exc_info)}"
        
        return log_message


def get_logger(name: str) -> logging.Logger:
    """
    Get a configured logger instance.
    
    Args:
        name: Logger name (usually __name__)
    
    Returns:
        Configured logger instance
    
    Example:
        logger = get_logger(__name__)
        logger.info("File uploaded", extra_fields={"file_id": str(file_id), "size": file_size})
    """
    logger = logging.getLogger(name)
    
    # Don't configure if already configured
    if logger.handlers:
        return logger
    
    # Get configuration from environment
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    log_format = os.getenv("LOG_FORMAT", "json").lower()
    app_env = os.getenv("APP_ENV", "development")
    
    logger.setLevel(getattr(logging, log_level, logging.INFO))
    logger.propagate = False
    
    # Console handler - always added for development visibility
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG if app_env == "development" else logging.INFO)
    
    if log_format == "json" or app_env == "production":
        # JSON format for production and Logstash parsing
        console_handler.setFormatter(StructuredFormatter())
    else:
        # Colored format for development
        console_handler.setFormatter(ConsoleFormatter())
    
    logger.addHandler(console_handler)
    
    # Logstash handler (for production/staging)
    if app_env in ["production", "staging"]:
        try:
            logstash_host = os.getenv("LOGSTASH_HOST", "logstash")
            logstash_port = int(os.getenv("LOGSTASH_PORT", "5000"))
            
            # TCP handler for Logstash
            logstash_handler = logging.handlers.SocketHandler(
                logstash_host, 
                logstash_port
            )
            logstash_handler.setLevel(logging.INFO)
            logstash_handler.setFormatter(StructuredFormatter())
            logger.addHandler(logstash_handler)
        except Exception as e:
            # Don't fail if Logstash is unavailable
            logger.warning(f"Could not connect to Logstash: {e}")
    
    # File handler (optional - for local debugging)
    if os.getenv("ENABLE_FILE_LOGGING", "false").lower() == "true":
        log_dir = os.getenv("LOG_DIR", "/tmp/logs")
        os.makedirs(log_dir, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            filename=f"{log_dir}/dataforge-{name.replace('.', '-')}.log",
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(StructuredFormatter())
        logger.addHandler(file_handler)
    
    return logger


def set_request_context(request_id: str, user_id: Optional[str] = None):
    """
    Set request context for logging.
    
    Args:
        request_id: Unique request identifier
        user_id: Optional user identifier
    
    Example:
        set_request_context(str(uuid.uuid4()), str(current_user.id))
    """
    request_id_var.set(request_id)
    if user_id:
        user_id_var.set(user_id)


def clear_request_context():
    """Clear request context after request completion."""
    request_id_var.set(None)
    user_id_var.set(None)


def log_with_context(**context_fields):
    """
    Decorator to add context fields to all log messages in a function.
    
    Args:
        **context_fields: Key-value pairs to add to log context
    
    Example:
        @log_with_context(operation="file_upload", module="file_service")
        async def upload_file(self, file: UploadFile):
            logger.info("Starting upload")  # Will include operation and module
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            logger.info(
                f"Starting {func.__name__}",
                extra={'extra_fields': context_fields}
            )
            
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                logger.info(
                    f"Completed {func.__name__}",
                    extra={'extra_fields': {**context_fields, 'duration_ms': duration * 1000}}
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"Failed {func.__name__}: {str(e)}",
                    exc_info=True,
                    extra={'extra_fields': {**context_fields, 'duration_ms': duration * 1000}}
                )
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            logger.info(
                f"Starting {func.__name__}",
                extra={'extra_fields': context_fields}
            )
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.info(
                    f"Completed {func.__name__}",
                    extra={'extra_fields': {**context_fields, 'duration_ms': duration * 1000}}
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"Failed {func.__name__}: {str(e)}",
                    exc_info=True,
                    extra={'extra_fields': {**context_fields, 'duration_ms': duration * 1000}}
                )
                raise
        
        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# Pre-configured logger for quick imports
logger = get_logger("dataforge")


# Example usage
if __name__ == "__main__":
    # Test logging
    logger = get_logger(__name__)
    
    # Set request context
    set_request_context("req-123", "user-456")
    
    # Various log levels
    logger.debug("Debug message")
    logger.info("Info message", extra={'extra_fields': {'key': 'value'}})
    logger.warning("Warning message")
    logger.error("Error message")
    
    # With exception
    try:
        raise ValueError("Test exception")
    except Exception:
        logger.exception("Exception occurred")
    
    # Clear context
    clear_request_context()
    
    logger.info("Message without context")
