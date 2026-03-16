# Client Data DB Separation — Table Registry & Mapping Tables

## Status: Complete

## Overview
Move 5 table registry models (source_table_definitions, load_table_definitions, reference_table_definitions, source_to_load_mappings, field_mapping_details) from Platform DB to Client Data DB.

Governance tables (versions, approvals, tags) stay in Platform DB.
Cross-DB FK constraints are replaced with plain UUID columns + application-level validation.

## Tables Moving to Client Data DB
- `source_table_definitions`
- `load_table_definitions`
- `reference_table_definitions`
- `source_to_load_mappings`
- `field_mapping_details`

## Tables Staying in Platform DB (with cross-DB UUID references)
- `mapping_versions` (mapping_id → source_to_load_mappings.id)
- `mapping_approvals` (mapping_id → source_to_load_mappings.id)
- `mapping_tags` (mapping_id → source_to_load_mappings.id)
- `mapping_environment_deployments` (mapping_id → source_to_load_mappings.id)
- `mapping_changelogs` (mapping_id → source_to_load_mappings.id)
- `mapping_executions` (mapping_id, source_table_id, load_table_id)
- `ai_usage_logs` (mapping_id → source_to_load_mappings.id)

## Phase Checklist
- [x] Phase 0: Foundation (ClientDataBase + Alembic env)
- [ ] Phase 1: Model Layer (move 5 models to ClientDataBase)
- [ ] Phase 2: Database Migration (physical table movement)
- [ ] Phase 3: Service Layer (dual-session routing)
- [ ] Phase 4: API & Worker Layer (session injection)
- [ ] Phase 5: Cleanup & Testing
