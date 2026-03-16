"""
Oracle SOAP Discovery Service

Discovers Oracle Fusion SOAP services via the ServiceCatalogService WSDL.
Uses httpx for HTTP and lxml for XML/WSDL parsing.
"""

import asyncio
import logging
import re
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)

# Try to import lxml; fall back gracefully
try:
    from lxml import etree
    HAS_LXML = True
except ImportError:
    HAS_LXML = False
    logger.warning("lxml not installed — SOAP discovery will use regex fallback")


@dataclass
class DiscoveredSOAPService:
    """A discovered SOAP service from Oracle Fusion."""
    service_name: str
    wsdl_url: str
    namespace: Optional[str] = None
    operations: List[str] = field(default_factory=list)
    port_type: Optional[str] = None
    error: Optional[str] = None


class OracleSOAPDiscoverer:
    """
    Discovers Oracle Fusion SOAP services by:
    1. Fetching the ServiceCatalogService WSDL
    2. Parsing service list from the catalog
    3. Optionally fetching individual service WSDLs for operations

    The ServiceCatalogService endpoint is typically at:
      {pod_base_url}/fscmService/ServiceCatalogService?WSDL
    """

    CATALOG_WSDL_PATH = "/fscmService/ServiceCatalogService?WSDL"

    def __init__(
        self,
        pod_base_url: str,
        auth_type: str = "BASIC",
        username: Optional[str] = None,
        password: Optional[str] = None,
        token: Optional[str] = None,
        max_concurrent: int = 3,
        timeout: int = 120,
    ):
        self.pod_base_url = pod_base_url.rstrip("/")
        self.auth_type = auth_type.upper()
        self.username = username
        self.password = password
        self.token = token
        self.timeout = timeout
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def discover_all(
        self,
        fetch_operations: bool = False,
        progress_callback=None,
    ) -> List[DiscoveredSOAPService]:
        """
        Discover all SOAP services from the Oracle pod.

        Args:
            fetch_operations: If True, fetch each service WSDL to get operations
            progress_callback: async callable(pct: int, message: str)

        Returns:
            List of DiscoveredSOAPService
        """
        services: List[DiscoveredSOAPService] = []

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            verify=True,
            follow_redirects=True,
        ) as client:
            # Step 1: Fetch the service catalog
            if progress_callback:
                await progress_callback(5, "Fetching SOAP service catalog...")

            catalog_url = f"{self.pod_base_url}{self.CATALOG_WSDL_PATH}"
            try:
                resp = await self._authenticated_get(client, catalog_url)
                if resp.status_code != 200:
                    logger.error(f"ServiceCatalog returned HTTP {resp.status_code}")
                    return services

                services = self._parse_catalog_wsdl(resp.text)
                logger.info(f"Discovered {len(services)} SOAP services from catalog")
            except Exception as e:
                logger.error(f"Failed to fetch service catalog: {e}")
                return services

            if progress_callback:
                await progress_callback(40, f"Found {len(services)} SOAP services")

            # Step 2: Optionally fetch each service WSDL for operations
            if fetch_operations and services:
                total = len(services)
                tasks = []
                for i, svc in enumerate(services):
                    tasks.append(self._fetch_service_wsdl(client, svc, i, total, progress_callback))

                await asyncio.gather(*tasks, return_exceptions=True)

            if progress_callback:
                await progress_callback(95, f"SOAP discovery complete: {len(services)} services")

        return services

    # ──────────────────────────────────────────────────────────
    # WSDL parsing
    # ──────────────────────────────────────────────────────────

    def _parse_catalog_wsdl(self, wsdl_xml: str) -> List[DiscoveredSOAPService]:
        """Parse the ServiceCatalogService WSDL to extract service list."""
        if HAS_LXML:
            return self._parse_with_lxml(wsdl_xml)
        return self._parse_with_regex(wsdl_xml)

    @staticmethod
    def _parse_with_lxml(wsdl_xml: str) -> List[DiscoveredSOAPService]:
        """Parse WSDL using lxml for reliable XML handling."""
        services = []
        try:
            root = etree.fromstring(wsdl_xml.encode("utf-8"))

            # WSDL namespaces
            ns = {
                "wsdl": "http://schemas.xmlsoap.org/wsdl/",
                "soap": "http://schemas.xmlsoap.org/wsdl/soap/",
            }

            # Extract services
            for svc_elem in root.findall(".//wsdl:service", ns):
                svc_name = svc_elem.get("name", "")
                # Find SOAP address
                wsdl_url = ""
                for port in svc_elem.findall("wsdl:port", ns):
                    addr = port.find("soap:address", ns)
                    if addr is not None:
                        wsdl_url = addr.get("location", "")
                        break

                # Find operations from portType
                operations = []
                for port_type in root.findall(".//wsdl:portType", ns):
                    for op in port_type.findall("wsdl:operation", ns):
                        operations.append(op.get("name", ""))

                services.append(DiscoveredSOAPService(
                    service_name=svc_name,
                    wsdl_url=wsdl_url,
                    namespace=root.get("targetNamespace", ""),
                    operations=operations,
                ))
        except Exception as e:
            logger.error(f"lxml WSDL parse error: {e}")

        return services

    @staticmethod
    def _parse_with_regex(wsdl_xml: str) -> List[DiscoveredSOAPService]:
        """Fallback regex parser for WSDL when lxml is not available."""
        services = []

        # Find <wsdl:service name="...">
        svc_pattern = re.compile(
            r'<\w*:?service\s+name=["\']([^"\']+)["\']', re.IGNORECASE
        )
        addr_pattern = re.compile(
            r'<\w*:?address\s+location=["\']([^"\']+)["\']', re.IGNORECASE
        )
        op_pattern = re.compile(
            r'<\w*:?operation\s+name=["\']([^"\']+)["\']', re.IGNORECASE
        )

        service_names = svc_pattern.findall(wsdl_xml)
        addresses = addr_pattern.findall(wsdl_xml)
        operations = op_pattern.findall(wsdl_xml)

        for i, name in enumerate(service_names):
            url = addresses[i] if i < len(addresses) else ""
            services.append(DiscoveredSOAPService(
                service_name=name,
                wsdl_url=url,
                operations=operations,  # shared across services in fallback
            ))

        return services

    # ──────────────────────────────────────────────────────────
    # Individual service WSDL
    # ──────────────────────────────────────────────────────────

    async def _fetch_service_wsdl(
        self,
        client: httpx.AsyncClient,
        service: DiscoveredSOAPService,
        index: int,
        total: int,
        progress_callback=None,
    ):
        """Fetch individual service WSDL to extract operations."""
        if not service.wsdl_url:
            return

        wsdl_url = service.wsdl_url
        if not wsdl_url.endswith("?WSDL"):
            wsdl_url += "?WSDL"

        try:
            async with self._semaphore:
                resp = await self._authenticated_get(client, wsdl_url)
                if resp.status_code == 200:
                    operations = self._extract_operations(resp.text)
                    service.operations = operations
                else:
                    service.error = f"HTTP {resp.status_code}"
        except Exception as e:
            service.error = str(e)

        if progress_callback and total > 0:
            pct = 40 + int((index / total) * 50)
            await progress_callback(pct, f"SOAP {index + 1}/{total}: {service.service_name}")

    @staticmethod
    def _extract_operations(wsdl_xml: str) -> List[str]:
        """Extract operation names from a WSDL."""
        if HAS_LXML:
            try:
                root = etree.fromstring(wsdl_xml.encode("utf-8"))
                ns = {"wsdl": "http://schemas.xmlsoap.org/wsdl/"}
                ops = []
                for op in root.findall(".//wsdl:operation", ns):
                    name = op.get("name", "")
                    if name and name not in ops:
                        ops.append(name)
                return ops
            except Exception:
                pass

        # Regex fallback
        return list(set(re.findall(
            r'<\w*:?operation\s+name=["\']([^"\']+)["\']',
            wsdl_xml, re.IGNORECASE
        )))

    # ──────────────────────────────────────────────────────────
    # HTTP helpers
    # ──────────────────────────────────────────────────────────

    async def _authenticated_get(
        self, client: httpx.AsyncClient, url: str
    ) -> httpx.Response:
        """GET with auth headers."""
        headers = {"Accept": "text/xml, application/xml"}
        if self.auth_type == "BASIC" and self.username and self.password:
            from base64 import b64encode
            creds = b64encode(f"{self.username}:{self.password}".encode()).decode()
            headers["Authorization"] = f"Basic {creds}"
        elif self.auth_type == "TOKEN" and self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        return await client.get(url, headers=headers)
