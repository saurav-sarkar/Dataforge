## Repository Structure

Generated: 2026-02-09 11:17:25

```text
df-DASM
|-- api
|   |-- dependencies
|   |   |-- __init__.py
|   |   +-- auth.py
|   |-- v1
|   |   |-- endpoints
|   |   |   |-- __init__.py
|   |   |   |-- ai_admin.py
|   |   |   |-- ai_services.py
|   |   |   |-- batches.py
|   |   |   |-- data_cleaning.py
|   |   |   |-- dataset_versions.py
|   |   |   |-- datasets.py
|   |   |   |-- decisions.py
|   |   |   |-- deployment_environments.py
|   |   |   |-- entity_types.py
|   |   |   |-- erp_modules.py
|   |   |   |-- erp_systems.py
|   |   |   |-- files.py
|   |   |   |-- governance_dashboard.py
|   |   |   |-- governance_filters.py
|   |   |   |-- governance_labels.py
|   |   |   |-- governance_links.py
|   |   |   |-- issues.py
|   |   |   |-- load_methods.py
|   |   |   |-- mapping_approvals.py
|   |   |   |-- mapping_deployments.py
|   |   |   |-- mapping_execution.py
|   |   |   |-- mapping_tags.py
|   |   |   |-- mapping_versions.py
|   |   |   |-- notifications.py
|   |   |   |-- operating_companies.py
|   |   |   |-- oracle_configs.py
|   |   |   |-- oracle_discovery.py
|   |   |   |-- oracle_fusion_endpoints.py
|   |   |   |-- oracle_loads.py
|   |   |   |-- oracle_payloads.py
|   |   |   |-- oracle_templates.py
|   |   |   |-- osm_validations.py
|   |   |   |-- project_rules.py
|   |   |   |-- projects.py
|   |   |   |-- reconciliations.py
|   |   |   |-- reports.py
|   |   |   |-- roles.py
|   |   |   |-- rule_categories.py
|   |   |   |-- rule_executions.py
|   |   |   |-- rule_scopes.py
|   |   |   |-- rule_simulator.py
|   |   |   |-- rules.py
|   |   |   |-- search.py
|   |   |   |-- sign_offs.py
|   |   |   |-- sla_configs.py
|   |   |   |-- system_settings.py
|   |   |   |-- table_registry.py
|   |   |   |-- tasks.py
|   |   |   |-- transformations.py
|   |   |   |-- users.py
|   |   |   |-- wave_entity_assignments.py
|   |   |   |-- wave_opco_assignments.py
|   |   |   +-- waves.py
|   |   |-- __init__.py
|   |   +-- router.py
|   |-- __init__.py
|   +-- dependencies.py
|-- backups
|   |-- cleaning_columns_fix_20260116_120354
|   |   |-- file_catalog_schema_after.txt
|   |   +-- file_catalog_schema_before.txt
|   |-- cleaning_columns_fix_20260116_124516
|   |   |-- file_catalog_schema_after.txt
|   |   +-- file_catalog_schema_before.txt
|   +-- migration_fix_20260116_130119
|       |-- 20260112_0010_add_file_cleaning_metadata.py
|       +-- 20260112_0010_add_file_cleaning_metadata.py.BROKEN
|-- config
|   |-- ai-gateway
|   |   +-- config.json
|   |-- grafana
|   |   |-- dashboards
|   |   |   +-- overview.json
|   |   +-- provisioning
|   |       |-- dashboards
|   |       |   +-- dashboards.yml
|   |       +-- datasources
|   |           +-- prometheus.yml
|   |-- logstash
|   |   |-- logstash.conf
|   |   +-- logstash.yml
|   |-- prometheus
|   |   +-- alerts.yml
|   |-- postgresql-clientdata.conf
|   |-- postgresql.conf
|   +-- prometheus.yml
|-- deploy
|   +-- init-db.sql
|-- docker
|   |-- api
|   |   |-- Dockerfile
|   |   +-- entrypoint.sh
|   |-- base
|   |   |-- Dockerfile
|   |   +-- Dockerfile.backup-20260202-220759
|   |-- init-scripts
|   |   |-- 01-seed-data.sh
|   |   +-- seed_data.sql
|   |-- nginx
|   |   |-- conf.d
|   |   |   +-- api.conf
|   |   |-- Dockerfile
|   |   +-- nginx.conf
|   +-- worker
|       |-- Dockerfile
|       +-- entrypoint.sh
|-- docs
|   |-- API-infos-Oracle-Fusion
|   |   |-- Oracle Fusion Customer Creation.docx
|   |   +-- Oracle_Fusion_Supplier_API_REST_SOAP_Documentation.docx
|   |-- databases
|   |-- generated
|   |   |-- api_documentation.md
|   |   |-- api_routes_summary.md
|   |   |-- create_single_migration.py
|   |   |-- database-schema.json
|   |   |-- database-schema.md
|   |   |-- openapi-spec.json
|   |   |-- openapi_spec.json
|   |   |-- project-structure.md
|   |   |-- schema_clientdata_db.json
|   |   |-- schema_clientdata_db.md
|   |   |-- schema_clientdata_db.sql
|   |   |-- schema_platform_db.json
|   |   |-- schema_platform_db.md
|   |   |-- schema_platform_db.sql
|   |   +-- schema_summary.md
|   |-- OracleFusionEndPoint
|   |   |-- entity_types_seed.csv
|   |   |-- erp_modules_seed.csv
|   |   |-- erp_systems_seed.csv
|   |   |-- Oracle_Fusion_Endpoint_Discovery_Implementation_Playbook.md
|   |   |-- oracle_fusion_endpoint_templates_seed.csv
|   |   |-- oracle_fusion_endpoints_seed.csv
|   |   |-- oracle_fusion_schemas_seed.csv
|   |   +-- OracleFusion_EndpointDiscovery_Architecture.docx
|   |-- UI-Docs
|   |   |-- Logo
|   |   |-- ChatGPT Image Jan 3, 2026, 07_40_34 PM.png
|   |   |-- ChatGPT Image Jan 3, 2026, 07_43_09 PM.png
|   |   |-- DataForge-AppIcon.png
|   |   |-- DataForge-Icon.png
|   |   |-- DataForge-logo1.png
|   |   |-- DataForge-logo2-dark.png
|   |   |-- DataForge-logo2.png
|   |   +-- Rough-document.docx
|   |-- API_Testing_Guide.md
|   |-- DataForgeAI – Customer Qualification Score.docx
|   |-- DataForgeAI – Employee HCM Cross-Entity Dependency Scoring.docx
|   |-- DataForgeAI – Employee HCM Qualification Score.docx
|   |-- DataForgeAI – Supplier Qualification Score.docx
|   |-- DataForgeAI-QualificationModel.docx
|   |-- DataForgeAI_Schema_Mapping_Design_v2.docx
|   |-- DataForgeAI–Qualification Score Algorithm.docx
|   |-- Dedup_Comparison_Naive_vs_Hierarchical.md
|   |-- Enhanced_Tagging_Architecture_v2.md
|   |-- file-management-build-playbook.md
|   |-- file-management-build-steps.md
|   |-- governance-tracker-build-playbook.md
|   |-- HappyPath.txt
|   |-- Hierarchical_Deduplication_Strategy.md
|   |-- notification-build-playbook.md
|   |-- notifications-architecture.md
|   |-- notifications-discovery.md
|   |-- Notifications_backend.md
|   |-- oracle-fusion-endpoints-build-playbook.md
|   |-- target-system-entity-wiring-plan.md
|   +-- ~$taForgeAI-QualificationModel.docx
|-- frontend
|   |-- .parcel-cache
|   |   |-- 6d8d1f4afb85e335-RequestGraph
|   |   |-- 7c53a6823a7006dd-AssetGraph
|   |   |-- 87b13178f246ebd5-AssetGraph
|   |   |-- data.mdb
|   |   |-- e359a79cc3aa4015-BundleGraph
|   |   |-- lock.mdb
|   |   +-- snapshot-6d8d1f4afb85e335.txt
|   |-- docker
|   |   |-- frontend
|   |   |   |-- Dockerfile
|   |   |   |-- entrypoint.sh
|   |   |   +-- nginx.conf
|   |   +-- docker-compose.frontend.yml
|   |-- public
|   |   |-- logos
|   |   |   |-- DataForge-AppIcon.png
|   |   |   |-- DataForge-logo1.png
|   |   |   |-- DataForge-logo2-dark.png
|   |   |   +-- DataForge-logo2.png
|   |   +-- vite.svg
|   |-- src
|   |   |-- assets
|   |   |   +-- react.svg
|   |   |-- components
|   |   |   |-- notifications
|   |   |   |   |-- NotificationBell.tsx
|   |   |   |   |-- NotificationItem.tsx
|   |   |   |   +-- NotificationPanel.tsx
|   |   |   |-- oracle-discovery
|   |   |   |   |-- DiscoveryDiffViewer.tsx
|   |   |   |   |-- DiscoveryResultsTable.tsx
|   |   |   |   |-- DiscoveryReviewPanel.tsx
|   |   |   |   +-- DiscoveryRunList.tsx
|   |   |   |-- project-settings
|   |   |   |   |-- CredentialDialog.tsx
|   |   |   |   +-- EndpointConfigDialog.tsx
|   |   |   |-- ui
|   |   |   |   |-- accordion.tsx
|   |   |   |   |-- alert-dialog.tsx
|   |   |   |   |-- alert.tsx
|   |   |   |   |-- aspect-ratio.tsx
|   |   |   |   |-- avatar.tsx
|   |   |   |   |-- badge.tsx
|   |   |   |   |-- breadcrumb.tsx
|   |   |   |   |-- button.tsx
|   |   |   |   |-- calendar.tsx
|   |   |   |   |-- card.tsx
|   |   |   |   |-- carousel.tsx
|   |   |   |   |-- checkbox.tsx
|   |   |   |   |-- collapsible.tsx
|   |   |   |   |-- command.tsx
|   |   |   |   |-- context-menu.tsx
|   |   |   |   |-- dialog.tsx
|   |   |   |   |-- drawer.tsx
|   |   |   |   |-- dropdown-menu.tsx
|   |   |   |   |-- form.tsx
|   |   |   |   |-- hover-card.tsx
|   |   |   |   |-- input.tsx
|   |   |   |   |-- label.tsx
|   |   |   |   |-- menubar.tsx
|   |   |   |   |-- navigation-menu.tsx
|   |   |   |   |-- popover.tsx
|   |   |   |   |-- progress.tsx
|   |   |   |   |-- radio-group.tsx
|   |   |   |   |-- resizable.tsx
|   |   |   |   |-- scroll-area.tsx
|   |   |   |   |-- select.tsx
|   |   |   |   |-- separator.tsx
|   |   |   |   |-- sheet.tsx
|   |   |   |   |-- skeleton.tsx
|   |   |   |   |-- slider.tsx
|   |   |   |   |-- sonner.tsx
|   |   |   |   |-- switch.tsx
|   |   |   |   |-- table.tsx
|   |   |   |   |-- tabs.tsx
|   |   |   |   |-- textarea.tsx
|   |   |   |   |-- toast.tsx
|   |   |   |   |-- toaster.tsx
|   |   |   |   |-- toggle-group.tsx
|   |   |   |   |-- toggle.tsx
|   |   |   |   +-- tooltip.tsx
|   |   |   |-- CommandPalette.tsx
|   |   |   |-- FileDetailDrawer.tsx
|   |   |   |-- FilePreviewGrid.tsx
|   |   |   |-- FileUploader.tsx
|   |   |   |-- Header.tsx
|   |   |   |-- NotificationBell.tsx
|   |   |   +-- Sidebar.tsx
|   |   |-- contexts
|   |   |   +-- AuthContext.tsx
|   |   |-- hooks
|   |   |   |-- use-toast.ts
|   |   |   |-- useEntityTypes.ts
|   |   |   |-- useERPModules.ts
|   |   |   |-- useFiles.ts
|   |   |   |-- useGovernance.ts
|   |   |   |-- useNotifications.ts
|   |   |   |-- useOracleDiscovery.ts
|   |   |   |-- useProjectData.ts
|   |   |   |-- useRoles.ts
|   |   |   |-- useUsers.ts
|   |   |   +-- useWaveScope.ts
|   |   |-- layouts
|   |   |   +-- AppShell.tsx
|   |   |-- lib
|   |   |   |-- api.ts
|   |   |   |-- entity-types-api.ts
|   |   |   |-- erp-modules-api.ts
|   |   |   |-- files-api.ts
|   |   |   |-- files-types.ts
|   |   |   |-- governance-api.ts
|   |   |   |-- governance-types.ts
|   |   |   |-- oracle-discovery-api.ts
|   |   |   |-- project-api.ts
|   |   |   |-- project-types.ts
|   |   |   |-- types.ts
|   |   |   |-- utils.ts
|   |   |   +-- wave-scope-api.ts
|   |   |-- pages
|   |   |   |-- projects
|   |   |   |   |-- EntityAssignmentPanel.tsx
|   |   |   |   |-- OpCoAssignmentPanel.tsx
|   |   |   |   |-- WaveDetailPage.tsx
|   |   |   |   |-- WaveScopeSummary.tsx
|   |   |   |   +-- WaveScopeTab.tsx
|   |   |   |-- settings
|   |   |   |   |-- EntityTypesTab.tsx
|   |   |   |   |-- ERPConfigSection.tsx
|   |   |   |   |-- ERPModulesTab.tsx
|   |   |   |   |-- ERPSystemsTab.tsx
|   |   |   |   +-- UsersRolesSection.tsx
|   |   |   |-- AiAssistantPage.tsx
|   |   |   |-- CleansingPage.tsx
|   |   |   |-- DashboardPage.tsx
|   |   |   |-- FilesPage.tsx
|   |   |   |-- GovernancePage.tsx
|   |   |   |-- LoginPage.tsx
|   |   |   |-- MappingPage.tsx
|   |   |   |-- OracleDiscoveryPage.tsx
|   |   |   |-- OraclePage.tsx
|   |   |   |-- PlaceholderPage.tsx
|   |   |   |-- ProfilingPage.tsx
|   |   |   |-- ProjectsPage.tsx
|   |   |   |-- ReportsPage.tsx
|   |   |   |-- SettingsPage.tsx
|   |   |   +-- UsersPage.tsx
|   |   |-- App.css
|   |   |-- App.tsx
|   |   |-- index.css
|   |   +-- main.tsx
|   |-- .dockerignore
|   |-- .env.example
|   |-- .gitignore
|   |-- .parcelrc
|   |-- bundle.html
|   |-- CLAUDE.md
|   |-- components.json
|   |-- eslint.config.js
|   |-- index.html
|   |-- package.json
|   |-- pnpm-lock.yaml
|   |-- postcss.config.js
|   |-- README.md
|   |-- tailwind.config.js
|   |-- tsconfig.app.json
|   |-- tsconfig.json
|   |-- tsconfig.node.json
|   +-- vite.config.ts
|-- generated_migrations
|   |-- 20260102_0001_core_platform_v1.py
|   |-- 20260102_0002_data_management_v1.py
|   |-- 20260102_0003_rules_governance_v1.py
|   |-- 20260102_0004_oracle_integration_v1.py
|   +-- 20260102_0005_workflow_reporting_v1.py
|-- htmlcov
|   |-- .gitignore
|   |-- class_index.html
|   |-- coverage_html_cb_513c77fd.js
|   |-- favicon_32_cb_58284776.png
|   |-- function_index.html
|   |-- index.html
|   |-- keybd_closed_cb_ce680311.png
|   |-- status.json
|   |-- style_cb_ed8d5379.css
|   |-- z_145eef247bfb46b6___init___py.html
|   |-- z_4e38609e2382170c___init___py.html
|   |-- z_4e38609e2382170c_cleaning_tasks_py.html
|   |-- z_532385f02888fdd3___init___py.html
|   |-- z_532385f02888fdd3_base_py.html
|   |-- z_532385f02888fdd3_client_data_models_py.html
|   |-- z_532385f02888fdd3_dataset_models_py.html
|   |-- z_532385f02888fdd3_file_model_py.html
|   |-- z_532385f02888fdd3_governance_models_py.html
|   |-- z_532385f02888fdd3_load_method_enum_py.html
|   |-- z_532385f02888fdd3_mapping_execution_models_py.html
|   |-- z_532385f02888fdd3_mapping_governance_models_py.html
|   |-- z_532385f02888fdd3_notification_py.html
|   |-- z_532385f02888fdd3_oracle_fusion_models_py.html
|   |-- z_532385f02888fdd3_oracle_models_py.html
|   |-- z_532385f02888fdd3_organization_models_py.html
|   |-- z_532385f02888fdd3_osm_validation_models_py.html
|   |-- z_532385f02888fdd3_platform_models_py.html
|   |-- z_532385f02888fdd3_reconciliation_models_py.html
|   |-- z_532385f02888fdd3_rule_category_model_py.html
|   |-- z_532385f02888fdd3_rule_model_py.html
|   |-- z_532385f02888fdd3_rule_scope_model_py.html
|   |-- z_532385f02888fdd3_rules_engine_models_py.html
|   |-- z_532385f02888fdd3_sign_off_models_py.html
|   |-- z_532385f02888fdd3_system_setting_models_py.html
|   |-- z_532385f02888fdd3_table_registry_models_py.html
|   |-- z_532385f02888fdd3_transform_models_py.html
|   |-- z_532385f02888fdd3_transformation_models_py.html
|   |-- z_532385f02888fdd3_user_models_py.html
|   |-- z_532385f02888fdd3_wave_entity_assignment_py.html
|   |-- z_532385f02888fdd3_wave_opco_assignment_py.html
|   |-- z_55c4ffbcf1008afa___init___py.html
|   |-- z_5dd6233fb1059cc2___init___py.html
|   |-- z_5dd6233fb1059cc2_celery_app_py.html
|   |-- z_6156a86a215061be___init___py.html
|   |-- z_6156a86a215061be_audit_py.html
|   |-- z_84211c6fe1f87dc9___init___py.html
|   |-- z_84211c6fe1f87dc9_load_tasks_py.html
|   |-- z_84211c6fe1f87dc9_schema_tasks_py.html
|   |-- z_84211c6fe1f87dc9_test_tasks_py.html
|   |-- z_84211c6fe1f87dc9_validation_tasks_py.html
|   |-- z_cc021253f45f1f9e___init___py.html
|   |-- z_cc021253f45f1f9e_transformation_tasks_py.html
|   |-- z_cd7494fff9fdfa4c___init___py.html
|   |-- z_cd7494fff9fdfa4c_osm_validation_tasks_py.html
|   |-- z_cdbf780e1bb19ede___init___py.html
|   |-- z_cdbf780e1bb19ede_execution_tasks_py.html
|   |-- z_ce21df766c911d41___init___py.html
|   |-- z_ce21df766c911d41_database_py.html
|   |-- z_ce21df766c911d41_database_sync_py.html
|   +-- z_ce21df766c911d41_logging_py.html
|-- migrations
|   |-- seed_data
|   |   |-- 01-seed-clientdatadb-metadata.sql
|   |   |-- 01-seed-platformdb-erp-systems.sql
|   |   |-- 02-seed-platformdb-raci-roles.sql
|   |   |-- 03-seed-platformdb-admin-user.sql
|   |   |-- 04-seed-platformdb-default-project.sql
|   |   |-- 05-seed-platformdb-data_cleaning_rules.sql
|   |   |-- 06-seed-platformdb-ai-provider-configs.sql
|   |   |-- 07-seed-platformdb-deployment-environments.sql
|   |   |-- 08-seed-platformdb-oracle-fusion-discovery.sql
|   |   +-- discovery_classification_rules.json
|   |-- versions
|   |   |-- 20260102_0000_enum_types_v1.py
|   |   |-- 20260102_0001_core_platform_v1.py
|   |   |-- 20260102_0002_data_management_v1.py
|   |   |-- 20260102_0003_rules_governance_v1.py
|   |   |-- 20260102_0004_oracle_integration_v1.py
|   |   |-- 20260102_0005_workflow_reporting_v1.py
|   |   |-- 20260102_0006_add_foreign_keys.py
|   |   |-- 20260105_0008_add_file_attribution.py
|   |   |-- 20260107_0009_create_files_catalog.py
|   |   |-- 20260112_0010_add_file_cleaning_metadata.py
|   |   |-- 20260113_0011_add_user_roles_audit_columns.py
|   |   |-- 20260118_0012_add_transformation_tracking.py
|   |   |-- 20260118_0013_add_osm_validation_tracking.py
|   |   |-- 20260118_0014_create_transformation_results.py
|   |   |-- 20260118_0015_create_osm_validation_results.py
|   |   |-- 20260126_0016_table_registry_and_mapping.py
|   |   |-- 20260126_0017_source_tables.py
|   |   |-- 20260127_0018_mapping_governance.py
|   |   |-- 20260131_0019_mapping_execution.py
|   |   |-- 20260201_0020_add_erp_module_to_file_catalog.py
|   |   |-- 20260202_0021_create_system_settings.py
|   |   |-- 20260205_0022_add_project_cancellation_fields.py
|   |   |-- 20260205_0023_add_notification_inapp_fields.py
|   |   |-- 20260205_0024_wave_assignments.py
|   |   |-- 20260207_0025_add_notification_preferences.py
|   |   |-- 20260207_0026_add_notification_severity.py
|   |   |-- 20260207_0027_make_batch_received_date_nullable.py
|   |   |-- 20260208_0028_add_project_erp_systems_junction.py
|   |   |-- 20260208_0029_add_decision_assigned_columns.py
|   |   |-- 20260208_0030_fix_governance_enum_values.py
|   |   |-- 20260208_0031_add_project_id_to_oracle_endpoints_and_configs.py
|   |   |-- 20260209_0032_governance_tracker_v2.py
|   |   +-- 20260209_0033_add_discovery_tables_and_seed_data.py
|   |-- versions_backup
|   |   +-- backup_migrations
|   |       +-- old_migrations
|   |-- env.py
|   |-- README.md
|   +-- script.py.mako
|-- schemas
|   |-- __init__.py
|   |-- ai_provider_schemas.py
|   |-- ai_schemas.py
|   |-- batch.py
|   |-- data_cleaning_schemas.py
|   |-- dataset.py
|   |-- dataset_version.py
|   |-- entity_type.py
|   |-- erp_module.py
|   |-- erp_system.py
|   |-- file.py
|   |-- file_schemas.py
|   |-- governance_schemas.py
|   |-- load_method.py
|   |-- mapping_execution_schemas.py
|   |-- mapping_governance_schemas.py
|   |-- notification.py
|   |-- operating_company.py
|   |-- oracle_config_schemas.py
|   |-- oracle_discovery_schemas.py
|   |-- oracle_fusion_schemas.py
|   |-- oracle_load_schemas.py
|   |-- oracle_payload_schemas.py
|   |-- oracle_template_schemas.py
|   |-- osm_validation_schemas.py
|   |-- project.py
|   |-- project_rule_schemas.py
|   |-- reconciliation_schemas.py
|   |-- reporting_schemas.py
|   |-- rule_execution_schemas.py
|   |-- rule_simulator_schemas.py
|   |-- rules_engine_schemas.py
|   |-- search_schemas.py
|   |-- source_table_schemas.py
|   |-- system_settings_schemas.py
|   |-- table_registry_schemas.py
|   |-- transformation_schemas.py
|   |-- user_schemas.py
|   |-- wave.py
|   |-- wave_entity_assignment.py
|   +-- wave_opco_assignment.py
|-- scripts
|   |-- __init__.py
|   |-- Deploy-Fresh.ps1
|   |-- migrate.sh
|   +-- seed_raci_roles.py
|-- services
|   |-- rule_handlers
|   |   |-- __init__.py
|   |   |-- address_handlers.py
|   |   |-- base.py
|   |   |-- entity_name_handlers.py
|   |   +-- misc_handlers.py
|   |-- __init__.py
|   |-- ai_dedup_service.py
|   |-- ai_field_mapping_service.py
|   |-- ai_profiling_service.py
|   |-- analytics_service.py
|   |-- batch_service.py
|   |-- ai_gateway_client.py
|   |-- column_detection_service.py
|   |-- data_cleaning_orchestrator.py
|   |-- data_cleaning_service.py
|   |-- dataset_service.py
|   |-- dataset_version_service.py
|   |-- ddl_generator_service.py
|   |-- decision_service.py
|   |-- deployment_environment_service.py
|   |-- entity_type_service.py
|   |-- erp_module_service.py
|   |-- erp_system_service.py
|   |-- field_transform_service.py
|   |-- file_catalog_service.py
|   |-- file_service.py
|   |-- global_search_service.py
|   |-- governance_auto_generation.py
|   |-- governance_dashboard_service.py
|   |-- governance_filter_service.py
|   |-- governance_label_service.py
|   |-- governance_link_service.py
|   |-- issue_service.py
|   |-- load_method_service.py
|   |-- load_table_generation_service.py
|   |-- mapping_approval_service.py
|   |-- mapping_deployment_service.py
|   |-- mapping_execution_service.py
|   |-- mapping_tag_service.py
|   |-- mapping_version_service.py
|   |-- minio_service.py
|   |-- notification_helpers.py
|   |-- notification_service.py
|   |-- operating_company_service.py
|   |-- oracle_auth_handler.py
|   |-- oracle_classifier.py
|   |-- oracle_config_service.py
|   |-- oracle_diff_engine.py
|   |-- oracle_discovery_service.py
|   |-- oracle_encryption_utils.py
|   |-- oracle_field_mapper.py
|   |-- oracle_fusion_service.py
|   |-- oracle_http_client.py
|   |-- oracle_load_results_service.py
|   |-- oracle_load_service.py
|   |-- oracle_payload_generator.py
|   |-- oracle_rest_discoverer.py
|   |-- oracle_soap_discoverer.py
|   |-- oracle_template_service.py
|   |-- osm_geocoder_service.py
|   |-- osm_validation_service.py
|   |-- project_rule_service.py
|   |-- project_service.py
|   |-- reconciliation_service.py
|   |-- reference_data_extraction_service.py
|   |-- reference_lookup_service.py
|   |-- reporting_service.py
|   |-- role_service.py
|   |-- rule_category_service.py
|   |-- rule_engine_service.py
|   |-- rule_execution_service.py
|   |-- rule_scope_service.py
|   |-- rule_service.py
|   |-- rule_simulator_service.py
|   |-- sign_off_service.py
|   |-- sla_service.py
|   |-- source_schema_extractor.py
|   |-- source_table_generation_service.py
|   |-- system_settings_service.py
|   |-- task_service.py
|   |-- transformation_service.py
|   |-- user_service.py
|   |-- wave_entity_assignment_service.py
|   |-- wave_opco_assignment_service.py
|   +-- wave_service.py
|-- src
|   |-- core
|   |   |-- __init__.py
|   |   |-- database.py
|   |   |-- database_sync.py
|   |   +-- logging.py
|   |-- lib
|   |-- models
|   |   |-- __init__.py
|   |   |-- base.py
|   |   |-- client_data_models.py
|   |   |-- dataset_models.py
|   |   |-- discovery_models.py
|   |   |-- file_model.py
|   |   |-- governance_models.py
|   |   |-- load_method_enum.py
|   |   |-- mapping_execution_models.py
|   |   |-- mapping_governance_models.py
|   |   |-- notification.py
|   |   |-- oracle_fusion_models.py
|   |   |-- oracle_models.py
|   |   |-- organization_models.py
|   |   |-- osm_validation_models.py
|   |   |-- platform_models.py
|   |   |-- reconciliation_models.py
|   |   |-- rule_category_model.py
|   |   |-- rule_model.py
|   |   |-- rule_scope_model.py
|   |   |-- rules_engine_models.py
|   |   |-- sign_off_models.py
|   |   |-- system_setting_models.py
|   |   |-- table_registry_models.py
|   |   |-- transform_models.py
|   |   |-- transformation_models.py
|   |   |-- user_models.py
|   |   |-- wave_entity_assignment.py
|   |   +-- wave_opco_assignment.py
|   |-- utils
|   |   |-- __init__.py
|   |   +-- audit.py
|   |-- workers
|   |   |-- tasks
|   |   |   |-- address_enrichment
|   |   |   |   |-- __init__.py
|   |   |   |   +-- osm_validation_tasks.py
|   |   |   |-- data_cleaning
|   |   |   |   |-- __init__.py
|   |   |   |   +-- cleaning_tasks.py
|   |   |   |-- mapping_execution
|   |   |   |   |-- __init__.py
|   |   |   |   +-- execution_tasks.py
|   |   |   |-- oracle_fusion
|   |   |   |   |-- __init__.py
|   |   |   |   |-- load_tasks.py
|   |   |   |   |-- schema_tasks.py
|   |   |   |   |-- test_tasks.py
|   |   |   |   +-- validation_tasks.py
|   |   |   |-- transformation
|   |   |   |   |-- __init__.py
|   |   |   |   +-- transformation_tasks.py
|   |   |   +-- __init__.py
|   |   |-- __init__.py
|   |   |-- celery_app.py
|   |   +-- oracle_discovery_worker.py
|   +-- __init__.py
|-- tests
|   |-- e2e
|   |   |-- __init__.py
|   |   |-- conftest.py
|   |   |-- test-governance-tracker-e2e.ps1
|   |   |-- test-notifications-e2e.ps1
|   |   |-- test_discovery_workflow.py
|   |   |-- test_notifications_e2e.py
|   |   |-- test_oracle_configs_e2e.py
|   |   +-- test_oracle_fusion_e2e.py
|   |-- integration
|   |   |-- __init__.py
|   |   |-- test_notification_api.py
|   |   +-- test_oracle_discovery_api.py
|   |-- unit
|   |   |-- __init__.py
|   |   |-- conftest.py
|   |   |-- test_auto_generation.py
|   |   |-- test_execution_and_project_services.py
|   |   |-- test_governance_label_service.py
|   |   |-- test_governance_link_service.py
|   |   |-- test_notification_service.py
|   |   |-- test_oracle_classifier.py
|   |   |-- test_oracle_diff_engine.py
|   |   |-- test_oracle_rest_discoverer.py
|   |   |-- test_rule_category_service.py
|   |   |-- test_rule_scope_service.py
|   |   |-- test_rule_service_part1.py
|   |   |-- test_rule_service_part2.py
|   |   |-- test_rule_simulator_service.py
|   |   |-- test_sla_service.py
|   |   +-- test_task_service.py
|   +-- __init__.py
|-- third-party
|   |-- jars
|   |-- libs
|   +-- scripts
|-- .coverage
|-- .cspell.json
|-- .dockerignore
|-- .env
|-- .env.example
|-- .gitignore
|-- 00_START_HERE.md
|-- AIR-suppliersandbilltoaddresses.xlsx
|-- alembic.ini
|-- All.logs
|-- Announce-DataForgeAI-Deployment.html
|-- Announce-Deployment.html
|-- API_TESTING_GUIDE_DORSE.md
|-- build.ps1
|-- celeryconfig.py
|-- check_files.py
|-- check_migration.sql
|-- CLAUDE.md
|-- CORRECTED_seed_default_project.sql
|-- coverage.xml
|-- create_single_migration.py
|-- create_single_migration_FIXED.py
|-- CURL_QUICK_REFERENCE.md
|-- DASM_Complete_OpenAPI_Spec.yaml
|-- DASM_Gap_Analysis_and_Roadmap.md
|-- DASM_OpenAPI_Specification.yaml
|-- DASM_Worker_Implementation_Guide.md
|-- dataforgeAI-All-files.md
|-- dataforgeAI-Files-src-workers-tasks-files.md
|-- DEPLOYMENT_COMPLETE_GUIDE.md
|-- DEPLOYMENT_QUICK_START.md
|-- DEPLOYMENT_WORKFLOW.md
|-- dev-lite-build.ps1
|-- discover_routes.py
|-- docker-compose.dev-lite.yml
|-- docker-compose.dev.yml
|-- docker-compose.prod.yml
|-- docker-compose.yml
|-- docker-compose.yml.backup-20260119-142037
|-- DORSE-Customers-VALIDATED-20260125-231238.xlsx
|-- DORSE-Customers.xlsx
|-- DOWNLOAD_CHECKLIST.md
|-- EBS_PO_Supplier_Matching_Report.xlsx
|-- extract_current_schema.py
|-- find_duplicates.py
|-- fix_migration_file.py
|-- generate_api_docs.py
|-- generate_clean_migration.py
|-- generate_deployment_html.py
|-- generate_docs.py
|-- generate_organized_migrations.py
|-- index.html
|-- main.py
|-- Makefile
|-- nul
|-- ORGANIZATION_GUIDE.md
|-- PACKAGE_MANIFEST.md
|-- ProjectFolder-Prompt.txt
|-- pyproject.toml
|-- pytest.ini
|-- Quick Reference.txt
|-- quick_check.py
|-- QUICK_START.md
|-- README.md
|-- README_DATABASE_SETUP.md
|-- repo-structure.md
|-- requirements-dev.txt
|-- requirements.txt
|-- schema_platform_db.sql
|-- seed_raci_roles_direct.py
|-- seed_raci_roles_final.py
|-- seed_raci_roles_psycopg2.py
|-- seed_raci_roles_simple.py
|-- seed_raci_roles_universal.py
|-- setup.bat
|-- start_api.bat
|-- START_TESTING_NOW.md
|-- test_api.py
|-- utputFormat
|-- verify_installation.py
|-- VERSION
+-- ~$DORSE-Customers.xlsx
```