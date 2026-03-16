"""
DFSecure — Jira ITSM Integration Service

Creates issues and queries status via Jira REST API.
"""

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class JiraService:
    """Jira REST API client for ITSM integration."""

    def __init__(self, base_url: str, api_key: str, project_key: str = "SEC"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.project_key = project_key

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    async def create_issue(
        self,
        summary: str,
        description: str,
        issue_type: str = "Task",
        priority: str = "Medium",
        labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Create a Jira issue."""
        payload: dict[str, Any] = {
            "fields": {
                "project": {"key": self.project_key},
                "summary": summary,
                "description": description,
                "issuetype": {"name": issue_type},
                "priority": {"name": priority},
            }
        }
        if labels:
            payload["fields"]["labels"] = labels

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.base_url}/rest/api/2/issue",
                json=payload,
                headers=self._headers(),
            )

            if resp.status_code not in (200, 201):
                logger.error("Jira create issue failed: %d %s", resp.status_code, resp.text[:500])
                return {"error": f"Jira returned {resp.status_code}"}

            result = resp.json()
            return {
                "ticket_id": result.get("key", ""),
                "url": f"{self.base_url}/browse/{result.get('key', '')}",
                "self": result.get("self", ""),
            }

    async def get_issue(self, issue_key: str) -> dict[str, Any]:
        """Query Jira issue status."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.base_url}/rest/api/2/issue/{issue_key}",
                headers=self._headers(),
            )

            if resp.status_code != 200:
                return {"error": f"Jira returned {resp.status_code}"}

            result = resp.json()
            fields = result.get("fields", {})
            return {
                "ticket_id": result.get("key", ""),
                "status": fields.get("status", {}).get("name", ""),
                "resolution": fields.get("resolution", {}).get("name") if fields.get("resolution") else None,
            }

    async def test_connection(self) -> dict[str, Any]:
        """Test Jira connectivity."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.base_url}/rest/api/2/myself",
                    headers=self._headers(),
                )
                return {"success": resp.status_code == 200, "status_code": resp.status_code}
        except Exception as e:
            return {"success": False, "error": str(e)}
