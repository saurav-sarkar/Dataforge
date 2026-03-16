"""
DFSecure — AI Risk Assessment Service

Uses the DataForgeAI AI Gateway to analyze user role portfolios
and generate risk scores (1-100) with actionable recommendations.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.fusion_user import DFSecureFusionUser
from src.models.role_assignment import DFSecureRoleAssignment

logger = logging.getLogger(__name__)

# ── Oracle Fusion Security Domain Prompt ──────────────────────────────────────

SYSTEM_PROMPT = """You are an Oracle Fusion Cloud security risk analyst embedded in DataForgeAI DFSecure.
You assess the risk level of a user's role portfolio based on:

1. **Separation of Duties (SoD)**: Roles that combine create + approve, or configure + execute.
   Examples: AP_INVOICE_SUPERVISOR + AP_PAYMENT_MANAGER, GL_JOURNAL_APPROVER + GL_JOURNAL_ENTRY.
2. **Excessive Privileges**: Super-user roles (IT_SECURITY_MANAGER, APPLICATION_IMPLEMENTATION_CONSULTANT)
   assigned to non-admin users, or too many privileged roles on one user.
3. **Dormant Roles**: Roles assigned but not required by the user's business function.
4. **Data Access Breadth**: Users with data access to ALL business units or ALL ledgers.
5. **Account Status Anomalies**: Suspended/inactive accounts still holding privileged roles.
6. **Compliance Concerns**: Roles that grant audit-sensitive access (GL journals, AP payments, PO approvals).

Scoring guidelines:
- 0-20: LOW — minimal risk, well-scoped roles
- 21-40: MODERATE — some excess but manageable
- 41-60: ELEVATED — SoD issues or excess privileges require attention
- 61-80: HIGH — significant risk, multiple SoD violations or super-user access
- 81-100: CRITICAL — immediate action needed, serious compliance exposure

You MUST respond with valid JSON only (no markdown, no explanation outside JSON):
{
  "risk_score": <integer 0-100>,
  "risk_level": "<LOW|MODERATE|ELEVATED|HIGH|CRITICAL>",
  "summary": "<1-2 sentence summary>",
  "findings": [
    {
      "category": "<SOD_CONFLICT|EXCESSIVE_PRIVILEGE|DORMANT_ROLE|DATA_ACCESS_BREADTH|ACCOUNT_ANOMALY|COMPLIANCE_RISK>",
      "severity": "<LOW|MEDIUM|HIGH|CRITICAL>",
      "description": "<specific finding>",
      "recommendation": "<actionable recommendation>"
    }
  ],
  "recommended_actions": [
    "<action 1>",
    "<action 2>"
  ]
}"""


class AIRiskService:
    """Assesses user risk via AI Gateway."""

    def __init__(self, db: Session):
        self.db = db
        self.base_url = settings.AI_GATEWAY_BASE_URL
        self.virtual_key = settings.AI_GATEWAY_VK_DFSECURE
        self.timeout = settings.AI_GATEWAY_TIMEOUT

    def _build_user_context(self, user: DFSecureFusionUser) -> str:
        """Build a textual context of the user's security posture for AI analysis."""
        # Get role assignments
        assignments = (
            self.db.query(DFSecureRoleAssignment)
            .filter(
                DFSecureRoleAssignment.fusion_user_id == user.id,
                DFSecureRoleAssignment.assignment_status.in_(["ASSIGNED", "PENDING_APPROVAL"]),
            )
            .all()
        )

        roles = [
            {
                "role_code": a.role_code,
                "role_name": getattr(a, "role_name", a.role_code),
                "status": a.assignment_status,
                "assigned_at": a.created_at.isoformat() if a.created_at else None,
                "expires_at": a.expires_at.isoformat() if a.expires_at else "permanent",
                "is_dormant": getattr(a, "is_dormant", False),
            }
            for a in assignments
        ]

        # Get SoD violations
        from src.models.sod_violation import DFSecureSoDViolation
        violations = (
            self.db.query(DFSecureSoDViolation)
            .filter(
                DFSecureSoDViolation.fusion_user_id == user.id,
                DFSecureSoDViolation.status.in_(["OPEN", "MITIGATED"]),
            )
            .all()
        )

        sod_conflicts = [
            {
                "rule_name": v.rule_name,
                "conflicting_roles": [v.role_code_a, v.role_code_b],
                "risk_level": v.risk_level,
                "status": v.status,
            }
            for v in violations
        ]

        context = {
            "user": {
                "username": user.username,
                "display_name": user.display_name,
                "business_unit": user.business_unit,
                "user_category": user.user_category,
                "account_status": user.account_status,
                "lifecycle_status": user.lifecycle_status,
            },
            "role_assignments": roles,
            "total_roles": len(roles),
            "dormant_roles": sum(1 for r in roles if r.get("is_dormant")),
            "permanent_roles": sum(1 for r in roles if r.get("expires_at") == "permanent"),
            "sod_violations": sod_conflicts,
            "total_sod_violations": len(sod_conflicts),
        }

        return json.dumps(context, indent=2)

    async def assess_user(self, user_id: str) -> dict[str, Any]:
        """Generate AI risk assessment for a single user."""
        user = self.db.query(DFSecureFusionUser).filter_by(id=user_id).first()
        if not user:
            return {"error": "User not found"}

        context = self._build_user_context(user)

        prompt = f"Analyze this Oracle Fusion user's security risk:\n\n{context}"

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(float(self.timeout)),
            ) as client:
                headers: dict[str, str] = {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                }
                if self.virtual_key:
                    headers["x-bf-vk"] = self.virtual_key

                response = await client.post(
                    "/v1/chat/completions",
                    headers=headers,
                    json={
                        "model": "claude-sonnet-4-20250514",
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": prompt},
                        ],
                        "max_tokens": 2048,
                        "temperature": 0.3,
                    },
                )

                if response.status_code != 200:
                    logger.error("AI Gateway error %d: %s", response.status_code, response.text)
                    return {"error": f"AI Gateway returned {response.status_code}"}

                data = response.json()
                content = data["choices"][0]["message"]["content"]

                # Parse JSON response from AI
                assessment = json.loads(content)

        except json.JSONDecodeError:
            logger.warning("AI returned non-JSON response, using raw text")
            assessment = {
                "risk_score": 50,
                "risk_level": "ELEVATED",
                "summary": "AI assessment returned non-standard format",
                "findings": [],
                "recommended_actions": [],
                "raw_response": content if "content" in dir() else None,
            }
        except httpx.ConnectError:
            logger.error("Cannot connect to AI Gateway at %s", self.base_url)
            return {"error": "AI Gateway unavailable"}
        except Exception as e:
            logger.exception("AI risk assessment failed: %s", e)
            return {"error": str(e)}

        # Persist to user record
        now = datetime.now(timezone.utc)
        user.risk_score = assessment.get("risk_score", 0)
        user.risk_assessment = assessment
        user.risk_assessed_at = now
        self.db.flush()

        return {
            "user_id": user_id,
            "username": user.username,
            "risk_score": user.risk_score,
            "risk_level": assessment.get("risk_level", "UNKNOWN"),
            "summary": assessment.get("summary", ""),
            "findings": assessment.get("findings", []),
            "recommended_actions": assessment.get("recommended_actions", []),
            "assessed_at": now.isoformat(),
        }

    def get_risk_stats(self, connection_id: str | None = None) -> dict[str, Any]:
        """Get aggregate risk statistics."""
        query = self.db.query(DFSecureFusionUser).filter(
            DFSecureFusionUser.risk_score.isnot(None),
        )
        if connection_id:
            query = query.filter(DFSecureFusionUser.connection_id == connection_id)

        users = query.all()
        if not users:
            return {
                "total_assessed": 0,
                "average_score": None,
                "high_risk_count": 0,
                "critical_count": 0,
                "distribution": {"low": 0, "moderate": 0, "elevated": 0, "high": 0, "critical": 0},
            }

        scores = [u.risk_score for u in users]
        avg = sum(scores) / len(scores)

        distribution = {"low": 0, "moderate": 0, "elevated": 0, "high": 0, "critical": 0}
        for s in scores:
            if s <= 20:
                distribution["low"] += 1
            elif s <= 40:
                distribution["moderate"] += 1
            elif s <= 60:
                distribution["elevated"] += 1
            elif s <= 80:
                distribution["high"] += 1
            else:
                distribution["critical"] += 1

        return {
            "total_assessed": len(users),
            "average_score": round(avg, 1),
            "high_risk_count": distribution["high"] + distribution["critical"],
            "critical_count": distribution["critical"],
            "distribution": distribution,
        }
