"""
DFMiner -- Adapter Registry
Maintains a mapping of connector_type -> adapter class.
Adapters self-register when their modules are imported.
"""
from __future__ import annotations

import logging
from typing import Any

from src.adapters.base_adapter import AdapterConnectionParams, BaseSourceAdapter

logger = logging.getLogger(__name__)

_ADAPTER_REGISTRY: dict[str, type[BaseSourceAdapter]] = {}


def register_adapter(
    connector_type: str,
    adapter_class: type[BaseSourceAdapter],
) -> None:
    """Register an adapter class for a connector type (case-insensitive key)."""
    key = connector_type.upper()
    _ADAPTER_REGISTRY[key] = adapter_class
    logger.debug("Registered adapter %s -> %s", key, adapter_class.__name__)


def get_adapter(
    connector_type: str,
    params: AdapterConnectionParams,
) -> BaseSourceAdapter:
    """
    Instantiate and return the adapter for the given connector type.

    Raises KeyError if no adapter is registered.
    """
    key = connector_type.upper()
    cls = _ADAPTER_REGISTRY.get(key)
    if cls is None:
        available = ", ".join(sorted(_ADAPTER_REGISTRY.keys()))
        raise KeyError(
            f"No adapter registered for connector type '{key}'. "
            f"Available: [{available}]"
        )
    return cls(params)


def list_adapters() -> list[dict[str, Any]]:
    """Return metadata about all registered adapters."""
    result = []
    for key, cls in sorted(_ADAPTER_REGISTRY.items()):
        result.append({
            "connector_type": key,
            "adapter_type": cls.ADAPTER_TYPE,
            "adapter_class": cls.__name__,
            "connector_types": cls.CONNECTOR_TYPES,
        })
    return result
