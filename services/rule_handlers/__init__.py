"""
Rule Handlers Package
====================

All data cleaning rule handlers for DataForge AI.
196 handler types covering 324 rules across Address, Customer, Supplier,
Employee, Contact, Generic, Item Master, Opportunities, Projects,
AR Invoices, Assets, Sales Orders, Purchase Orders, AP Invoices,
Inventory, Cash & Bank, and GL / Chart of Accounts modules.

Author: DataForge AI
Date: 2026-02-20
"""

from .base import (
    RuleHandler,
    RuleExecutionResult,
    ValidationRuleHandler,
    TransformationRuleHandler,
    EnrichmentRuleHandler
)

from .entity_name_handlers import (
    EntityNamePreservationHandler,
    EntityNameCityRemovalHandler,
    TextNormalizationHandler
)

from .address_handlers import (
    AddressMultilineParserHandler,
    AddressComponentParserHandler,
    CountryCodeStandardizationHandler,
    AddressValidationHandler
)

from .misc_handlers import (
    PhoneStandardizationHandler,
    OSMGeocodingHandler,
    TextCaseConversionHandler,
    MissingFieldDetectionHandler,
    EmailNormalizationHandler
)

from .tax_handlers import (
    TaxIdNormalizationHandler,
    TaxIdValidationHandler,
)

from .numbering_handlers import (
    LegacyNumberPreservationHandler,
    OpcoCodeAssignmentHandler,
    FusionNumberingHandler,
    ConsolidatedKeyGenerationHandler,
    InvoiceNumberingHandler,
)

from .formatting_handlers import (
    DateNormalizationHandler,
    NumericNormalizationHandler,
    AmountNormalizationHandler,
)

from .text_handlers import (
    RegexReplacementHandler,
    FieldExtractionHandler,
    CrossReferenceExtractionHandler,
)

from .lookup_handlers import (
    LookupReplacementHandler,
    UomConversionValidationHandler,
    CrossReferenceAssignmentHandler,
    CrossOpcoAlignmentHandler,
    LookupMappingHandler,
    FieldPresenceValidationHandler,
)

from .linkage_handlers import (
    RecordLinkageHandler,
)

from .mapping_handlers import (
    CompletenessValidationHandler,
    ValueMappingHandler,
    AssignmentValidationHandler,
    PrimaryDesignationHandler,
    StructuralCompletenessHandler,
)

from .bank_handlers import (
    BankFieldSeparationHandler,
    BankValidationHandler,
)

from .dedup_handlers import (
    DuplicateDetectionHandler,
)

from .hierarchy_handlers import (
    HierarchyValidationHandler,
)

from .reference_handlers import (
    ReferenceValidationHandler,
)

from .financial_handlers import (
    CostNormalizationHandler,
    BalanceValidationHandler,
    LocationNormalizationHandler,
    AnomalyDetectionHandler,
)

from .order_handlers import (
    FulfilmentCompletenessHandler,
    PartyConsistencyCheckHandler,
    OrderRelationshipDetectionHandler,
    ReviewQueueRoutingHandler,
    CrossEntityValidationHandler,
    COASegmentMappingHandler,
    CreditMemoLinkageHandler,
)

from .inventory_handlers import (
    DualUomDerivationHandler,
    FieldComparisonHandler,
    StaleRecordDetectionHandler,
)

from .cash_handlers import (
    OpeningBalanceReconciliationHandler,
    DebitCreditNormalizationHandler,
    AuditTrailEnforcementHandler,
)

from .gl_handlers import (
    SegmentFormattingHandler,
    MappingCardinalityHandler,
)

from .ref_table_handlers import (
    RefTableLookupHandler,
    CrossTableLookupHandler,
)

from .global_ref_handlers import (
    GlobalRefExistsHandler,
    GlobalRefFormatHandler,
    GlobalRefCrosswalkHandler,
)

from .transformation_handlers import (
    FieldConcatenationHandler,
    FieldCalculationHandler,
)

__all__ = [
    # Base classes
    "RuleHandler",
    "RuleExecutionResult",
    "ValidationRuleHandler",
    "TransformationRuleHandler",
    "EnrichmentRuleHandler",

    # Entity name handlers
    "EntityNamePreservationHandler",
    "EntityNameCityRemovalHandler",
    "TextNormalizationHandler",

    # Address handlers
    "AddressMultilineParserHandler",
    "AddressComponentParserHandler",
    "CountryCodeStandardizationHandler",
    "AddressValidationHandler",

    # Misc handlers
    "PhoneStandardizationHandler",
    "OSMGeocodingHandler",
    "TextCaseConversionHandler",
    "MissingFieldDetectionHandler",
    "EmailNormalizationHandler",

    # Tax handlers
    "TaxIdNormalizationHandler",
    "TaxIdValidationHandler",

    # Numbering handlers
    "LegacyNumberPreservationHandler",
    "OpcoCodeAssignmentHandler",
    "FusionNumberingHandler",
    "ConsolidatedKeyGenerationHandler",
    "InvoiceNumberingHandler",

    # Formatting handlers
    "DateNormalizationHandler",
    "NumericNormalizationHandler",
    "AmountNormalizationHandler",

    # Text handlers
    "RegexReplacementHandler",
    "FieldExtractionHandler",
    "CrossReferenceExtractionHandler",

    # Lookup handlers
    "LookupReplacementHandler",
    "UomConversionValidationHandler",
    "CrossReferenceAssignmentHandler",
    "CrossOpcoAlignmentHandler",
    "LookupMappingHandler",
    "FieldPresenceValidationHandler",

    # Linkage handlers
    "RecordLinkageHandler",

    # Mapping handlers
    "CompletenessValidationHandler",
    "ValueMappingHandler",
    "AssignmentValidationHandler",
    "PrimaryDesignationHandler",
    "StructuralCompletenessHandler",

    # Bank handlers
    "BankFieldSeparationHandler",
    "BankValidationHandler",

    # Dedup handlers
    "DuplicateDetectionHandler",

    # Hierarchy handlers
    "HierarchyValidationHandler",

    # Reference handlers
    "ReferenceValidationHandler",

    # Financial / Asset handlers
    "CostNormalizationHandler",
    "BalanceValidationHandler",
    "LocationNormalizationHandler",
    "AnomalyDetectionHandler",

    # Order / Invoice handlers
    "FulfilmentCompletenessHandler",
    "PartyConsistencyCheckHandler",
    "OrderRelationshipDetectionHandler",
    "ReviewQueueRoutingHandler",
    "CrossEntityValidationHandler",
    "COASegmentMappingHandler",
    "CreditMemoLinkageHandler",

    # Inventory handlers
    "DualUomDerivationHandler",
    "FieldComparisonHandler",
    "StaleRecordDetectionHandler",

    # Cash & Bank handlers
    "OpeningBalanceReconciliationHandler",
    "DebitCreditNormalizationHandler",
    "AuditTrailEnforcementHandler",

    # GL / Chart of Accounts handlers
    "SegmentFormattingHandler",
    "MappingCardinalityHandler",

    # Reference table lookup handlers
    "RefTableLookupHandler",
    "CrossTableLookupHandler",

    # Global reference validation handlers
    "GlobalRefExistsHandler",
    "GlobalRefFormatHandler",
    "GlobalRefCrosswalkHandler",

    # Transformation handlers
    "FieldConcatenationHandler",
    "FieldCalculationHandler",
]


# Handler registry for dynamic lookup — 196 handler types
HANDLER_REGISTRY = {
    # ── Original 11 (Phase 0) ──────────────────────────────────
    "entity_name_preservation": EntityNamePreservationHandler,
    "entity_name_city_removal": EntityNameCityRemovalHandler,
    "text_normalization": TextNormalizationHandler,
    "address_multiline_parser": AddressMultilineParserHandler,
    "address_component_parser": AddressComponentParserHandler,
    "country_code_standardization": CountryCodeStandardizationHandler,
    "address_validation": AddressValidationHandler,
    "phone_standardization": PhoneStandardizationHandler,
    "osm_geocoding": OSMGeocodingHandler,
    "text_case_conversion": TextCaseConversionHandler,
    "email_normalization": EmailNormalizationHandler,
    "missing_field_detection": MissingFieldDetectionHandler,

    # ── Phase 2A: Simple handlers ──────────────────────────────
    "tax_id_normalization": TaxIdNormalizationHandler,
    "tax_id_validation": TaxIdValidationHandler,
    "legacy_number_preservation": LegacyNumberPreservationHandler,
    "opco_code_assignment": OpcoCodeAssignmentHandler,
    "date_normalization": DateNormalizationHandler,
    "numeric_normalization": NumericNormalizationHandler,
    "completeness_validation": CompletenessValidationHandler,

    # ── Phase 2B: Medium handlers ──────────────────────────────
    "fusion_numbering": FusionNumberingHandler,
    "consolidated_key_generation": ConsolidatedKeyGenerationHandler,
    "bank_field_separation": BankFieldSeparationHandler,
    "bank_validation": BankValidationHandler,
    "value_mapping": ValueMappingHandler,
    "assignment_validation": AssignmentValidationHandler,
    "primary_designation": PrimaryDesignationHandler,

    # ── Phase 2C: Complex handlers (batch-capable) ─────────────
    "duplicate_detection": DuplicateDetectionHandler,
    "hierarchy_validation": HierarchyValidationHandler,
    "reference_validation": ReferenceValidationHandler,

    # ── Phase 3A: Item Master handlers ───────────────────────
    "regex_replacement": RegexReplacementHandler,
    "lookup_replacement": LookupReplacementHandler,
    "uom_conversion_validation": UomConversionValidationHandler,
    "cross_reference_assignment": CrossReferenceAssignmentHandler,
    "cross_opco_alignment": CrossOpcoAlignmentHandler,

    # ── Phase 3B: Opportunities handlers ─────────────────────
    "lookup_mapping": LookupMappingHandler,
    "field_presence_validation": FieldPresenceValidationHandler,
    "amount_normalization": AmountNormalizationHandler,
    "record_linkage": RecordLinkageHandler,
    "field_extraction": FieldExtractionHandler,

    # ── Phase 4: New handler types ───────────────────────────
    "invoice_numbering": InvoiceNumberingHandler,
    "structural_completeness": StructuralCompletenessHandler,
    "cost_normalization": CostNormalizationHandler,
    "balance_validation": BalanceValidationHandler,
    "location_normalization": LocationNormalizationHandler,
    "anomaly_detection": AnomalyDetectionHandler,
    "cross_reference_extraction": CrossReferenceExtractionHandler,

    # ── Aliases (Phase 3) ────────────────────────────────────
    "completeness_check": CompletenessValidationHandler,

    # ── Aliases (Phase 4: Projects) ──────────────────────────
    "reference_linkage": RecordLinkageHandler,
    "reference_code_standardization": LookupReplacementHandler,
    "code_mapping": LookupMappingHandler,
    "cross_entity_linkage": RecordLinkageHandler,
    "cross_reference_recording": CrossReferenceAssignmentHandler,

    # ── Aliases (Phase 4: AR Invoices) ───────────────────────
    "reference_resolution": RecordLinkageHandler,
    "uom_normalization": LookupReplacementHandler,
    "currency_normalization": LookupMappingHandler,
    "payment_terms_normalization": LookupMappingHandler,

    # ── Aliases (Phase 4: Assets) ────────────────────────────
    "entity_reference_matching": RecordLinkageHandler,

    # ── Phase 5: Order / Invoice handler types ─────────────
    "fulfilment_completeness_check": FulfilmentCompletenessHandler,
    "party_consistency_check": PartyConsistencyCheckHandler,
    "order_relationship_detection": OrderRelationshipDetectionHandler,
    "review_queue_routing": ReviewQueueRoutingHandler,
    "cross_entity_validation": CrossEntityValidationHandler,
    "coa_segment_mapping": COASegmentMappingHandler,
    "credit_memo_linkage": CreditMemoLinkageHandler,

    # ── Aliases (Phase 5: Sales Orders) ────────────────────
    "cross_reference_resolution": RecordLinkageHandler,
    "item_code_mapping": RecordLinkageHandler,
    "uom_standardization": LookupReplacementHandler,
    "financial_normalization": AmountNormalizationHandler,
    "status_mapping": LookupMappingHandler,
    "address_site_resolution": RecordLinkageHandler,
    "address_completeness_validation": AddressValidationHandler,

    # ── Aliases (Phase 5: Purchase Orders) ─────────────────
    "address_component_validation": AddressValidationHandler,
    "mandatory_field_validation": FieldPresenceValidationHandler,
    "quantity_uom_normalization": LookupReplacementHandler,
    "price_currency_normalization": AmountNormalizationHandler,
    "relationship_extraction": OrderRelationshipDetectionHandler,
    "workflow_routing": ReviewQueueRoutingHandler,

    # ── Aliases (Phase 5: AP Invoices) ─────────────────────
    "text_cleanup": TextNormalizationHandler,
    "supplier_linkage": RecordLinkageHandler,
    "opco_bu_extraction": FieldExtractionHandler,
    "currency_code_standardization": LookupReplacementHandler,
    "line_category_mapping": LookupMappingHandler,
    "cross_reference_validation": ReferenceValidationHandler,
    "po_receipt_linkage": RecordLinkageHandler,
    "project_task_linkage": RecordLinkageHandler,
    "review_routing": ReviewQueueRoutingHandler,

    # ── Phase 6: Inventory handler types ─────────────────────
    "dual_uom_derivation": DualUomDerivationHandler,
    "field_comparison": FieldComparisonHandler,
    "stale_record_detection": StaleRecordDetectionHandler,

    # ── Phase 6: Cash & Bank handler types ───────────────────
    "opening_balance_reconciliation": OpeningBalanceReconciliationHandler,
    "debit_credit_normalization": DebitCreditNormalizationHandler,
    "audit_trail_enforcement": AuditTrailEnforcementHandler,

    # ── Aliases (Phase 6: Inventory) ─────────────────────────
    "item_master_alignment": RecordLinkageHandler,
    "org_standardization": LookupReplacementHandler,
    "opco_extraction": FieldExtractionHandler,
    "quantity_anomaly_check": AnomalyDetectionHandler,
    "subinventory_normalization": LookupReplacementHandler,
    "locator_structure_parser": COASegmentMappingHandler,
    "location_completeness_check": FieldPresenceValidationHandler,
    "lot_extraction": CrossReferenceExtractionHandler,
    "serial_normalization": RegexReplacementHandler,
    "date_standardization": DateNormalizationHandler,
    "cost_currency_uom_alignment": AmountNormalizationHandler,
    "valuation_reconciliation": BalanceValidationHandler,
    "cost_completeness_check": AnomalyDetectionHandler,
    "reservation_classification": LookupMappingHandler,
    "in_transit_detection": FieldExtractionHandler,
    "over_reservation_check": FieldComparisonHandler,
    "duplicate_on_hand_detection": DuplicateDetectionHandler,
    "obsolete_stock_detection": StaleRecordDetectionHandler,
    "item_status_alignment": RecordLinkageHandler,

    # ── Aliases (Phase 6: Cash & Bank) ───────────────────────
    "bank_account_standardization": RegexReplacementHandler,
    "bank_account_name_normalization": TextNormalizationHandler,
    "bank_account_mapping": LookupMappingHandler,
    "unreconciled_item_classification": LookupMappingHandler,
    "petty_cash_verification": FieldComparisonHandler,
    "payment_reference_normalization": RegexReplacementHandler,
    "payment_method_normalization": LookupReplacementHandler,
    "date_normalization_and_validation": DateNormalizationHandler,
    "bank_statement_description_cleaning": TextNormalizationHandler,
    "bank_statement_line_tagging": RecordLinkageHandler,
    "void_instrument_handling": LookupMappingHandler,
    "high_risk_transaction_detection": AnomalyDetectionHandler,

    # ── Phase 7A: GL-COA (Segments + Account Types + CVR) ──────
    "segment_formatting": SegmentFormattingHandler,

    # Aliases to SegmentFormattingHandler
    "segment_whitespace_cleanup": SegmentFormattingHandler,
    "segment_uppercase": SegmentFormattingHandler,
    "segment_symbol_cleanup": SegmentFormattingHandler,
    "segment_dash_normalization": SegmentFormattingHandler,
    "segment_length_enforcement": SegmentFormattingHandler,

    # Aliases to existing handlers (GL-COA)
    "value_set_validation": ReferenceValidationHandler,
    "numeric_segment_validation": RegexReplacementHandler,
    "account_type_assignment": LookupMappingHandler,
    "account_name_standardization": TextNormalizationHandler,
    "ambiguous_account_detection": AnomalyDetectionHandler,
    "formal_account_type_assignment": LookupMappingHandler,
    "account_type_validation": ReferenceValidationHandler,
    "cross_opco_account_type_consistency": CrossOpcoAlignmentHandler,
    "ambiguous_account_flagging": AnomalyDetectionHandler,
    "temp_account_replacement": LookupReplacementHandler,
    "cvr_validation": ReferenceValidationHandler,
    "cvr_exception_approval": FieldPresenceValidationHandler,
    "cvr_cross_opco_standardization": CrossOpcoAlignmentHandler,
    "cvr_conflict_detection": AnomalyDetectionHandler,
    "cvr_overlap_resolution": AnomalyDetectionHandler,
    "cvr_harmonization": AnomalyDetectionHandler,

    # ── Phase 7B: GL-BAL + GL-LDG + GL-MAP ─────────────────────
    "mapping_cardinality": MappingCardinalityHandler,

    # Aliases to MappingCardinalityHandler
    "mapping_cardinality_check": MappingCardinalityHandler,
    "one_to_many_mapping_control": MappingCardinalityHandler,
    "many_to_many_block": MappingCardinalityHandler,

    # Aliases to existing handlers (GL-BAL)
    "gl_subledger_reconciliation": BalanceValidationHandler,
    "materiality_threshold_check": AnomalyDetectionHandler,
    "suspense_reconciliation": AnomalyDetectionHandler,
    "currency_conversion": AmountNormalizationHandler,
    "period_name_standardization": DateNormalizationHandler,
    "period_status_validation": FieldPresenceValidationHandler,
    "suspense_elimination": AnomalyDetectionHandler,
    "offset_account_replacement": LookupReplacementHandler,
    "segment_balance_validation": BalanceValidationHandler,

    # Aliases to existing handlers (GL-LDG)
    "ledger_currency_validation": FieldPresenceValidationHandler,
    "multi_currency_conversion": AmountNormalizationHandler,
    "fx_rate_source_validation": FieldPresenceValidationHandler,
    "calendar_alignment": DateNormalizationHandler,
    "period_open_validation": FieldPresenceValidationHandler,
    "fiscal_calendar_conversion": DateNormalizationHandler,
    "accounting_method_validation": FieldPresenceValidationHandler,
    "ledger_property_validation": FieldPresenceValidationHandler,

    # Aliases to existing handlers (GL-MAP)
    "legacy_to_fusion_mapping": LookupMappingHandler,
    "mapping_history_log": AuditTrailEnforcementHandler,
    "mapping_diff_report": FieldPresenceValidationHandler,
    "mapping_exception_documentation": FieldPresenceValidationHandler,
    "description_title_case": TextCaseConversionHandler,
    "opco_abbreviation_removal": RegexReplacementHandler,
    "description_length_enforcement": TextNormalizationHandler,

    # ── Phase 7C: GL-RPT + GL-AUD ──────────────────────────────
    # GL-AUD-001 (audit_trail_enforcement) already registered in Phase 6

    # Aliases to existing handlers (GL-RPT)
    "reporting_hierarchy_assignment": LookupMappingHandler,
    "reporting_category_check": FieldPresenceValidationHandler,
    "hierarchy_alignment": CrossOpcoAlignmentHandler,
    "parent_child_completeness": HierarchyValidationHandler,
    "orphan_account_detection": HierarchyValidationHandler,
    "hierarchy_sequence_normalization": TextNormalizationHandler,

    # Aliases to existing handlers (GL-AUD)
    "reject_reason_enforcement": FieldPresenceValidationHandler,
    "source_value_preservation": AuditTrailEnforcementHandler,
    "balance_pattern_anomaly": AnomalyDetectionHandler,
    "overused_account_detection": AnomalyDetectionHandler,
    "cross_segment_consistency": AnomalyDetectionHandler,
    "corporate_policy_validation": FieldPresenceValidationHandler,
    "reconciliation_completeness_check": FieldPresenceValidationHandler,
    "consolidation_impact_review": FieldPresenceValidationHandler,
    "detailed_change_audit": AuditTrailEnforcementHandler,
    "rejection_documentation": FieldPresenceValidationHandler,
    "source_row_preservation": AuditTrailEnforcementHandler,
    "opco_level_audit": AuditTrailEnforcementHandler,
    "lineage_id_assignment": ConsolidatedKeyGenerationHandler,
    "source_metadata_preservation": FieldPresenceValidationHandler,
    "mapping_logic_tracking": FieldPresenceValidationHandler,
    "corporate_finance_policy_check": FieldPresenceValidationHandler,
    "conversion_reconciliation_gate": FieldPresenceValidationHandler,
    "opco_approval_gate": FieldPresenceValidationHandler,

    # ── Transformation stage handlers (TransformationsPage) ──────
    "ref_table_lookup": RefTableLookupHandler,
    "cross_table_lookup": CrossTableLookupHandler,
    "field_concatenation": FieldConcatenationHandler,
    "field_calculation": FieldCalculationHandler,

    # ── Global Reference Validation handlers (Phase 5) ──────────
    "global_ref_exists": GlobalRefExistsHandler,
    "global_ref_format": GlobalRefFormatHandler,
    "global_ref_crosswalk": GlobalRefCrosswalkHandler,

    # Aliases (Phase 5: Validation)
    "exists_in_ref": GlobalRefExistsHandler,
    "format_validation": GlobalRefFormatHandler,
    "crosswalk_validation": GlobalRefCrosswalkHandler,
    "country_code_validation": GlobalRefExistsHandler,
    "currency_code_validation": GlobalRefExistsHandler,
    "language_code_validation": GlobalRefExistsHandler,
    "postal_code_format": GlobalRefFormatHandler,
    "tax_id_format": GlobalRefFormatHandler,
    "phone_format_validation": GlobalRefFormatHandler,
}


def get_handler_for_rule_type(rule_type: str) -> RuleHandler:
    """
    Get handler instance for a given rule type

    Args:
        rule_type: Rule type from rule_definition['type']

    Returns:
        Handler instance

    Raises:
        KeyError: If rule type not found in registry
    """
    if rule_type not in HANDLER_REGISTRY:
        raise KeyError(f"No handler found for rule type: {rule_type}")

    handler_class = HANDLER_REGISTRY[rule_type]
    return handler_class()
