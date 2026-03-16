-- ============================================================================
-- Seed: MAP_GLOBAL Rule Scope
-- Required for AI-generated mapping rules (Week 21)
-- ============================================================================

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES (
    gen_random_uuid(),
    'MAP_GLOBAL',
    'Mapping Rules - Global',
    'GLOBAL',
    NULL,
    'Global scope for AI-generated mapping rules. All mapping rules created by the AI suggestion lifecycle default to this scope.',
    true
)
ON CONFLICT (scope_code) DO NOTHING;
