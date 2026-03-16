"""
Mapping Context Builder

Builds rich prompt context for AI mapping suggestions by pulling from:
- Source table schema (Client Data DB)
- Load table schema (Client Data DB)
- Reference tables (Client Data DB)
- Existing field mappings (Client Data DB)
- Active mapping rules (Platform DB)
- Oracle Fusion module domain hints (built-in)

Location: services/mapping_context_builder.py
"""
import logging
from typing import Dict, List, Any, Optional
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.models.table_registry_clientdata_models import (
    SourceTableDefinition,
    LoadTableDefinition,
    ReferenceTableDefinition,
    SourceToLoadMapping,
    FieldMappingDetail,
)
from src.models.rule_model import Rule
from src.models.rule_category_model import RuleCategory

logger = logging.getLogger(__name__)


# =============================================================================
# CONTEXT MODEL
# =============================================================================

class MappingContext(BaseModel):
    """Rich context object for AI mapping prompt."""
    mapping_id: UUID
    mapping_name: str
    entity_type_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None

    source_table_name: str = ""
    source_columns: List[Dict[str, Any]] = []
    source_sample_data: Optional[Dict[str, Any]] = None

    target_table_name: str = ""
    target_columns: List[Dict[str, Any]] = []
    target_required_fields: List[str] = []

    reference_tables: List[Dict[str, Any]] = []

    existing_mappings: List[Dict[str, str]] = []
    unmapped_target_fields: List[str] = []

    applicable_rules: List[Dict[str, str]] = []

    fusion_hints: List[str] = []


# =============================================================================
# ORACLE FUSION DOMAIN HINTS
# =============================================================================

FUSION_MODULE_HINTS: Dict[str, List[str]] = {
    "AP": [
        "Supplier fields: SupplierNumber, SupplierName, SupplierType, SupplierSite",
        "Address fields use: AddressLine1-4, City, State, PostalCode, Country",
        "Payment terms: PaymentTerms, PaymentMethod, PaymentPriority",
        "Tax: TaxRegistrationNumber, TaxPayerId, WithholdingTaxGroup",
        "Bank: BankAccountNumber, BankName, BranchName, IBAN, SwiftCode",
    ],
    "AR": [
        "Customer/Party fields: PartyName, PartyNumber, PartyType, AccountNumber",
        "Contact: ContactName, EmailAddress, PhoneNumber, PhoneAreaCode",
        "Address fields use: AddressLine1-4, City, State, PostalCode, Country",
        "Bill-To and Ship-To are separate address contexts",
        "Payment: PaymentTerms, CollectorName, CreditLimit",
    ],
    "GL": [
        "Chart of Accounts segments: Company, Department, Account, CostCenter, Intercompany, Future",
        "Ledger: LedgerName, LedgerDescription, ChartOfAccountsName",
        "Period: AccountingPeriod, PeriodName, PeriodYear, PeriodNumber",
        "Balance: EnteredAmount, AccountedAmount, EnteredCurrencyCode",
        "Journal: JournalBatchName, JournalName, JournalDescription, Category",
    ],
    "PO": [
        "Purchase Order: PoNumber, PoHeaderId, OrderType, BuyerName",
        "Line: LineNumber, ItemNumber, ItemDescription, Quantity, UnitPrice, UOM",
        "Supplier references: SupplierNumber, SupplierSite",
        "Ship-To: ShipToLocation, ShipToOrganization, NeedByDate, PromisedDate",
        "Distribution: ChargeAccount (concatenated COA segments)",
    ],
    "HCM": [
        "Person: PersonNumber, FirstName, LastName, DateOfBirth, NationalId",
        "Employment: HireDate, TerminationDate, WorkerType, AssignmentStatus",
        "Organization: BusinessUnit, Department, Location, Job, Position, Grade",
        "Compensation: Salary, SalaryBasis, AnnualizedSalary, PayrollName",
        "Manager: ManagerPersonNumber, ManagerAssignmentNumber",
    ],
    "FA": [
        "Asset: AssetNumber, AssetDescription, AssetType, AssetCategorySegments",
        "Book: BookTypeCode, DatePlacedInService, DepreciationMethod, LifeInMonths",
        "Financial: OriginalCost, CurrentCost, AccumulatedDepreciation, NetBookValue",
        "Assignment: EmployeeNumber, LocationId, ExpenseAccount",
    ],
    "INV": [
        "Item: ItemNumber, ItemDescription, PrimaryUOM, ItemType, ItemStatus",
        "Organization: OrganizationCode, SubinventoryCode, LocatorName",
        "Lot/Serial: LotNumber, LotExpirationDate, SerialNumber",
        "Transaction: TransactionType, TransactionQuantity, TransactionUOM",
    ],
}


# =============================================================================
# SERVICE
# =============================================================================

class MappingContextBuilder:
    """
    Builds rich context for AI mapping suggestions.

    Dual-DB aware: reads from both Client Data DB and Platform DB.
    """

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db                    # Platform DB
        self.clientdata_db = clientdata_db  # Client Data DB

    def build_context(self, mapping_id: UUID) -> MappingContext:
        """
        Build complete mapping context from all available sources.

        Args:
            mapping_id: UUID of SourceToLoadMapping in Client Data DB

        Returns:
            MappingContext with all available information
        """
        # 1. Load the mapping
        mapping = self.clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id
        ).first()

        if not mapping:
            raise ValueError(f"Mapping {mapping_id} not found in Client Data DB")

        ctx = MappingContext(
            mapping_id=mapping_id,
            mapping_name=mapping.mapping_name,
            entity_type_id=mapping.entity_type_id,
            erp_module_id=mapping.erp_module_id,
        )

        # 2. Source table schema
        self._load_source_schema(ctx, mapping.source_table_id)

        # 3. Target table schema
        self._load_target_schema(ctx, mapping.load_table_id)

        # 4. Reference tables
        self._load_reference_tables(ctx, mapping.load_table_id)

        # 5. Existing field mappings
        self._load_existing_mappings(ctx, mapping_id)

        # 6. Applicable mapping rules
        self._load_applicable_rules(ctx)

        # 7. Oracle Fusion domain hints
        self._load_fusion_hints(ctx)

        logger.info(
            f"Context built for mapping {mapping_id}: "
            f"{len(ctx.source_columns)} source cols, "
            f"{len(ctx.target_columns)} target cols, "
            f"{len(ctx.existing_mappings)} already mapped, "
            f"{len(ctx.unmapped_target_fields)} unmapped targets"
        )
        return ctx

    def _load_source_schema(self, ctx: MappingContext, source_table_id: UUID) -> None:
        """Load source table column definitions."""
        source = self.clientdata_db.query(SourceTableDefinition).filter(
            SourceTableDefinition.id == source_table_id
        ).first()

        if not source:
            return

        ctx.source_table_name = source.table_name
        ctx.source_columns = source.column_definitions or []
        if source.sample_data:
            ctx.source_sample_data = source.sample_data

    def _load_target_schema(self, ctx: MappingContext, load_table_id: UUID) -> None:
        """Load target (Oracle Fusion) table column definitions."""
        load = self.clientdata_db.query(LoadTableDefinition).filter(
            LoadTableDefinition.id == load_table_id
        ).first()

        if not load:
            return

        ctx.target_table_name = load.table_name
        ctx.target_columns = load.column_definitions or []

        # Extract required fields
        if load.required_fields:
            ctx.target_required_fields = (
                load.required_fields
                if isinstance(load.required_fields, list)
                else list(load.required_fields)
            )

    def _load_reference_tables(self, ctx: MappingContext, load_table_id: UUID) -> None:
        """Load available reference tables."""
        refs = self.clientdata_db.query(ReferenceTableDefinition).filter(
            ReferenceTableDefinition.is_active == True  # noqa: E712
        ).all()

        for ref in refs:
            ctx.reference_tables.append({
                "id": str(ref.id),
                "table_name": ref.table_name,
                "display_name": getattr(ref, "display_name", ref.table_name),
                "column_count": len(ref.column_definitions) if ref.column_definitions else 0,
                "columns": (
                    [c.get("name", c.get("column_name", ""))
                     for c in ref.column_definitions[:10]]
                    if ref.column_definitions else []
                ),
            })

    def _load_existing_mappings(self, ctx: MappingContext, mapping_id: UUID) -> None:
        """Load already-mapped fields to exclude from suggestions."""
        details = self.clientdata_db.query(FieldMappingDetail).filter(
            FieldMappingDetail.table_mapping_id == mapping_id,
            FieldMappingDetail.is_mapped == True,  # noqa: E712
        ).all()

        mapped_targets = set()
        for d in details:
            ctx.existing_mappings.append({
                "target_field": d.target_field_name,
                "source_field": d.source_field_name or "(complex)",
                "mapping_type": d.mapping_type,
            })
            mapped_targets.add(d.target_field_name)

        # Calculate unmapped target fields
        all_targets = set()
        for col in ctx.target_columns:
            name = col.get("name") or col.get("column_name", "")
            if name:
                all_targets.add(name)

        ctx.unmapped_target_fields = sorted(all_targets - mapped_targets)

    def _load_applicable_rules(self, ctx: MappingContext) -> None:
        """Load active mapping rules relevant to the entity type."""
        query = self.db.query(Rule).join(
            RuleCategory, Rule.category_id == RuleCategory.id
        ).filter(
            RuleCategory.module == "MAPPING",
            Rule.status == "ACTIVE",
        )

        # Filter by entity type if available
        if ctx.entity_type_id:
            query = query.filter(
                Rule.applicable_entity_types.contains([str(ctx.entity_type_id)])
            )

        rules = query.limit(20).all()

        for rule in rules:
            ctx.applicable_rules.append({
                "rule_code": rule.rule_code,
                "rule_name": rule.rule_name,
                "rule_type": rule.rule_type,
            })

    def _load_fusion_hints(self, ctx: MappingContext) -> None:
        """Load Oracle Fusion domain hints based on module."""
        if not ctx.erp_module_id:
            return

        # Try to get module code from the target table name pattern
        table_upper = ctx.target_table_name.upper()

        for module_code, hints in FUSION_MODULE_HINTS.items():
            if module_code in table_upper:
                ctx.fusion_hints = hints
                return

        # Fallback: provide generic Fusion hints
        ctx.fusion_hints = [
            "Oracle Fusion uses CamelCase field names (e.g., SupplierName, AddressLine1)",
            "Required fields must not be NULL — check target_required_fields",
            "Date fields typically use YYYY-MM-DD format",
        ]

    def build_prompt(self, ctx: MappingContext) -> str:
        """
        Build an AI prompt string from the context.

        Used by AIMappingService to generate the user message.
        """
        parts = []

        parts.append(f"## Mapping: {ctx.mapping_name}")
        parts.append(f"Source table: {ctx.source_table_name}")
        parts.append(f"Target table: {ctx.target_table_name}")
        parts.append("")

        # Source columns
        parts.append("## Source Schema:")
        for col in ctx.source_columns:
            name = col.get("name") or col.get("column_name", "?")
            dtype = col.get("type") or col.get("data_type", "TEXT")
            sample = col.get("sample", "")
            line = f"- {name} ({dtype})"
            if sample:
                line += f' sample="{sample}"'
            parts.append(line)

        parts.append("")

        # Target columns (unmapped only)
        parts.append("## Target Schema (Oracle Fusion) — UNMAPPED fields only:")
        for col in ctx.target_columns:
            name = col.get("name") or col.get("column_name", "?")
            if name not in ctx.unmapped_target_fields:
                continue
            dtype = col.get("type") or col.get("data_type", "VARCHAR2")
            required = "REQUIRED" if name in ctx.target_required_fields else "optional"
            parts.append(f"- {name} ({dtype}, {required})")

        parts.append("")

        # Already mapped (for context)
        if ctx.existing_mappings:
            parts.append("## Already Mapped (do NOT re-suggest):")
            for m in ctx.existing_mappings[:15]:
                parts.append(
                    f"- {m['source_field']} → {m['target_field']} ({m['mapping_type']})"
                )
            parts.append("")

        # Reference tables
        if ctx.reference_tables:
            parts.append("## Available Reference Tables:")
            for ref in ctx.reference_tables[:10]:
                cols_str = ", ".join(ref["columns"][:5])
                parts.append(f"- {ref['table_name']} (columns: {cols_str})")
            parts.append("")

        # Fusion hints
        if ctx.fusion_hints:
            parts.append("## Oracle Fusion Module Hints:")
            for hint in ctx.fusion_hints:
                parts.append(f"- {hint}")
            parts.append("")

        parts.append("Suggest mappings for the unmapped target fields.")
        return "\n".join(parts)
