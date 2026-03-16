"""
DFSecure — ServiceNow ITSM Integration Service

Creates incidents and queries status via ServiceNow REST API.
"""

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class ServiceNowService:
    """ServiceNow REST API client for ITSM integration."""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    async def create_incident(
        self,
        short_description: str,
        description: str,
        urgency: int = 2,
        impact: int = 2,
        assignment_group: str | None = None,
    ) -> dict[str, Any]:
        """Create a ServiceNow incident."""
        payload: dict[str, Any] = {
            "short_description": short_description,
            "description": description,
            "urgency": str(urgency),
            "impact": str(impact),
            "category": "Security",
        }
        if assignment_group:
            payload["assignment_group"] = assignment_group

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.base_url}/api/now/table/incident",
                json=payload,
                headers=self._headers(),
            )

            if resp.status_code not in (200, 201):
                logger.error("ServiceNow create incident failed: %d %s", resp.status_code, resp.text[:500])
                return {"error": f"ServiceNow returned {resp.status_code}"}

            result = resp.json().get("result", {})
            return {
                "ticket_id": result.get("number", ""),
                "sys_id": result.get("sys_id", ""),
                "url": f"{self.base_url}/nav_to.do?uri=incident.do?sys_id={result.get('sys_id', '')}",
                "state": result.get("state", ""),
            }

    async def get_incident(self, sys_id: str) -> dict[str, Any]:
        """Query ServiceNow incident status."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.base_url}/api/now/table/incident/{sys_id}",
                headers=self._headers(),
            )

            if resp.status_code != 200:
                return {"error": f"ServiceNow returned {resp.status_code}"}

            result = resp.json().get("result", {})
            return {
                "ticket_id": result.get("number", ""),
                "state": result.get("state", ""),
                "resolution_code": result.get("close_code", ""),
                "resolution_notes": result.get("close_notes", ""),
            }

    async def test_connection(self) -> dict[str, Any]:
        """Test ServiceNow connectivity."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.base_url}/api/now/table/incident?sysparm_limit=1",
                    headers=self._headers(),
                )
                return {"success": resp.status_code == 200, "status_code": resp.status_code}
        except Exception as e:
            return {"success": False, "error": str(e)}
