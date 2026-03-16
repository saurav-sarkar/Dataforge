"""
Oracle Resource Classifier

Classifies discovered Oracle Fusion REST/SOAP resources into DataForge entity types.
Uses pattern matching against known API paths and naming conventions.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from dataclasses import dataclass


@dataclass
class ClassificationResult:
    """Result of classifying an Oracle resource."""
    entity_code: str
    entity_name: str
    module_code: str
    domain: str
    category: str
    level: int  # 1 = parent, 2 = child
    parent_resource: Optional[str] = None
    confidence: float = 0.0


class OracleResourceClassifier:
    """
    Classifies Oracle Fusion REST/SOAP resources into entity types.

    Strategy:
    1. Parse the URL to extract API family (fscmRestApi, hcmRestApi, etc.)
    2. Extract the resource name from the URL path
    3. Match against known patterns from classification rules
    4. Generate entity_code, module_code, domain, category
    5. Detect parent-child relationships via /child/ segments
    """

    def __init__(self, rules_path: Optional[str] = None):
        if rules_path is None:
            rules_path = str(
                Path(__file__).resolve().parent.parent
                / "migrations" / "seed_data" / "discovery_classification_rules.json"
            )
        with open(rules_path, "r") as f:
            self._rules = json.load(f)

        self._domain_patterns = self._rules.get("domain_patterns", {})
        self._child_indicators = self._rules.get("child_resource_indicators", [])
        self._prefix_map = self._rules.get("entity_code_prefix_map", {})
        self._name_overrides = self._rules.get("resource_name_overrides", {})

    def classify_resource(
        self, resource_url: str, resource_name: Optional[str] = None
    ) -> ClassificationResult:
        """
        Classify a single Oracle resource URL.

        Args:
            resource_url: Full or partial URL (e.g. /fscmRestApi/resources/11.../invoices)
            resource_name: Override resource name if already extracted

        Returns:
            ClassificationResult with entity code, module, domain, etc.
        """
        # 1. Determine API family
        api_family = self._extract_api_family(resource_url)
        family_rules = self._domain_patterns.get(api_family, {})
        module_hints = family_rules.get("module_hints", {})
        default_domain = family_rules.get("default_domain", "UNKNOWN")

        # 2. Extract resource name from URL
        if resource_name is None:
            resource_name = self._extract_resource_name(resource_url)

        # 3. Detect parent-child
        is_child, parent_resource = self._detect_child(resource_url)
        level = 2 if is_child else 1

        # 4. Look up in hints
        hint = module_hints.get(resource_name, {})
        module_code = hint.get("module", default_domain)
        domain = hint.get("domain", default_domain)
        category = hint.get("category", "General")
        confidence = 0.9 if hint else 0.5

        # 5. Generate entity code + name
        entity_code = self.generate_entity_code(resource_name, module_code, is_child, parent_resource)
        entity_name = self._generate_entity_name(resource_name, is_child)

        return ClassificationResult(
            entity_code=entity_code,
            entity_name=entity_name,
            module_code=module_code,
            domain=domain,
            category=category,
            level=level,
            parent_resource=parent_resource,
            confidence=confidence,
        )

    def generate_entity_code(
        self,
        resource_name: str,
        module_code: str,
        is_child: bool = False,
        parent_resource: Optional[str] = None,
    ) -> str:
        """Generate a DataForge entity_code from a resource name."""
        prefix = self._prefix_map.get(module_code, f"{module_code}_")

        # Check overrides first
        override = self._name_overrides.get(resource_name)
        if override:
            base = override
        else:
            base = self._camel_to_snake(resource_name).upper()
            base = self._singularize(base)

        if is_child and parent_resource:
            parent_override = self._name_overrides.get(parent_resource)
            parent_base = parent_override if parent_override else self._camel_to_snake(parent_resource).upper()
            parent_base = self._singularize(parent_base)
            return f"{prefix}{parent_base}_{base}"

        return f"{prefix}{base}"

    def classify_batch(
        self, resources: List[Dict[str, str]]
    ) -> List[ClassificationResult]:
        """Classify a batch of resources."""
        return [
            self.classify_resource(
                r.get("url", ""),
                r.get("name"),
            )
            for r in resources
        ]

    # ──────────────────────────────────────────────────────────
    # Private helpers
    # ──────────────────────────────────────────────────────────

    def _extract_api_family(self, url: str) -> str:
        """Extract API family from URL (fscmRestApi, hcmRestApi, etc.)."""
        for family in self._domain_patterns:
            if family in url:
                return family
        return "fscmRestApi"  # default

    def _extract_resource_name(self, url: str) -> str:
        """
        Extract the primary resource name from a REST URL.
        E.g. /fscmRestApi/resources/11.../invoices → invoices
             /fscmRestApi/resources/11.../invoices/{id}/child/lines → lines
        """
        # Strip query params
        url = url.split("?")[0].rstrip("/")
        parts = url.split("/")

        # Walk backwards to find the meaningful segment
        for i in range(len(parts) - 1, -1, -1):
            segment = parts[i]
            # Skip path parameters like {InvoiceId}
            if segment.startswith("{") and segment.endswith("}"):
                continue
            # Skip 'child', 'describe', version strings
            if segment in ("child", "describe", "resources"):
                continue
            if re.match(r"^\d+\.\d+", segment):  # version like 11.13.18.05
                continue
            if segment:
                return segment

        return url.split("/")[-1]

    def _detect_child(self, url: str) -> Tuple[bool, Optional[str]]:
        """Detect if URL represents a child resource; return (is_child, parent_resource)."""
        if "/child/" not in url:
            return False, None

        # Split at /child/ — left side has the parent
        parts = url.split("/child/")
        if len(parts) < 2:
            return False, None

        parent_url = parts[0]
        parent_name = self._extract_resource_name(parent_url)
        return True, parent_name

    @staticmethod
    def _camel_to_snake(name: str) -> str:
        """Convert camelCase or PascalCase to SNAKE_CASE."""
        s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1)

    @staticmethod
    def _singularize(name: str) -> str:
        """Naive English singularization for resource names."""
        upper = name.upper()
        if upper.endswith("IES"):
            return upper[:-3] + "Y"
        if upper.endswith("SES"):
            return upper[:-2]
        if upper.endswith("S") and not upper.endswith("SS"):
            return upper[:-1]
        return upper

    def _generate_entity_name(self, resource_name: str, is_child: bool) -> str:
        """Generate a human-readable entity name."""
        # CamelCase → spaced words
        name = re.sub(r"(.)([A-Z][a-z]+)", r"\1 \2", resource_name)
        name = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
        name = name.title()
        # Singularize
        if name.endswith("s") and not name.endswith("ss"):
            name = name[:-1]
        return name

    def _match_pattern(self, resource_name: str, patterns: Dict) -> Optional[Dict]:
        """Match resource name against pattern dictionary."""
        # Exact match
        if resource_name in patterns:
            return patterns[resource_name]
        # Case-insensitive
        lower = resource_name.lower()
        for key, val in patterns.items():
            if key.lower() == lower:
                return val
        return None
