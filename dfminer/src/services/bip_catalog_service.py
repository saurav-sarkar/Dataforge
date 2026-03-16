"""
DFMiner — BIP CatalogService Client
Auto-provisions the DFMiner_SQL report on Oracle BI Publisher.

Uses BI Publisher REST Catalog API (primary) with SOAP fallback.
REST endpoint: /xmlpserver/services/rest/v1/catalogservice
SOAP endpoint: /xmlpserver/services/v2/CatalogService

The report uses a lexical parameter &p_sql to pass arbitrary SQL,
making it a passthrough for any SELECT query against the Fusion DB.
"""
import base64
import json
import logging
import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

# Try multiple REST API paths — varies across Oracle Cloud versions
REST_CATALOG_PATHS = [
    "/xmlpserver/services/rest/v1/catalogservice",
    "/xmlpserver/services/rest/v1/catalogs",
]

# ─── XDM Template (Data Model) ───────────────────────────────────────────────
# Uses DBMS_XMLGEN.GETXML(:p_sql) — a standard Oracle bind parameter.
# This avoids the unreliable nsQuery/lexical parameter approach (&p_sql)
# which doesn't work via SOAP on many Fusion Cloud pods.
# DBMS_XMLGEN executes the SQL dynamically and returns results as XML.

XDM_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<dataModel xmlns="http://xmlns.oracle.com/oxp/xmlp" version="2.0"
           defaultDataSourceRef="{data_source}">
  <description>DFMiner SQL Passthrough — auto-provisioned by DataForgeAI</description>
  <dataProperties>
    <property name="include_parameters" value="true"/>
    <property name="include_null_Element" value="true"/>
    <property name="xml_tag_case" value="upper"/>
    <property name="generate_output_format" value="xml"/>
  </dataProperties>
  <dataSets>
    <dataSet name="DS1" type="complex">
      <sql dataSourceRef="{data_source}" xmlRowTagName="ROW"
           bindMultiValueAsCommaSepStr="false">
        <![CDATA[SELECT DBMS_XMLGEN.GETXML(:p_sql) AS XML_DATA FROM DUAL]]>
      </sql>
    </dataSet>
  </dataSets>
  <parameters>
    <parameter name="p_sql" dataType="xsd:string" defaultValue="SELECT 1 AS TEST_OK FROM DUAL">
      <input label="SQL Query" size="100"/>
    </parameter>
  </parameters>
  <valueSets/>
  <bursting/>
  <display>
    <layouts><layout>default</layout></layouts>
  </display>
</dataModel>"""

# ─── XDO Template (Report) ───────────────────────────────────────────────────

XDO_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<report xmlns="http://xmlns.oracle.com/oxp/xmlp" version="1.1"
        name="DFMiner_SQL" dataModel="/Custom/DFMiner/DFMiner_SQL.xdm">
  <description>DFMiner SQL Passthrough Report — auto-provisioned by DataForgeAI</description>
  <templates>
    <template label="CSV" type="csv" url="" default="true" locale="en_US"/>
  </templates>
  <output>
    <defaultOutputType>csv</defaultOutputType>
  </output>
</report>"""


class BIPCatalogError(Exception):
    """Error interacting with BIP CatalogService."""

    def __init__(self, message: str, status_code: int | None = None):
        self.status_code = status_code
        super().__init__(message)


def _create_session() -> requests.Session:
    """Create an HTTP session with retry logic."""
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=1,
        status_forcelist=[502, 503, 504],
        allowed_methods=["POST", "GET", "DELETE"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": "DFMiner/0.1.0"})
    return session


# ─── REST Catalog API ─────────────────────────────────────────────────────────


def _rest_request(
    pod_url: str,
    auth_token: str,
    method: str,
    path: str,
    json_body: dict | None = None,
    timeout: int = 60,
) -> dict | None:
    """Send a REST request to the BIP Catalog API."""
    url = f"{pod_url.rstrip('/')}{REST_CATALOG_PATH}/{path}"
    session = _create_session()

    headers = {
        "Authorization": auth_token,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    try:
        resp = session.request(
            method, url,
            json=json_body,
            headers=headers,
            timeout=timeout,
        )
    except requests.Timeout:
        raise BIPCatalogError("REST CatalogService request timed out")
    except requests.RequestException as e:
        raise BIPCatalogError(f"REST CatalogService request failed: {e}")

    logger.info(
        "REST Catalog %s %s → HTTP %d (body=%s)",
        method, path, resp.status_code, resp.text[:500],
    )

    if resp.status_code == 401:
        raise BIPCatalogError("Authentication failed", status_code=401)

    if resp.status_code == 404:
        return None

    if resp.status_code >= 400:
        detail = resp.text[:500]
        try:
            err = resp.json()
            detail = err.get("message") or err.get("error") or detail
        except Exception:
            pass
        raise BIPCatalogError(
            f"REST CatalogService error (HTTP {resp.status_code}): {detail}",
            status_code=resp.status_code,
        )

    if not resp.text.strip():
        return {}

    try:
        return resp.json()
    except ValueError:
        # Some endpoints return plain text
        return {"result": resp.text.strip()}


def rest_object_exists(
    pod_url: str, auth_token: str, path: str, timeout: int = 30
) -> bool:
    """Check if a catalog object exists via REST API."""
    try:
        result = _rest_request(
            pod_url, auth_token, "GET",
            f"objectExist?objectAbsolutePath={requests.utils.quote(path)}",
            timeout=timeout,
        )
        if result is None:
            return False
        # Response is {"objectExistReturn": true/false} or plain text
        val = result.get("objectExistReturn") or result.get("result", "")
        return str(val).lower() == "true"
    except BIPCatalogError:
        return False


def rest_create_folder(
    pod_url: str, auth_token: str, folder_path: str, timeout: int = 30
) -> bool:
    """Create a folder via REST API."""
    if rest_object_exists(pod_url, auth_token, folder_path, timeout):
        logger.info("BIP folder already exists: %s", folder_path)
        return True

    try:
        result = _rest_request(
            pod_url, auth_token, "POST", "createFolder",
            json_body={"folderAbsolutePathURL": folder_path},
            timeout=timeout,
        )
        success = result is not None
        if success:
            logger.info("Created BIP folder via REST: %s", folder_path)
        return success
    except BIPCatalogError as e:
        if "already exists" in str(e).lower():
            return True
        raise


def rest_create_object(
    pod_url: str,
    auth_token: str,
    object_path: str,
    object_type: str,
    content: str,
    timeout: int = 60,
) -> bool:
    """Create/update a catalog object via REST API."""
    encoded_content = base64.b64encode(content.encode("utf-8")).decode("utf-8")

    try:
        result = _rest_request(
            pod_url, auth_token, "POST", "createObject",
            json_body={
                "reportObjectAbsolutePathURL": object_path,
                "objectType": object_type,
                "objectData": encoded_content,
            },
            timeout=timeout,
        )
        success = result is not None
        if success:
            logger.info("Created BIP object via REST: %s (type=%s)", object_path, object_type)
        return success
    except BIPCatalogError as e:
        if "already exists" in str(e).lower():
            logger.info("BIP object already exists: %s", object_path)
            return True
        raise


def rest_delete_object(
    pod_url: str, auth_token: str, object_path: str, timeout: int = 30
) -> bool:
    """Delete a catalog object via REST API (used for force re-deploy)."""
    try:
        _rest_request(
            pod_url, auth_token, "POST", "deleteObject",
            json_body={"objectAbsolutePathURL": object_path},
            timeout=timeout,
        )
        logger.info("Deleted BIP object via REST: %s", object_path)
        return True
    except BIPCatalogError:
        return False


# ─── Auto-Setup Orchestrator ─────────────────────────────────────────────────


def auto_setup_bip(
    pod_url: str,
    auth_token: str,
    data_source: str = "ApplicationDB_FSCM",
    folder_path: str = "/Custom/DFMiner",
    force: bool = False,
) -> dict[str, Any]:
    """
    Auto-provision the DFMiner BIP report on the pod via REST Catalog API.

    Steps:
    1. Check if report already exists (skip if not force)
    2. Create /Custom/DFMiner folder
    3. Create/replace DFMiner_SQL.xdm (data model with nsQuery=true)
    4. Create/replace DFMiner_SQL.xdo (report)
    5. Verify report is accessible

    Returns dict with status, report_path, etc.
    """
    report_xdm_path = f"{folder_path}/DFMiner_SQL.xdm"
    report_xdo_path = f"{folder_path}/DFMiner_SQL.xdo"
    start = time.time()

    # Step 1: Check if already set up
    if not force and rest_object_exists(pod_url, auth_token, report_xdo_path):
        duration_ms = int((time.time() - start) * 1000)
        logger.info("BIP report already exists at %s", report_xdo_path)
        return {
            "success": True,
            "message": "BIP report already deployed",
            "bip_status": "available",
            "report_path": report_xdo_path,
            "folder_path": folder_path,
            "data_source": data_source,
            "duration_ms": duration_ms,
        }

    # Force re-deploy: delete existing objects first
    if force:
        rest_delete_object(pod_url, auth_token, report_xdo_path)
        rest_delete_object(pod_url, auth_token, report_xdm_path)

    # Step 2: Create folder
    try:
        rest_create_folder(pod_url, auth_token, folder_path)
    except BIPCatalogError as e:
        duration_ms = int((time.time() - start) * 1000)
        return {
            "success": False,
            "message": f"Failed to create folder: {e}",
            "bip_status": "setup_failed",
            "duration_ms": duration_ms,
        }

    # Step 3: Create data model (.xdm) — with nsQuery=true for lexical params
    xdm_content = XDM_TEMPLATE.format(data_source=data_source)
    try:
        rest_create_object(pod_url, auth_token, report_xdm_path, "xdm", xdm_content)
    except BIPCatalogError as e:
        duration_ms = int((time.time() - start) * 1000)
        return {
            "success": False,
            "message": f"Failed to create data model: {e}",
            "bip_status": "setup_failed",
            "duration_ms": duration_ms,
        }

    # Step 4: Create report (.xdo)
    try:
        rest_create_object(pod_url, auth_token, report_xdo_path, "xdo", XDO_TEMPLATE)
    except BIPCatalogError as e:
        duration_ms = int((time.time() - start) * 1000)
        return {
            "success": False,
            "message": f"Failed to create report: {e}",
            "bip_status": "setup_failed",
            "duration_ms": duration_ms,
        }

    # Step 5: Verify
    exists = rest_object_exists(pod_url, auth_token, report_xdo_path)
    duration_ms = int((time.time() - start) * 1000)

    if exists:
        logger.info(
            "BIP auto-setup completed in %dms: %s (data_source=%s)",
            duration_ms, report_xdo_path, data_source,
        )
        return {
            "success": True,
            "message": f"BIP report deployed successfully in {duration_ms}ms",
            "bip_status": "available",
            "report_path": report_xdo_path,
            "folder_path": folder_path,
            "data_source": data_source,
            "duration_ms": duration_ms,
        }
    else:
        return {
            "success": False,
            "message": "Report created but verification failed — check BIP permissions",
            "bip_status": "setup_failed",
            "duration_ms": duration_ms,
        }
