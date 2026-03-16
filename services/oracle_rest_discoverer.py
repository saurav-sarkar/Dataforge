"""
Oracle REST Discovery Service

Version probe + three-pass /describe strategy against Oracle Fusion REST APIs:
  Pass 0: Probe /resources to auto-detect the REST API version
  Pass 1: GET /describe on the root resource catalog
  Pass 2: GET /describe on each discovered resource
  Pass 3: GET /describe on each child resource

Uses httpx async client with rate limiting and configurable auth.
"""

import asyncio
import logging
import re
from base64 import b64encode
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)


@dataclass
class DiscoveredResource:
    """A single REST resource discovered from an Oracle pod."""
    name: str
    url: str
    describe_url: str
    schema: Dict[str, Any] = field(default_factory=dict)
    fields: List[Dict[str, Any]] = field(default_factory=list)
    child_resources: List[Dict[str, Any]] = field(default_factory=list)
    error: Optional[str] = None
    # Phase 1: Classified field subsets (derived from /describe attributes)
    writable_fields: List[Dict[str, Any]] = field(default_factory=list)
    updatable_fields: List[Dict[str, Any]] = field(default_factory=list)
    read_only_fields: List[Dict[str, Any]] = field(default_factory=list)


class OracleRESTDiscoverer:
    """
    Discovers Oracle Fusion REST API endpoints by crawling /describe.

    Auth modes:
    - BASIC: username + password → Basic header
    - OAUTH: client_id + client_secret → Bearer token (not yet implemented)
    - TOKEN: pre-existing Bearer token
    """

    # Known API families and their resource base paths
    API_FAMILIES = {
        "fscmRestApi": "/fscmRestApi/resources",
        "hcmRestApi": "/hcmRestApi/resources",
        "crmRestApi": "/crmRestApi/resources",
    }

    def __init__(
        self,
        pod_base_url: str,
        rest_version: str = "11.13.18.05",
        auth_type: str = "BASIC",
        username: Optional[str] = None,
        password: Optional[str] = None,
        token: Optional[str] = None,
        max_rps: int = 5,
        max_concurrent: int = 3,
        timeout: int = 120,
    ):
        self.pod_base_url = self._normalize_base_url(pod_base_url)
        self.rest_version = rest_version
        self.auth_type = auth_type.upper()
        self.username = username
        self.password = password
        self.token = token
        self.max_rps = max_rps
        self.timeout = timeout

        # Rate limiting
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._rate_delay = 1.0 / max_rps if max_rps > 0 else 0

        # Auth headers
        self._auth_headers = self._build_auth_headers()

        # Set after version probe runs
        self.detected_version: Optional[str] = None

    async def discover_all(
        self,
        progress_callback=None,
    ) -> List[DiscoveredResource]:
        """
        Execute version probe + three-pass discovery.

        Args:
            progress_callback: async callable(pct: int, message: str)

        Returns:
            List of DiscoveredResource with schemas populated.
        """
        all_resources: List[DiscoveredResource] = []

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            verify=True,
            follow_redirects=True,
        ) as client:
            # Pass 0: Auto-detect REST API version
            if progress_callback:
                await progress_callback(1, "Probing REST API version...")

            detected = await self._probe_version(client)
            if detected:
                old_version = self.rest_version
                self.rest_version = detected
                self.detected_version = detected
                logger.info(f"Version probe: detected {detected} (was {old_version})")
                if progress_callback:
                    await progress_callback(3, f"Detected REST version: {detected}")
            else:
                logger.info(f"Version probe: no version detected, using {self.rest_version}")
                if progress_callback:
                    await progress_callback(3, f"Using configured version: {self.rest_version}")

            # Pass 1: Discover root resources from each API family
            if progress_callback:
                await progress_callback(5, "Pass 1: Discovering root resources...")

            root_resources = await self._pass1_discover_roots(client)
            logger.info(f"Pass 1 complete: {len(root_resources)} root resources found")

            if progress_callback:
                await progress_callback(20, f"Pass 1 complete: {len(root_resources)} resources")

            # Pass 2: /describe each root resource
            if progress_callback:
                await progress_callback(25, "Pass 2: Extracting schemas...")

            described = await self._pass2_describe_resources(client, root_resources, progress_callback)
            all_resources.extend(described)

            # Pass 3: Discover and describe child resources
            if progress_callback:
                await progress_callback(70, "Pass 3: Discovering child resources...")

            children = await self._pass3_discover_children(client, described, progress_callback)
            all_resources.extend(children)

            if progress_callback:
                await progress_callback(95, f"Discovery complete: {len(all_resources)} total resources")

        return all_resources

    # ──────────────────────────────────────────────────────────
    # Pass 0: Version probe
    # ──────────────────────────────────────────────────────────

    # Matches Oracle REST version strings like "11.13.18.05", "11.14.1.0"
    _VERSION_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){2,5})\b")

    async def _probe_version(self, client: httpx.AsyncClient) -> Optional[str]:
        """
        Auto-detect the Oracle REST API version by probing endpoints.

        Strategy (tries each API family, returns on first success):
          1. GET /{family}/resources  — catalog root often lists versions
          2. GET /{family}/resources/latest/describe — Oracle alias for current version
          3. Parse the response to extract the real version string

        Oracle catalog responses vary by release but typically include:
          - {"items": [{"version": "11.13.18.05", "isLatest": true}]}
          - {"Resources": {"...": {...}}} with version in links/hrefs
          - A redirect from /latest/ to the real version path
        """
        for family, base_path in self.API_FAMILIES.items():
            # Strategy 1: Hit the bare /resources endpoint
            catalog_url = f"{self.pod_base_url}{base_path}"
            version = await self._probe_single(client, catalog_url, family)
            if version:
                return version

            # Strategy 2: Try "latest" alias — the redirect/response reveals the real version
            latest_url = f"{self.pod_base_url}{base_path}/latest/describe"
            version = await self._probe_single(client, latest_url, family)
            if version:
                return version

        return None

    async def _probe_single(
        self, client: httpx.AsyncClient, url: str, family: str
    ) -> Optional[str]:
        """Probe a single URL and attempt to extract a version string."""
        try:
            resp = await self._throttled_get(client, url)
            if resp.status_code != 200:
                logger.debug(f"Version probe {family} {url}: HTTP {resp.status_code}")
                return None

            # Check if we were redirected — the final URL may contain the version
            # e.g. /resources/latest/describe → /resources/11.13.18.05/describe
            final_url = str(resp.url)
            version = self._extract_version_from_url(final_url)
            if version:
                logger.info(f"Version probe {family}: detected {version} from redirect URL")
                return version

            # Try to parse the response body
            data = resp.json()
            version = self._extract_version_from_response(data)
            if version:
                logger.info(f"Version probe {family}: detected {version} from response body")
                return version

        except Exception as e:
            logger.debug(f"Version probe {family} {url}: {e}")

        return None

    @classmethod
    def _extract_version_from_url(cls, url: str) -> Optional[str]:
        """Extract version from a URL path like /resources/11.13.18.05/describe."""
        # Match /resources/{version}/ in the URL path
        match = re.search(r"/resources/(\d{1,3}(?:\.\d{1,3}){2,5})(?:/|$)", url)
        return match.group(1) if match else None

    @classmethod
    def _extract_version_from_response(cls, data: Any) -> Optional[str]:
        """
        Extract version from an Oracle REST catalog response.

        Handles multiple Oracle response formats:
          - {"items": [{"version": "11.13.18.05", "isLatest": true}]}
          - {"version": "11.13.18.05"}
          - Links/hrefs containing version paths
        """
        if not isinstance(data, dict):
            return None

        # Direct "version" key
        if "version" in data:
            v = str(data["version"])
            if cls._VERSION_RE.match(v):
                return v

        # "items" array with version objects (Oracle's typical catalog format)
        items = data.get("items", [])
        if isinstance(items, list):
            # Prefer the latest version
            for item in items:
                if isinstance(item, dict) and item.get("isLatest"):
                    v = str(item.get("version", ""))
                    if cls._VERSION_RE.match(v):
                        return v
            # Fall back to first item with a version
            for item in items:
                if isinstance(item, dict) and "version" in item:
                    v = str(item["version"])
                    if cls._VERSION_RE.match(v):
                        return v

        # Scan "links" array for href containing a version path
        links = data.get("links", [])
        if isinstance(links, list):
            for link in links:
                href = link.get("href", "") if isinstance(link, dict) else ""
                version = cls._extract_version_from_url(href)
                if version:
                    return version

        # Scan "Resources" keys — values often have a "links" array
        resources = data.get("Resources", data.get("resources", {}))
        if isinstance(resources, dict):
            for _name, info in resources.items():
                if isinstance(info, dict):
                    for link in info.get("links", []):
                        href = link.get("href", "") if isinstance(link, dict) else ""
                        version = cls._extract_version_from_url(href)
                        if version:
                            return version
                # Only check first resource to avoid scanning everything
                break

        return None

    # ──────────────────────────────────────────────────────────
    # Pass 1: Root resource catalog
    # ──────────────────────────────────────────────────────────

    async def _pass1_discover_roots(
        self, client: httpx.AsyncClient
    ) -> List[DiscoveredResource]:
        """Get the catalog of top-level resources from each API family."""
        resources = []

        for family, base_path in self.API_FAMILIES.items():
            describe_url = f"{self.pod_base_url}{base_path}/{self.rest_version}/describe"
            try:
                resp = await self._throttled_get(client, describe_url)
                if resp.status_code == 200:
                    data = resp.json()
                    # Oracle /describe returns {"Resources": {"invoices": {...}, ...}}
                    resource_map = data.get("Resources", data.get("resources", {}))
                    for name, info in resource_map.items():
                        url = f"{self.pod_base_url}{base_path}/{self.rest_version}/{name}"
                        resources.append(DiscoveredResource(
                            name=name,
                            url=url,
                            describe_url=f"{url}/describe",
                        ))
                else:
                    logger.warning(f"Pass 1 {family}: HTTP {resp.status_code}")
            except Exception as e:
                logger.error(f"Pass 1 {family} error: {e}")

        return resources

    # ──────────────────────────────────────────────────────────
    # Pass 2: /describe each root
    # ──────────────────────────────────────────────────────────

    async def _pass2_describe_resources(
        self,
        client: httpx.AsyncClient,
        resources: List[DiscoveredResource],
        progress_callback=None,
    ) -> List[DiscoveredResource]:
        """Call /describe on each root resource to get field schema."""
        total = len(resources)
        tasks = []
        for i, res in enumerate(resources):
            tasks.append(self._describe_single(client, res, i, total, progress_callback))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        described = []
        for r in results:
            if isinstance(r, DiscoveredResource):
                described.append(r)
            elif isinstance(r, Exception):
                logger.error(f"Pass 2 error: {r}")

        return described

    async def _describe_single(
        self,
        client: httpx.AsyncClient,
        resource: DiscoveredResource,
        index: int,
        total: int,
        progress_callback=None,
    ) -> DiscoveredResource:
        """Describe a single resource."""
        try:
            resp = await self._throttled_get(client, resource.describe_url)
            if resp.status_code == 200:
                data = resp.json()
                resource.schema = data
                resource.fields = self._extract_fields(data)
                resource.child_resources = self._extract_children(data, resource.name)
                # Phase 1: Classify fields by insertable/updatable/readOnly
                classified = self._classify_fields(data)
                resource.writable_fields = classified["writable"]
                resource.updatable_fields = classified["updatable"]
                resource.read_only_fields = classified["read_only"]
            else:
                resource.error = f"HTTP {resp.status_code}"
        except Exception as e:
            resource.error = str(e)

        if progress_callback and total > 0:
            pct = 25 + int((index / total) * 45)
            await progress_callback(pct, f"Described {index + 1}/{total}: {resource.name}")

        return resource

    # ──────────────────────────────────────────────────────────
    # Pass 3: Child resources
    # ──────────────────────────────────────────────────────────

    async def _pass3_discover_children(
        self,
        client: httpx.AsyncClient,
        parents: List[DiscoveredResource],
        progress_callback=None,
    ) -> List[DiscoveredResource]:
        """Discover and describe child resources."""
        children = []
        child_tasks = []

        for parent in parents:
            for child_info in parent.child_resources:
                child_name = child_info.get("name", "")
                child_url = f"{parent.url}/child/{child_name}"
                child_res = DiscoveredResource(
                    name=child_name,
                    url=child_url,
                    describe_url=f"{child_url}/describe",
                )
                child_tasks.append(
                    self._describe_single(client, child_res, len(child_tasks), len(parent.child_resources))
                )

        if child_tasks:
            results = await asyncio.gather(*child_tasks, return_exceptions=True)
            for r in results:
                if isinstance(r, DiscoveredResource):
                    children.append(r)

        if progress_callback:
            await progress_callback(90, f"Pass 3 complete: {len(children)} child resources")

        return children

    # ──────────────────────────────────────────────────────────
    # HTTP helpers
    # ──────────────────────────────────────────────────────────

    async def _throttled_get(
        self, client: httpx.AsyncClient, url: str
    ) -> httpx.Response:
        """Rate-limited GET request with auth headers."""
        async with self._semaphore:
            if self._rate_delay > 0:
                await asyncio.sleep(self._rate_delay)
            return await client.get(url, headers=self._auth_headers)

    @staticmethod
    def _normalize_base_url(url: str) -> str:
        """
        Normalize an Oracle Fusion base URL for REST API access.

        Common issue: users paste the SSO login URL (login-xxx.fa.ocs.oraclecloud.com)
        but REST APIs live on the base hostname (xxx.fa.ocs.oraclecloud.com).
        """
        url = url.rstrip("/")
        # Strip "login-" prefix from Oracle Fusion SSO URLs
        # e.g. https://login-ibyqjb-dev2.fa.ocs.oraclecloud.com
        #   → https://ibyqjb-dev2.fa.ocs.oraclecloud.com / https://air-ibyqjb-test.fa.ocs.oraclecloud.com
        url = re.sub(r"(https?://)login-", r"\1", url)
        return url

    def _build_auth_headers(self) -> Dict[str, str]:
        """Build authentication headers based on auth_type."""
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if self.auth_type == "BASIC" and self.username and self.password:
            creds = b64encode(f"{self.username}:{self.password}".encode()).decode()
            headers["Authorization"] = f"Basic {creds}"
        elif self.auth_type == "TOKEN" and self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        # OAUTH would need token exchange — deferred
        return headers

    # ──────────────────────────────────────────────────────────
    # Schema parsing
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def _extract_fields(describe_response: Dict) -> List[Dict[str, Any]]:
        """Extract field list from a /describe response.

        Preserves insertable/updatable/readOnly flags for downstream classification.
        """
        fields = []
        # Oracle REST /describe typically returns attributes in "attributes" key
        attrs = describe_response.get("attributes", [])
        if isinstance(attrs, list):
            for attr in attrs:
                fields.append({
                    "name": attr.get("name", ""),
                    "type": attr.get("type", "string"),
                    "required": attr.get("required", False),
                    "insertable": attr.get("insertable", False),
                    "updatable": attr.get("updatable", True),
                    "readOnly": attr.get("readOnly", False),
                    "max_length": attr.get("maxLength"),
                    "title": attr.get("title", ""),
                })
        elif isinstance(attrs, dict):
            for name, info in attrs.items():
                if isinstance(info, dict):
                    fields.append({
                        "name": name,
                        "type": info.get("type", "string"),
                        "required": info.get("required", False),
                        "insertable": info.get("insertable", False),
                        "updatable": info.get("updatable", False),
                        "readOnly": info.get("readOnly", False),
                    })
                else:
                    fields.append({
                        "name": name,
                        "type": "string",
                        "required": False,
                        "insertable": False,
                        "updatable": False,
                        "readOnly": True,
                    })
        return fields

    @staticmethod
    def _classify_fields(describe_response: Dict) -> Dict[str, List[Dict[str, Any]]]:
        """
        Classify /describe attributes into writable (POST), updatable (PATCH),
        and read-only (GET-only) field lists.

        Oracle REST /describe attributes contain flags:
          - insertable: true  → field can be sent in a POST (create)
          - updatable: true   → field can be sent in a PATCH (update)
          - readOnly: true    → field is output-only (GET response)

        A field with insertable=true is a POST-writable field.
        A field with updatable=true is a PATCH-updatable field.
        A field that is neither insertable nor updatable (or readOnly=true) is read-only.
        """
        writable: List[Dict[str, Any]] = []
        updatable: List[Dict[str, Any]] = []
        read_only: List[Dict[str, Any]] = []

        attrs = describe_response.get("attributes", [])
        if isinstance(attrs, list):
            for attr in attrs:
                field_info = {
                    "name": attr.get("name", ""),
                    "type": attr.get("type", "string"),
                    "required": attr.get("required", False),
                    "insertable": attr.get("insertable", False),
                    "updatable": attr.get("updatable", False),
                    "readOnly": attr.get("readOnly", False),
                    "max_length": attr.get("maxLength"),
                    "title": attr.get("title", ""),
                    "description": attr.get("description", ""),
                }
                is_insertable = attr.get("insertable", False)
                is_updatable = attr.get("updatable", False)
                is_read_only = attr.get("readOnly", False)

                if is_insertable:
                    writable.append(field_info)
                if is_updatable:
                    updatable.append(field_info)
                if is_read_only or (not is_insertable and not is_updatable):
                    read_only.append(field_info)
        elif isinstance(attrs, dict):
            for name, info in attrs.items():
                if not isinstance(info, dict):
                    info = {}
                field_info = {
                    "name": name,
                    "type": info.get("type", "string"),
                    "required": info.get("required", False),
                    "insertable": info.get("insertable", False),
                    "updatable": info.get("updatable", False),
                    "readOnly": info.get("readOnly", False),
                    "max_length": info.get("maxLength"),
                    "title": info.get("title", ""),
                    "description": info.get("description", ""),
                }
                is_insertable = info.get("insertable", False)
                is_updatable = info.get("updatable", False)
                is_read_only = info.get("readOnly", False)

                if is_insertable:
                    writable.append(field_info)
                if is_updatable:
                    updatable.append(field_info)
                if is_read_only or (not is_insertable and not is_updatable):
                    read_only.append(field_info)

        return {"writable": writable, "updatable": updatable, "read_only": read_only}

    @staticmethod
    def _extract_children(describe_response: Dict, parent_name: str) -> List[Dict[str, Any]]:
        """Extract child resource references from a /describe response."""
        children = []
        # Oracle REST /describe lists children in "children" or "collection" keys
        child_list = describe_response.get("children", describe_response.get("collection", []))
        if isinstance(child_list, list):
            for child in child_list:
                if isinstance(child, dict):
                    children.append({
                        "name": child.get("name", ""),
                        "parent": parent_name,
                    })
                elif isinstance(child, str):
                    children.append({"name": child, "parent": parent_name})
        elif isinstance(child_list, dict):
            for name in child_list:
                children.append({"name": name, "parent": parent_name})
        return children
