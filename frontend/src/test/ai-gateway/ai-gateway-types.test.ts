import { describe, it, expect } from 'vitest'
import type {
  AIProviderResponse, AIProviderCreate,
  AIUseCaseResponse,
  VirtualKeyResponse,
  BudgetResponse,
  RateLimitResponse,
  ProjectAIConfigResponse, ProjectAIConfigCreate,
  UsageSummaryResponse,
  ModelPricingResponse,
  CostAlertResponse, CostAlertScope, CostAlertThresholdType,
  AIGatewayHealthResponse,
  GatewayMetricsResponse, GatewayReloadResponse,
  UsagePeriod, UsageGranularity,
} from '../../lib/ai-gateway-types'

describe('AI Gateway Types — compile-time validation', () => {
  it('AIProviderResponse has required fields', () => {
    const provider: AIProviderResponse = {
      id: '1',
      provider_code: 'openai',
      provider_name: 'OpenAI',
      api_endpoint: 'https://api.openai.com',
      default_model: 'gpt-4',
      available_models: ['gpt-4', 'gpt-3.5-turbo'],
      is_active: true,
      is_default: false,
      cost_per_1k_input_tokens: 0.03,
      cost_per_1k_output_tokens: 0.06,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
    expect(provider.id).toBe('1')
    expect(provider.provider_code).toBe('openai')
  })

  it('AIProviderCreate has required fields', () => {
    const data: AIProviderCreate = {
      provider_code: 'anthropic',
      provider_name: 'Anthropic',
      api_endpoint: 'https://api.anthropic.com',
      api_key_encrypted: 'sk-ant-xxx',
      default_model: 'claude-3-opus',
      available_models: ['claude-3-opus', 'claude-3-sonnet'],
    }
    expect(data.provider_code).toBe('anthropic')
  })

  it('AIUseCaseResponse has required fields', () => {
    const uc: AIUseCaseResponse = {
      id: '1',
      provider_id: 'p1',
      use_case_code: 'cleansing',
      use_case_name: 'Data Cleansing',
      description: null,
      model_override: null,
      temperature: 0.7,
      max_tokens: 2048,
      is_active: true,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
    expect(uc.use_case_code).toBe('cleansing')
  })

  it('VirtualKeyResponse has required fields', () => {
    const vk: VirtualKeyResponse = {
      id: 'vk-1',
      name: 'Test Key',
      description: null,
      value: 'vk-abc123',
      is_active: true,
      team_id: null,
      customer_id: null,
      budget_id: null,
      rate_limit_id: null,
      provider_configs: [],
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
    expect(vk.name).toBe('Test Key')
  })

  it('BudgetResponse has financial fields', () => {
    const budget: BudgetResponse = {
      id: 'budget-1',
      max_limit: 1000,
      reset_duration: '30d',
      current_usage: 250,
      last_reset: null,
      utilization_pct: 25,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
    expect(budget.max_limit).toBe(1000)
    expect(budget.utilization_pct).toBe(25)
  })

  it('RateLimitResponse has token and request fields', () => {
    const rl: RateLimitResponse = {
      id: 'rl-1',
      token_max_limit: 100000,
      token_reset_duration: '1h',
      token_current_usage: 5000,
      token_last_reset: null,
      request_max_limit: 1000,
      request_reset_duration: '1h',
      request_current_usage: 50,
      request_last_reset: null,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
    expect(rl.token_max_limit).toBe(100000)
    expect(rl.request_max_limit).toBe(1000)
  })

  it('ProjectAIConfigResponse has all governance fields', () => {
    const config: ProjectAIConfigResponse = {
      id: 'cfg-1',
      project_id: 'proj-1',
      is_ai_enabled: true,
      virtual_key_id: null,
      budget_id: null,
      rate_limit_id: null,
      allowed_providers: ['openai'],
      allowed_models: ['gpt-4'],
      blocked_use_cases: [],
      max_tokens_per_request: 4096,
      max_requests_per_hour: 100,
      require_approval_above_cost: null,
      cooling_off_period_hours: 0,
      notes: null,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
    expect(config.is_ai_enabled).toBe(true)
    expect(config.allowed_providers).toContain('openai')
  })

  it('ProjectAIConfigCreate fields are all optional', () => {
    const data: ProjectAIConfigCreate = {}
    expect(data).toEqual({})

    const dataWithFields: ProjectAIConfigCreate = {
      is_ai_enabled: false,
      max_tokens_per_request: 2048,
    }
    expect(dataWithFields.is_ai_enabled).toBe(false)
  })

  it('UsageSummaryResponse has aggregated stats', () => {
    const usage: UsageSummaryResponse = {
      total_requests: 1000,
      total_tokens: 500000,
      total_input_tokens: 300000,
      total_output_tokens: 200000,
      total_cost: 15.50,
      avg_duration_ms: 250,
      success_rate: 99.5,
      period_start: '2024-01-01T00:00:00Z',
      period_end: '2024-01-31T23:59:59Z',
    }
    expect(usage.total_requests).toBe(1000)
    expect(usage.success_rate).toBe(99.5)
  })

  it('ModelPricingResponse has cost fields', () => {
    const model: ModelPricingResponse = {
      id: 1,
      model: 'gpt-4',
      provider: 'openai',
      mode: 'chat',
      input_cost_per_token: 0.00003,
      output_cost_per_token: 0.00006,
      cache_read_input_token_cost: null,
      cache_creation_input_token_cost: null,
      cache_read_input_image_token_cost: null,
    }
    expect(model.input_cost_per_token).toBe(0.00003)
    expect(model.cache_read_input_token_cost).toBeNull()
  })

  it('CostAlertResponse has scope and threshold', () => {
    const alert: CostAlertResponse = {
      id: 'alert-1',
      scope: 'platform',
      scope_id: null,
      threshold_amount: 100,
      threshold_type: 'absolute',
      notification_channels: ['email'],
      is_active: true,
      last_triggered_at: null,
      created_by: null,
      created_at: '2024-01-01T00:00:00Z',
    }
    expect(alert.scope).toBe('platform')
    expect(alert.threshold_amount).toBe(100)
  })

  it('CostAlertScope union type values', () => {
    const scopes: CostAlertScope[] = ['platform', 'project', 'virtual_key']
    expect(scopes).toHaveLength(3)
  })

  it('CostAlertThresholdType union type values', () => {
    const types: CostAlertThresholdType[] = ['absolute', 'percentage_of_budget']
    expect(types).toHaveLength(2)
  })

  it('AIGatewayHealthResponse has connection statuses', () => {
    const health: AIGatewayHealthResponse = {
      status: 'healthy',
      version: '1.0.0',
      uptime_seconds: 3600,
      providers_active: 3,
      config_store_connected: true,
      logs_store_connected: true,
    }
    expect(health.config_store_connected).toBe(true)
    expect(health.providers_active).toBe(3)
  })

  it('GatewayMetricsResponse has content_type and data', () => {
    const metrics: GatewayMetricsResponse = {
      content_type: 'text/plain',
      data: 'ai_gateway_requests_total 1234',
    }
    expect(metrics.content_type).toBe('text/plain')
  })

  it('GatewayReloadResponse has status and message', () => {
    const reload: GatewayReloadResponse = {
      status: 'ok',
      message: 'Configuration reloaded successfully',
    }
    expect(reload.status).toBe('ok')
  })

  it('UsagePeriod union type values', () => {
    const periods: UsagePeriod[] = ['today', '7d', '30d', '90d', 'custom']
    expect(periods).toHaveLength(5)
  })

  it('UsageGranularity union type values', () => {
    const granularities: UsageGranularity[] = ['hourly', 'daily', 'weekly', 'monthly']
    expect(granularities).toHaveLength(4)
  })
})
