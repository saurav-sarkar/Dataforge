-- =============================================================================
-- Seed Data: AI Provider and Use Case Configurations (Super User Only)
-- =============================================================================
-- CORRECTED: Uses actual column names matching current schema
-- ai_provider_configs: provider_code, provider_name, api_endpoint,
--   api_key_encrypted, api_version, default_model, available_models,
--   requests_per_minute, tokens_per_minute, cost_per_1k_input/output_tokens,
--   is_active, is_default, created_by
-- ai_use_case_configs: provider_id, use_case_code, use_case_name, description,
--   model_override, system_prompt, user_prompt_template, temperature,
--   max_tokens, is_active, created_by
-- =============================================================================

-- Default AI Providers (with placeholder encrypted key - update before use)
INSERT INTO ai_provider_configs (
    id, provider_code, provider_name,
    api_endpoint, api_key_encrypted, api_version,
    default_model, available_models,
    requests_per_minute, tokens_per_minute,
    cost_per_1k_input_tokens, cost_per_1k_output_tokens,
    is_active, is_default, created_by
) VALUES
(
    gen_random_uuid(),
    'claude_sonnet',
    'Claude Sonnet 4',
    'https://api.anthropic.com/v1/messages',
    'PLACEHOLDER_ENCRYPT_ANTHROPIC_API_KEY',
    '2023-06-01',
    'claude-sonnet-4-20250514',
    '["claude-sonnet-4-20250514", "claude-haiku-4-5-20251001"]'::jsonb,
    60, 90000,
    0.003, 0.015,
    true, true, 'system_setup'
),
(
    gen_random_uuid(),
    'openai_gpt4',
    'OpenAI GPT-4',
    'https://api.openai.com/v1/chat/completions',
    'PLACEHOLDER_ENCRYPT_OPENAI_API_KEY',
    NULL,
    'gpt-4-turbo-preview',
    '["gpt-4-turbo-preview", "gpt-4o", "gpt-4o-mini"]'::jsonb,
    60, 90000,
    0.01, 0.03,
    false, false, 'system_setup'
),
(
    gen_random_uuid(),
    'ollama_local',
    'Ollama Local (Mistral)',
    'http://localhost:11434/api/generate',
    'NOT_REQUIRED',
    NULL,
    'mistral:latest',
    '["mistral:latest", "llama3:latest"]'::jsonb,
    120, 0,
    0.0, 0.0,
    false, false, 'system_setup'
)
ON CONFLICT (provider_code) DO NOTHING;

-- AI Use Case Configurations
-- Note: provider_id references the Claude provider seeded above
DO $$
DECLARE
    claude_provider_id UUID;
BEGIN
    SELECT id INTO claude_provider_id FROM ai_provider_configs WHERE provider_code = 'claude_sonnet';

    IF claude_provider_id IS NULL THEN
        RAISE NOTICE '  ⚠️  Claude provider not found, skipping use case configs';
        RETURN;
    END IF;

    -- Field Mapping Suggestion Use Case
    INSERT INTO ai_use_case_configs (
        id, provider_id, use_case_code, use_case_name, description,
        model_override, system_prompt, user_prompt_template,
        temperature, max_tokens, is_active, created_by
    ) VALUES (
        gen_random_uuid(),
        claude_provider_id,
        'field_mapping_suggestion',
        'Field Mapping Auto-Suggestion',
        'Automatically suggest field mappings between source tables and Oracle API schemas',
        NULL,
        'You are a data mapping expert specializing in Oracle Fusion Cloud integrations. Analyze source and target schemas to suggest optimal field mappings. Consider data types, naming patterns, business context, and Oracle Fusion API requirements.',
        E'Analyze the following source and target field schemas and suggest field mappings.\n\nSource Table: {{source_table_name}}\nSource Fields:\n{{source_fields}}\n\nTarget API: {{target_endpoint}}\nTarget Fields:\n{{target_fields}}\n\nRequired Target Fields:\n{{required_fields}}\n\nPlease respond with a JSON object containing:\n{\n    "mappings": [\n        {\n            "source_field": "field_name",\n            "target_field": "api_field_name",\n            "confidence": 0.95,\n            "mapping_type": "direct|transform|constant|lookup",\n            "transform_rule": null,\n            "reasoning": "explanation"\n        }\n    ],\n    "unmapped_required": ["list of required target fields without mapping"],\n    "suggestions": ["additional suggestions for data quality"]\n}',
        0.1, 8192, true, 'system_setup'
    ) ON CONFLICT (use_case_code) DO NOTHING;

    -- Field Mapping Validation Use Case
    INSERT INTO ai_use_case_configs (
        id, provider_id, use_case_code, use_case_name, description,
        model_override, system_prompt, user_prompt_template,
        temperature, max_tokens, is_active, created_by
    ) VALUES (
        gen_random_uuid(),
        claude_provider_id,
        'field_mapping_validation',
        'Field Mapping Validation',
        'Validate existing field mappings for completeness and correctness',
        NULL,
        'You are a data quality expert. Review the provided field mappings and identify any potential issues, missing mappings, or improvements.',
        E'Review the following field mapping configuration:\n\nSource Table: {{source_table_name}}\nTarget API: {{target_endpoint}}\n\nCurrent Mappings:\n{{current_mappings}}\n\nUnmapped Source Fields: {{unmapped_source}}\nUnmapped Required Targets: {{unmapped_required}}\n\nPlease validate and respond with:\n{\n    "is_valid": true,\n    "issues": [{"field": "...", "issue": "...", "severity": "high|medium|low"}],\n    "suggestions": ["improvement suggestions"],\n    "missing_critical": ["critical missing mappings"]\n}',
        0.1, 4096, true, 'system_setup'
    ) ON CONFLICT (use_case_code) DO NOTHING;

    -- Data Profiling Analysis Use Case
    INSERT INTO ai_use_case_configs (
        id, provider_id, use_case_code, use_case_name, description,
        model_override, system_prompt, user_prompt_template,
        temperature, max_tokens, is_active, created_by
    ) VALUES (
        gen_random_uuid(),
        claude_provider_id,
        'data_profiling_analysis',
        'Data Profiling Analysis',
        'Analyze data profiles to identify patterns, quality issues, and recommendations',
        NULL,
        'You are a data quality analyst. Examine the provided data profile statistics and provide insights about data quality, patterns, and recommendations.',
        E'Analyze the following data profile:\n\nTable: {{table_name}}\nTotal Rows: {{row_count}}\n\nColumn Statistics:\n{{column_stats}}\n\nSample Data:\n{{sample_data}}\n\nPlease provide:\n{\n    "overall_quality_score": 0.85,\n    "column_analysis": [{"column": "...", "quality_score": 0.9, "issues": [], "patterns": []}],\n    "recommendations": ["data quality improvement recommendations"],\n    "transformation_suggestions": ["suggested data transformations"]\n}',
        0.1, 4096, true, 'system_setup'
    ) ON CONFLICT (use_case_code) DO NOTHING;

    -- Duplicate Detection Use Case
    INSERT INTO ai_use_case_configs (
        id, provider_id, use_case_code, use_case_name, description,
        model_override, system_prompt, user_prompt_template,
        temperature, max_tokens, is_active, created_by
    ) VALUES (
        gen_random_uuid(),
        claude_provider_id,
        'duplicate_detection',
        'AI Duplicate Detection',
        'Identify potential duplicate records using semantic similarity',
        NULL,
        'You are a data deduplication expert. Analyze records to identify potential duplicates based on semantic similarity, considering name variations, address similarities, and business context.',
        E'Analyze these records for potential duplicates:\n\nRecords:\n{{records}}\n\nMatch Criteria:\n{{match_criteria}}\n\nPlease identify duplicate groups:\n{\n    "duplicate_groups": [\n        {"records": [1, 5, 12], "confidence": 0.92, "match_reasons": ["same name", "similar address"]}\n    ],\n    "unique_records": [2, 3, 4],\n    "analysis_notes": "summary of findings"\n}',
        0.1, 4096, true, 'system_setup'
    ) ON CONFLICT (use_case_code) DO NOTHING;

    -- Data Quality Assessment Use Case
    INSERT INTO ai_use_case_configs (
        id, provider_id, use_case_code, use_case_name, description,
        model_override, system_prompt, user_prompt_template,
        temperature, max_tokens, is_active, created_by
    ) VALUES (
        gen_random_uuid(),
        claude_provider_id,
        'data_quality_assessment',
        'Data Quality Assessment',
        'Comprehensive data quality assessment with scoring and recommendations',
        NULL,
        'You are a data governance expert. Assess the overall data quality and provide a comprehensive quality report.',
        E'Assess data quality for:\n\nDataset: {{dataset_name}}\nTotal Records: {{record_count}}\n\nColumn Statistics:\n{{column_stats}}\n\nSample Issues Found:\n{{sample_issues}}\n\nProvide a quality assessment:\n{\n    "overall_score": 85.0,\n    "dimensions": {\n        "completeness": 90.0,\n        "accuracy": 80.0,\n        "consistency": 85.0,\n        "timeliness": 75.0\n    },\n    "critical_issues": [],\n    "remediation_plan": []\n}',
        0.1, 4096, true, 'system_setup'
    ) ON CONFLICT (use_case_code) DO NOTHING;

END $$;
