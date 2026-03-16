"""
DFSecure — EBS Import Service

Parse Oracle EBS user-responsibility extracts and map to Fusion roles.
Generates provisioning plans for bulk role assignment.
"""

import csv
import io
import json
import logging
import uuid
from typing import Any

import httpx
from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.ebs_role_mapping import DFSecureEBSRoleMapping

logger = logging.getLogger(__name__)


class EBSImportService:
    """Imports EBS responsibility extracts and maps to Fusion roles."""

    def __init__(self, db: Session):
        self.db = db

    def list_mappings(self, skip: int = 0, limit: int = 100) -> tuple[list[DFSecureEBSRoleMapping], int]:
        query = self.db.query(DFSecureEBSRoleMapping).order_by(DFSecureEBSRoleMapping.ebs_responsibility_name)
        total = query.count()
        items = query.offset(skip).limit(limit).all()
        return items, total

    def create_or_update_mapping(self, data: dict[str, Any]) -> DFSecureEBSRoleMapping:
        """Create or update an EBS → Fusion mapping."""
        existing = None
        if data.get("ebs_responsibility_key"):
            existing = (
                self.db.query(DFSecureEBSRoleMapping)
                .filter_by(ebs_responsibility_key=data["ebs_responsibility_key"])
                .first()
            )

        if existing:
            existing.fusion_role_code = data.get("fusion_role_code", existing.fusion_role_code)
            existing.mapping_status = data.get("mapping_status", existing.mapping_status)
            existing.confidence = data.get("confidence", existing.confidence)
            existing.notes = data.get("notes", existing.notes)
            self.db.flush()
            return existing

        mapping = DFSecureEBSRoleMapping(
            id=str(uuid.uuid4()),
            ebs_responsibility_name=data["ebs_responsibility_name"],
            ebs_responsibility_key=data.get("ebs_responsibility_key"),
            fusion_role_code=data.get("fusion_role_code"),
            mapping_status=data.get("mapping_status", "UNMAPPED"),
            confidence=data.get("confidence"),
            notes=data.get("notes"),
            created_by=data.get("created_by"),
        )
        self.db.add(mapping)
        self.db.flush()
        return mapping

    def seed_mappings(self, seed_data: list[dict[str, Any]]) -> dict[str, int]:
        """Seed default EBS → Fusion mappings."""
        created = 0
        skipped = 0
        for item in seed_data:
            existing = (
                self.db.query(DFSecureEBSRoleMapping)
                .filter_by(ebs_responsibility_key=item.get("ebs_responsibility_key"))
                .first()
            )
            if existing:
                skipped += 1
                continue
            self.create_or_update_mapping({**item, "mapping_status": "MAPPED"})
            created += 1
        self.db.flush()
        return {"created": created, "skipped": skipped}

    def parse_ebs_extract(self, file_content: str) -> list[dict[str, str]]:
        """Parse CSV/TSV EBS user-responsibility extract."""
        reader = csv.DictReader(io.StringIO(file_content))
        records = []
        for row in reader:
            # Normalize column names (EBS exports vary)
            resp_name = (
                row.get("RESPONSIBILITY_NAME")
                or row.get("responsibility_name")
                or row.get("Responsibility Name")
                or ""
            )
            resp_key = (
                row.get("RESPONSIBILITY_KEY")
                or row.get("responsibility_key")
                or row.get("Responsibility Key")
                or ""
            )
            username = (
                row.get("USER_NAME")
                or row.get("user_name")
                or row.get("Username")
                or ""
            )
            if resp_name or resp_key:
                records.append({
                    "username": username.strip(),
                    "ebs_responsibility_name": resp_name.strip(),
                    "ebs_responsibility_key": resp_key.strip(),
                })
        return records

    def generate_plan(self, records: list[dict[str, str]]) -> dict[str, Any]:
        """Generate a provisioning plan from parsed EBS records."""
        # Look up mappings for each responsibility
        mapped = []
        unmapped = []
        unique_resps = {r["ebs_responsibility_key"] or r["ebs_responsibility_name"] for r in records}

        for resp_key in unique_resps:
            mapping = (
                self.db.query(DFSecureEBSRoleMapping)
                .filter(
                    (DFSecureEBSRoleMapping.ebs_responsibility_key == resp_key)
                    | (DFSecureEBSRoleMapping.ebs_responsibility_name == resp_key)
                )
                .first()
            )

            users = [r["username"] for r in records if (r["ebs_responsibility_key"] or r["ebs_responsibility_name"]) == resp_key]

            if mapping and mapping.fusion_role_code:
                mapped.append({
                    "ebs_responsibility": resp_key,
                    "fusion_role_code": mapping.fusion_role_code,
                    "confidence": mapping.confidence,
                    "users": users,
                })
            else:
                unmapped.append({
                    "ebs_responsibility": resp_key,
                    "users": users,
                })

        return {
            "total_records": len(records),
            "unique_responsibilities": len(unique_resps),
            "mapped": mapped,
            "unmapped": unmapped,
            "mapped_count": len(mapped),
            "unmapped_count": len(unmapped),
        }

    async def ai_suggest_mapping(self, ebs_responsibility_name: str) -> dict[str, Any]:
        """Use AI Gateway to suggest a Fusion role for an unmapped EBS responsibility."""
        prompt = f"""You are an Oracle ERP specialist. Map this Oracle EBS responsibility to the most appropriate Oracle Fusion Cloud role.

EBS Responsibility: "{ebs_responsibility_name}"

Common Oracle Fusion roles include:
- AP_INVOICE_SUPERVISOR, AP_PAYMENT_MANAGER, AP_ACCOUNTANT
- AR_BILLING_SPECIALIST, AR_COLLECTIONS_MANAGER
- GL_JOURNAL_ENTRY, GL_JOURNAL_APPROVER, GL_PERIOD_CLOSE_MANAGER
- PO_BUYER, PO_PROCUREMENT_MANAGER
- FA_ASSET_ACCOUNTANT, FA_ASSET_MANAGER
- HR_SPECIALIST, HR_MANAGER, PAYROLL_ADMINISTRATOR
- IT_SECURITY_MANAGER, APPLICATION_IMPLEMENTATION_CONSULTANT

Respond with JSON only:
{{"fusion_role_code": "<best match>", "confidence": <0.0 to 1.0>, "reasoning": "<brief explanation>"}}"""

        try:
            async with httpx.AsyncClient(
                base_url=settings.AI_GATEWAY_BASE_URL,
                timeout=httpx.Timeout(float(settings.AI_GATEWAY_TIMEOUT)),
            ) as client:
                headers: dict[str, str] = {"Content-Type": "application/json", "Accept": "application/json"}
                if settings.AI_GATEWAY_VK_DFSECURE:
                    headers["x-bf-vk"] = settings.AI_GATEWAY_VK_DFSECURE

                resp = await client.post(
                    "/v1/chat/completions",
                    headers=headers,
                    json={
                        "model": "claude-sonnet-4-20250514",
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 256,
                        "temperature": 0.2,
                    },
                )

                if resp.status_code != 200:
                    return {"error": f"AI Gateway returned {resp.status_code}"}

                content = resp.json()["choices"][0]["message"]["content"]
                suggestion = json.loads(content)
                return {
                    "ebs_responsibility_name": ebs_responsibility_name,
                    "suggested_fusion_role_code": suggestion.get("fusion_role_code"),
                    "confidence": suggestion.get("confidence", 0),
                    "reasoning": suggestion.get("reasoning", ""),
                }
        except Exception as e:
            logger.warning("AI mapping suggestion failed: %s", e)
            return {"error": str(e)}
