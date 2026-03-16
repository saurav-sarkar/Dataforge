// ============================================================================
// DataForge AI — AI Gateway TypeScript Types
// Maps to: schemas/ai_admin_schemas.py + schemas/ai_schemas.py
// ============================================================================

// ─── Provider Types ──────────────────────────────────────────────────────────

export interface AIProviderResponse {
  id: string
  provider_code: string
  provider_name: string
  api_endpoint: string
  default_model: string
  available_models: string[] | null
  is_active: boolean
  is_default: boolean
  cost_per_1k_input_tokens: number | null
  cost_per_1k_output_tokens: number | null
  created_at: string
  updated_at: string
}

export interface AIProviderCreate {
  provider_code: string
  provider_name: string
  api_endpoint: string
  api_key_encrypted: string
  api_version?: string | null
  default_model: string
  available_models: string[]
  requests_per_minute?: number
  tokens_per_minute?: number
  cost_per_1k_input_tokens?: number | null
  cost_per_1k_output_tokens?: number | null
  is_active?: boolean
  is_default?: boolean
}

export interface AIProviderUpdate {
  provider_name?: string
  api_endpoint?: string
  api_key_encrypted?: string
  api_version?: string | null
  default_model?: string
  available_models?: string[]
  requests_per_minute?: number
  tokens_per_minute?: number
  cost_per_1k_input_tokens?: number | null
  cost_per_1k_output_tokens?: number | null
  is_active?: boolean
  is_default?: boolean
}

// ─── Use Case Types ──────────────────────────────────────────────────────────

export interface AIUseCaseResponse {
  id: string
  provider_id: string
  use_case_code: string
  use_case_name: string
  description: string | null
  model_override: string | null
  temperature: number
  max_tokens: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface AIUseCaseCreate {
  provider_id: string
  use_case_code: string
  use_case_name: string
  description?: string | null
  model_override?: string | null
  system_prompt: string
  user_prompt_template: string
  temperature?: number
  max_tokens?: number
  is_active?: boolean
}

export interface AIUseCaseUpdate {
  provider_id?: string
  use_case_name?: string
  description?: string | null
  model_override?: string | null
  system_prompt?: string
  user_prompt_template?: string
  temperature?: number
  max_tokens?: number
  is_active?: boolean
}

// ─── Virtual Key Types ───────────────────────────────────────────────────────

export interface VirtualKeyProviderConfig {
  id: number
  virtual_key_id: string
  provider: string
  weight: number | null
  allowed_models: string | null
  budget_id: string | null
  rate_limit_id: string | null
}

export interface VirtualKeyResponse {
  id: string
  name: string
  description: string | null
  value: string
  is_active: boolean | null
  team_id: string | null
  customer_id: string | null
  budget_id: string | null
  rate_limit_id: string | null
  provider_configs: VirtualKeyProviderConfig[]
  created_at: string
  updated_at: string
}

export interface VirtualKeyCreate {
  id: string
  name: string
  description?: string | null
  value: string
  is_active?: boolean
  budget_id?: string | null
  rate_limit_id?: string | null
  customer_id?: string | null
  team_id?: string | null
}

export interface VirtualKeyUpdate {
  name?: string
  description?: string | null
  is_active?: boolean
  budget_id?: string | null
  rate_limit_id?: string | null
}

// ─── Budget Types ────────────────────────────────────────────────────────────

export interface BudgetResponse {
  id: string
  max_limit: number
  reset_duration: string
  current_usage: number
  last_reset: string | null
  utilization_pct: number
  created_at: string
  updated_at: string
}

export interface BudgetCreate {
  id: string
  max_limit: number
  reset_duration: string
}

export interface BudgetUpdate {
  max_limit?: number
  reset_duration?: string
}

// ─── Rate Limit Types ────────────────────────────────────────────────────────

export interface RateLimitResponse {
  id: string
  token_max_limit: number | null
  token_reset_duration: string | null
  token_current_usage: number
  token_last_reset: string | null
  request_max_limit: number | null
  request_reset_duration: string | null
  request_current_usage: number
  request_last_reset: string | null
  created_at: string
  updated_at: string
}

export interface RateLimitCreate {
  id: string
  token_max_limit?: number
  token_reset_duration?: string
  request_max_limit?: number
  request_reset_duration?: string
}

export interface RateLimitUpdate {
  token_max_limit?: number
  token_reset_duration?: string
  request_max_limit?: number
  request_reset_duration?: string
}

// ─── Project AI Config Types ─────────────────────────────────────────────────

export interface ProjectAIConfigResponse {
  id: string
  project_id: string
  is_ai_enabled: boolean
  virtual_key_id: string | null
  budget_id: string | null
  rate_limit_id: string | null
  allowed_providers: string[]
  allowed_models: string[]
  blocked_use_cases: string[]
  max_tokens_per_request: number
  max_requests_per_hour: number
  require_approval_above_cost: number | null
  cooling_off_period_hours: number
  notes: string | null
  created_at: string
  updated_at: string
}

export interface ProjectAIConfigCreate {
  is_ai_enabled?: boolean
  virtual_key_id?: string | null
  budget_id?: string | null
  rate_limit_id?: string | null
  allowed_providers?: string[]
  allowed_models?: string[]
  blocked_use_cases?: string[]
  max_tokens_per_request?: number
  max_requests_per_hour?: number
  require_approval_above_cost?: number | null
  cooling_off_period_hours?: number
  notes?: string | null
}

// ─── Usage Analytics Types ───────────────────────────────────────────────────

export type UsagePeriod = 'today' | '7d' | '30d' | '90d' | 'custom'
export type UsageGranularity = 'hourly' | 'daily' | 'weekly' | 'monthly'

export interface UsageSummaryResponse {
  total_requests: number
  total_tokens: number
  total_input_tokens: number
  total_output_tokens: number
  total_cost: number
  avg_duration_ms: number
  success_rate: number
  period_start: string
  period_end: string
}

export interface UsageByDimensionResponse {
  dimension_id: string | null
  dimension_name: string
  total_requests: number
  total_tokens: number
  total_cost: number
  avg_duration_ms: number
  success_rate: number
}

export interface UsageTimelinePoint {
  timestamp: string
  requests: number
  tokens: number
  cost: number
  avg_latency_ms: number
}

export interface CostForecastResponse {
  horizon_days: number
  projected_cost: number
  daily_avg_cost: number
  daily_avg_requests: number
  trend_direction: 'increasing' | 'decreasing' | 'stable'
  confidence: number
}

// ─── Request Log Types ───────────────────────────────────────────────────────

export interface RequestLogResponse {
  id: string
  provider_id: string
  use_case_id: string | null
  project_id: string | null
  model_used: string
  input_tokens: number
  output_tokens: number
  total_tokens: number
  estimated_cost: number | null
  response_time_ms: number | null
  success: boolean
  error_message: string | null
  requested_by: string | null
  request_timestamp: string
  created_at: string
}

export interface RequestLogDetailResponse extends RequestLogResponse {
  provider_name: string | null
  use_case_code: string | null
  project_name: string | null
}

export interface PaginatedRequestLogs {
  items: RequestLogResponse[]
  total: number
  skip: number
  limit: number
}

export interface RequestLogFilters {
  skip?: number
  limit?: number
  status?: string
  provider_id?: string
  project_id?: string
  use_case_code?: string
  model?: string
  start_date?: string
  end_date?: string
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

// ─── Model Pricing Types ─────────────────────────────────────────────────────

export interface ModelPricingResponse {
  id: number
  model: string
  provider: string
  mode: string
  input_cost_per_token: number
  output_cost_per_token: number
  cache_read_input_token_cost: number | null
  cache_creation_input_token_cost: number | null
  cache_read_input_image_token_cost: number | null
}

export interface PaginatedModelPricing {
  items: ModelPricingResponse[]
  total: number
  skip: number
  limit: number
}

export interface ModelPricingFilters {
  skip?: number
  limit?: number
  provider?: string
  model?: string
  mode?: string
}

// ─── Cost Alert Types ────────────────────────────────────────────────────────

export type CostAlertScope = 'platform' | 'project' | 'virtual_key'
export type CostAlertThresholdType = 'absolute' | 'percentage_of_budget'

export interface CostAlertResponse {
  id: string
  scope: CostAlertScope
  scope_id: string | null
  threshold_amount: number
  threshold_type: CostAlertThresholdType
  notification_channels: string[]
  is_active: boolean
  last_triggered_at: string | null
  created_by: string | null
  created_at: string
}

export interface CostAlertCreate {
  scope: CostAlertScope
  scope_id?: string | null
  threshold_amount: number
  threshold_type: CostAlertThresholdType
  notification_channels?: string[]
}

export interface CostAlertUpdate {
  threshold_amount?: number
  threshold_type?: CostAlertThresholdType
  notification_channels?: string[]
  is_active?: boolean
}

// ─── Health & Gateway Types ──────────────────────────────────────────────────

export interface AIGatewayHealthResponse {
  status: string
  version?: string | null
  uptime_seconds?: number | null
  providers_active: number
  config_store_connected: boolean
  logs_store_connected: boolean
}

export interface TestProviderRequest {
  test_prompt?: string
}

export interface TestProviderResponse {
  provider_code: string
  success: boolean
  response_time_ms: number
  response: string | null
  error: string | null
  model_used: string
}

export interface GatewayMetricsResponse {
  content_type: string
  data: string
}

export interface GatewayReloadResponse {
  status: string
  message: string
}
