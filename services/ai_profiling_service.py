"""
AI Data Profiling Service

Uses AI Gateway for intelligent data profiling including
pattern detection, quality assessment, and anomaly identification.

Location: services/ai_profiling_service.py
"""

import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from services.ai_gateway_client import (
    AIGatewayClient,
    get_ai_gateway_client,
    AIUseCase,
    AIGatewayError,
)

logger = logging.getLogger(__name__)


# =============================================================================
# MODELS
# =============================================================================

class ColumnProfile(BaseModel):
    """Profile statistics for a single column"""
    column_name: str
    data_type: str
    total_count: int
    null_count: int
    unique_count: int
    sample_values: List[str] = []
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    patterns_detected: List[str] = []


class DataQualityIssue(BaseModel):
    """A data quality issue identified by AI"""
    column_name: str
    issue_type: str  # missing_values, invalid_format, outlier, inconsistent
    severity: str  # critical, high, medium, low
    description: str
    affected_rows_estimate: Optional[int] = None
    sample_values: List[str] = []
    suggested_fix: Optional[str] = None


class ColumnInsight(BaseModel):
    """AI-generated insight about a column"""
    column_name: str
    inferred_semantic_type: str  # name, email, phone, address, etc.
    confidence: float = Field(ge=0.0, le=1.0)
    insights: List[str]
    recommendations: List[str]


class DataProfileResponse(BaseModel):
    """Complete AI profiling response"""
    summary: str
    overall_quality_score: float = Field(ge=0.0, le=100.0)
    total_columns: int
    total_rows: int
    issues: List[DataQualityIssue]
    insights: List[ColumnInsight]
    recommendations: List[str]
    ai_model_used: str
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# SERVICE
# =============================================================================

class AIProfilingService:
    """
    Service for AI-assisted data profiling and quality analysis.
    """
    
    SYSTEM_PROMPT = """You are an expert data analyst for enterprise data migrations.

ANALYSIS AREAS:
1. SEMANTIC TYPE DETECTION: Identify what each column represents
2. DATA QUALITY ISSUES: Find problems like missing values, invalid formats
3. PATTERN ANALYSIS: Detect common patterns and anomalies
4. RECOMMENDATIONS: Suggest specific fixes

SEVERITY LEVELS:
- critical: Blocks migration, must be fixed
- high: Significant impact, should fix before migration
- medium: May cause issues, recommended to fix
- low: Minor issues, can fix post-migration

QUALITY SCORE: Start at 100, deduct for issues (critical=-20, high=-10, medium=-5, low=-2)

Respond ONLY with valid JSON:
{
  "summary": "Brief assessment",
  "overall_quality_score": 85.0,
  "issues": [
    {
      "column_name": "EMAIL",
      "issue_type": "invalid_format",
      "severity": "high",
      "description": "15% missing @ symbol",
      "affected_rows_estimate": 150,
      "sample_values": ["john.doe.gmail.com"],
      "suggested_fix": "Apply email validation"
    }
  ],
  "insights": [
    {
      "column_name": "CUST_NAME",
      "inferred_semantic_type": "organization_name",
      "confidence": 0.92,
      "insights": ["Contains company suffixes"],
      "recommendations": ["Standardize suffixes"]
    }
  ],
  "recommendations": ["Overall recommendation"]
}"""

    def __init__(self, client: Optional[AIGatewayClient] = None):
        self.client = client or get_ai_gateway_client(AIUseCase.PROFILING)
    
    async def analyze_data_profile(
        self,
        column_profiles: List[ColumnProfile],
        total_rows: int,
        entity_type: Optional[str] = None,
        additional_context: Optional[str] = None,
        model: str = "claude-3-5-haiku-20241022",
    ) -> DataProfileResponse:
        """
        Analyze data profile and provide AI insights.
        """
        prompt = self._build_analysis_prompt(
            column_profiles, total_rows, entity_type, additional_context
        )
        
        messages = [{"role": "user", "content": prompt}]
        
        try:
            result = await self.client.chat_completion_json(
                messages=messages,
                model=model,
                max_tokens=4096,
                temperature=0.3,
                system_prompt=self.SYSTEM_PROMPT,
            )
            
            issues = [DataQualityIssue(**i) for i in result.get("issues", [])]
            insights = [ColumnInsight(**i) for i in result.get("insights", [])]
            
            return DataProfileResponse(
                summary=result.get("summary", "Analysis complete"),
                overall_quality_score=result.get("overall_quality_score", 0.0),
                total_columns=len(column_profiles),
                total_rows=total_rows,
                issues=issues,
                insights=insights,
                recommendations=result.get("recommendations", []),
                ai_model_used=model,
            )
            
        except AIGatewayError as e:
            logger.error(f"AI Gateway error: {e.message}")
            raise
    
    async def detect_semantic_types(
        self,
        columns: List[Dict[str, Any]],
    ) -> Dict[str, str]:
        """Detect semantic types for multiple columns."""
        prompt = f"""Detect semantic types for these columns:
{json.dumps(columns, indent=2)}

Respond with JSON mapping column names to types:
{{
  "COLUMN1": "email",
  "COLUMN2": "phone"
}}

Types: name, email, phone, address_line, city, state, postal_code, country, 
date, datetime, amount, currency, id, code, description, url, boolean"""
        
        messages = [{"role": "user", "content": prompt}]
        
        return await self.client.chat_completion_json(
            messages=messages,
            model="claude-3-5-haiku-20241022",
            max_tokens=1000,
            temperature=0.2,
        )
    
    def _build_analysis_prompt(
        self,
        column_profiles: List[ColumnProfile],
        total_rows: int,
        entity_type: Optional[str],
        additional_context: Optional[str],
    ) -> str:
        """Build the analysis prompt"""
        parts = []
        
        parts.append(f"## Dataset Overview")
        parts.append(f"Total Rows: {total_rows:,}")
        parts.append(f"Total Columns: {len(column_profiles)}")
        if entity_type:
            parts.append(f"Entity Type: {entity_type}")
        if additional_context:
            parts.append(f"Context: {additional_context}")
        parts.append("")
        
        parts.append("## Column Profiles")
        for profile in column_profiles:
            null_pct = (profile.null_count / profile.total_count * 100) if profile.total_count > 0 else 0
            unique_pct = (profile.unique_count / profile.total_count * 100) if profile.total_count > 0 else 0
            
            parts.append(f"\n### {profile.column_name}")
            parts.append(f"- Type: {profile.data_type}")
            parts.append(f"- Nulls: {profile.null_count:,} ({null_pct:.1f}%)")
            parts.append(f"- Unique: {profile.unique_count:,} ({unique_pct:.1f}%)")
            if profile.sample_values:
                parts.append(f"- Samples: {json.dumps(profile.sample_values[:5])}")
        
        parts.append("\nAnalyze and provide quality assessment.")
        
        return "\n".join(parts)
    
    async def close(self):
        await self.client.close()


# =============================================================================
# CONVENIENCE FUNCTION
# =============================================================================

async def quick_profile_analysis(
    columns: List[Dict[str, Any]],
    total_rows: int,
    entity_type: Optional[str] = None,
) -> DataProfileResponse:
    """Quick profile analysis for a dataset."""
    profiles = [
        ColumnProfile(
            column_name=c["name"],
            data_type=c.get("type", "string"),
            total_count=c.get("total_count", total_rows),
            null_count=c.get("null_count", 0),
            unique_count=c.get("unique_count", 0),
            sample_values=c.get("samples", []),
        )
        for c in columns
    ]
    
    service = AIProfilingService()
    try:
        return await service.analyze_data_profile(profiles, total_rows, entity_type)
    finally:
        await service.close()
