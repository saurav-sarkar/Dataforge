import { describe, it, expect, vi, beforeEach } from 'vitest'

// Mock apiFetch before importing the API module
const mockApiFetch = vi.fn()
vi.mock('../../lib/api', () => ({
  apiFetch: (...args: unknown[]) => mockApiFetch(...args),
}))

// Import after mock setup
const {
  aiGatewayHealthApi,
  aiProviderApi,
  aiUseCaseApi,
  aiVirtualKeyApi,
  aiBudgetApi,
  aiRateLimitApi,
  aiProjectConfigApi,
  aiUsageApi,
  aiModelPricingApi,
  aiCostAlertApi,
  aiGatewayMgmtApi,
} = await import('../../lib/ai-gateway-api')

describe('AI Gateway API Client', () => {
  beforeEach(() => {
    mockApiFetch.mockReset()
  })

  describe('aiGatewayHealthApi', () => {
    it('check() calls /ai-admin/health', async () => {
      mockApiFetch.mockResolvedValue({ status: 'healthy' })
      await aiGatewayHealthApi.check()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/health')
    })
  })

  describe('aiProviderApi', () => {
    it('list() calls /ai-admin/providers', async () => {
      mockApiFetch.mockResolvedValue([])
      await aiProviderApi.list()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/providers')
    })

    it('create() sends POST with body as object', async () => {
      const data = { provider_code: 'openai', provider_name: 'OpenAI', api_endpoint: 'https://api.openai.com', api_key_encrypted: 'sk-test', default_model: 'gpt-4', available_models: ['gpt-4'] }
      mockApiFetch.mockResolvedValue({ id: '1', ...data })
      await aiProviderApi.create(data)
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/providers', {
        method: 'POST', body: data,
      })
    })

    it('update() sends PUT with id and body', async () => {
      const data = { provider_name: 'OpenAI v2' }
      mockApiFetch.mockResolvedValue({ id: '1' })
      await aiProviderApi.update('1', data)
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/providers/1', {
        method: 'PUT', body: data,
      })
    })

    it('delete() sends DELETE with id', async () => {
      mockApiFetch.mockResolvedValue(undefined)
      await aiProviderApi.delete('1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/providers/1', { method: 'DELETE' })
    })

    it('toggle() sends POST to toggle endpoint (no body)', async () => {
      mockApiFetch.mockResolvedValue({ is_active: true })
      await aiProviderApi.toggle('1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/providers/1/toggle', {
        method: 'POST',
      })
    })

    it('setDefault() sends POST to set-default endpoint', async () => {
      mockApiFetch.mockResolvedValue({})
      await aiProviderApi.setDefault('1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/providers/1/set-default', {
        method: 'POST',
      })
    })
  })

  describe('aiUseCaseApi', () => {
    it('list() calls /ai-admin/use-cases', async () => {
      mockApiFetch.mockResolvedValue([])
      await aiUseCaseApi.list()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/use-cases')
    })

    it('create() sends POST with use case data', async () => {
      const data = { provider_id: 'p1', use_case_code: 'cleansing', use_case_name: 'Data Cleansing', system_prompt: 'You are a cleansing AI.', user_prompt_template: 'Clean this: {{data}}' }
      mockApiFetch.mockResolvedValue({ id: '1', ...data })
      await aiUseCaseApi.create(data)
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/use-cases', {
        method: 'POST', body: data,
      })
    })

    it('toggle() sends POST without body', async () => {
      mockApiFetch.mockResolvedValue({})
      await aiUseCaseApi.toggle('uc1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/use-cases/uc1/toggle', {
        method: 'POST',
      })
    })
  })

  describe('aiVirtualKeyApi', () => {
    it('list() calls /ai-admin/virtual-keys', async () => {
      mockApiFetch.mockResolvedValue([])
      await aiVirtualKeyApi.list()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/virtual-keys')
    })

    it('revoke() sends DELETE to the key endpoint', async () => {
      mockApiFetch.mockResolvedValue(undefined)
      await aiVirtualKeyApi.revoke('vk1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/virtual-keys/vk1', {
        method: 'DELETE',
      })
    })
  })

  describe('aiBudgetApi', () => {
    it('list() calls /ai-admin/budgets', async () => {
      mockApiFetch.mockResolvedValue([])
      await aiBudgetApi.list()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/budgets')
    })

    it('create() sends POST with budget data as body', async () => {
      const data = { id: 'budget-1', max_limit: 1000, reset_duration: '30d' }
      mockApiFetch.mockResolvedValue(data)
      await aiBudgetApi.create(data)
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/budgets', {
        method: 'POST', body: data,
      })
    })
  })

  describe('aiRateLimitApi', () => {
    it('list() calls /ai-admin/rate-limits', async () => {
      mockApiFetch.mockResolvedValue([])
      await aiRateLimitApi.list()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/rate-limits')
    })
  })

  describe('aiProjectConfigApi', () => {
    it('get() calls /ai-admin/projects/{id}/ai-config', async () => {
      mockApiFetch.mockResolvedValue({})
      await aiProjectConfigApi.get('proj-1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/projects/proj-1/ai-config')
    })

    it('upsert() sends PUT to project ai-config endpoint', async () => {
      const data = { is_ai_enabled: true, max_tokens_per_request: 8192 }
      mockApiFetch.mockResolvedValue({})
      await aiProjectConfigApi.upsert('proj-1', data)
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/projects/proj-1/ai-config', {
        method: 'PUT', body: data,
      })
    })

    it('getAllowedModels() calls correct endpoint', async () => {
      mockApiFetch.mockResolvedValue({ models: ['gpt-4'] })
      await aiProjectConfigApi.getAllowedModels('proj-1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/projects/proj-1/allowed-models')
    })

    it('setAllowedModels() sends PUT with raw models array', async () => {
      mockApiFetch.mockResolvedValue({})
      await aiProjectConfigApi.setAllowedModels('proj-1', ['gpt-4', 'claude-3'])
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/projects/proj-1/allowed-models', {
        method: 'PUT', body: ['gpt-4', 'claude-3'],
      })
    })
  })

  describe('aiUsageApi', () => {
    it('summary() passes params as query params object', async () => {
      mockApiFetch.mockResolvedValue({})
      await aiUsageApi.summary({ period: '7d' })
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/usage/summary', {
        params: { period: '7d' },
      })
    })

    it('logs() passes filters as params object', async () => {
      mockApiFetch.mockResolvedValue({ items: [], total: 0 })
      await aiUsageApi.logs({ skip: 0, limit: 20, status: 'success' })
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/usage/logs', {
        params: { skip: 0, limit: 20, status: 'success' },
      })
    })

    it('logDetail() calls detail endpoint with id', async () => {
      mockApiFetch.mockResolvedValue({})
      await aiUsageApi.logDetail('log-123')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/usage/logs/log-123')
    })
  })

  describe('aiModelPricingApi', () => {
    it('list() passes filters as params', async () => {
      mockApiFetch.mockResolvedValue({ items: [], total: 0 })
      await aiModelPricingApi.list({ skip: 0, limit: 25 })
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/model-pricing', {
        params: { skip: 0, limit: 25 },
      })
    })

    it('sync() sends POST to sync endpoint', async () => {
      mockApiFetch.mockResolvedValue({ synced: 100 })
      await aiModelPricingApi.sync()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/model-pricing/sync', {
        method: 'POST',
      })
    })

    it('providers() calls providers endpoint', async () => {
      mockApiFetch.mockResolvedValue(['openai', 'anthropic'])
      await aiModelPricingApi.providers()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/model-pricing/providers')
    })

    it('models() calls models endpoint', async () => {
      mockApiFetch.mockResolvedValue(['gpt-4', 'claude-3'])
      await aiModelPricingApi.models()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/model-pricing/models')
    })
  })

  describe('aiCostAlertApi', () => {
    it('list() calls /ai-admin/cost-alerts', async () => {
      mockApiFetch.mockResolvedValue([])
      await aiCostAlertApi.list()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/cost-alerts')
    })

    it('create() sends POST with alert data as body', async () => {
      const data = { scope: 'platform' as const, threshold_amount: 100, threshold_type: 'absolute' as const }
      mockApiFetch.mockResolvedValue({ id: '1', ...data })
      await aiCostAlertApi.create(data)
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/cost-alerts', {
        method: 'POST', body: data,
      })
    })

    it('delete() sends DELETE with id', async () => {
      mockApiFetch.mockResolvedValue(undefined)
      await aiCostAlertApi.delete('alert-1')
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/cost-alerts/alert-1', {
        method: 'DELETE',
      })
    })
  })

  describe('aiGatewayMgmtApi', () => {
    it('metrics() calls /ai-admin/gateway/metrics', async () => {
      mockApiFetch.mockResolvedValue({ content_type: 'text/plain', data: '' })
      await aiGatewayMgmtApi.metrics()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/gateway/metrics')
    })

    it('reloadConfig() sends POST to reload-config endpoint', async () => {
      mockApiFetch.mockResolvedValue({ status: 'ok', message: 'Reloaded' })
      await aiGatewayMgmtApi.reloadConfig()
      expect(mockApiFetch).toHaveBeenCalledWith('/ai-admin/gateway/reload-config', {
        method: 'POST',
      })
    })
  })
})
