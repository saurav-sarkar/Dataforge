import { describe, it, expect } from 'vitest'
import { aiKeys } from '../../hooks/useAIGateway'

describe('aiKeys query key structure', () => {
  it('health key is correctly structured', () => {
    expect(aiKeys.health).toEqual(['ai-gateway', 'health'])
  })

  it('providers key is correctly structured', () => {
    expect(aiKeys.providers.all).toEqual(['ai-gateway', 'providers'])
  })

  it('useCases key is correctly structured', () => {
    expect(aiKeys.useCases.all).toEqual(['ai-gateway', 'use-cases'])
  })

  it('virtualKeys keys are correctly structured', () => {
    expect(aiKeys.virtualKeys.all).toEqual(['ai-gateway', 'virtual-keys'])
    expect(aiKeys.virtualKeys.usage('vk-123')).toEqual([
      'ai-gateway', 'virtual-keys', 'usage', 'vk-123',
    ])
  })

  it('budgets key is correctly structured', () => {
    expect(aiKeys.budgets.all).toEqual(['ai-gateway', 'budgets'])
  })

  it('rateLimits key is correctly structured', () => {
    expect(aiKeys.rateLimits.all).toEqual(['ai-gateway', 'rate-limits'])
  })

  it('projectConfig keys include projectId', () => {
    const projectId = 'proj-abc-123'
    expect(aiKeys.projectConfig.detail(projectId)).toEqual([
      'ai-gateway', 'project-config', projectId,
    ])
    expect(aiKeys.projectConfig.budget(projectId)).toEqual([
      'ai-gateway', 'project-budget', projectId,
    ])
    expect(aiKeys.projectConfig.allowedModels(projectId)).toEqual([
      'ai-gateway', 'allowed-models', projectId,
    ])
  })

  it('projectConfig usage includes params', () => {
    const projectId = 'proj-1'
    expect(aiKeys.projectConfig.usage(projectId, { period: '30d' })).toEqual([
      'ai-gateway', 'project-usage', projectId, { period: '30d' },
    ])
    // Without params defaults to empty object
    expect(aiKeys.projectConfig.usage(projectId)).toEqual([
      'ai-gateway', 'project-usage', projectId, {},
    ])
  })

  it('usage keys include params with defaults', () => {
    expect(aiKeys.usage.summary()).toEqual(['ai-gateway', 'usage', 'summary', {}])
    expect(aiKeys.usage.summary({ period: '7d' })).toEqual([
      'ai-gateway', 'usage', 'summary', { period: '7d' },
    ])
    expect(aiKeys.usage.byProject({ period: '30d' })).toEqual([
      'ai-gateway', 'usage', 'by-project', { period: '30d' },
    ])
    expect(aiKeys.usage.byProvider()).toEqual(['ai-gateway', 'usage', 'by-provider', {}])
    expect(aiKeys.usage.byUseCase()).toEqual(['ai-gateway', 'usage', 'by-use-case', {}])
    expect(aiKeys.usage.byModel()).toEqual(['ai-gateway', 'usage', 'by-model', {}])
  })

  it('usage timeline key includes params', () => {
    expect(aiKeys.usage.timeline({ period: '7d', granularity: 'daily' })).toEqual([
      'ai-gateway', 'usage', 'timeline', { period: '7d', granularity: 'daily' },
    ])
  })

  it('usage logs key includes filter object', () => {
    const filters = { skip: 0, limit: 20, status: 'success' as const }
    expect(aiKeys.usage.logs(filters)).toEqual([
      'ai-gateway', 'usage', 'logs', filters,
    ])
  })

  it('usage logDetail key includes id', () => {
    expect(aiKeys.usage.logDetail('log-xyz')).toEqual([
      'ai-gateway', 'usage', 'logs', 'detail', 'log-xyz',
    ])
  })

  it('usage costForecast key includes days', () => {
    expect(aiKeys.usage.costForecast(30)).toEqual([
      'ai-gateway', 'usage', 'cost-forecast', 30,
    ])
    expect(aiKeys.usage.costForecast()).toEqual([
      'ai-gateway', 'usage', 'cost-forecast', 30,
    ])
  })

  it('modelPricing keys are correctly structured', () => {
    expect(aiKeys.modelPricing.all).toEqual(['ai-gateway', 'model-pricing'])
    expect(aiKeys.modelPricing.providers).toEqual(['ai-gateway', 'model-pricing', 'providers'])
    expect(aiKeys.modelPricing.models).toEqual(['ai-gateway', 'model-pricing', 'models'])
  })

  it('modelPricing list key includes filters', () => {
    const filters = { skip: 0, limit: 25, provider: 'openai' }
    expect(aiKeys.modelPricing.list(filters)).toEqual([
      'ai-gateway', 'model-pricing', 'list', filters,
    ])
  })

  it('costAlerts key is correctly structured', () => {
    expect(aiKeys.costAlerts.all).toEqual(['ai-gateway', 'cost-alerts'])
  })

  it('gateway metrics key is correctly structured', () => {
    expect(aiKeys.gateway.metrics).toEqual(['ai-gateway', 'gateway', 'metrics'])
  })

  it('all keys start with ai-gateway prefix', () => {
    // Check all top-level static keys
    expect(aiKeys.health[0]).toBe('ai-gateway')
    expect(aiKeys.providers.all[0]).toBe('ai-gateway')
    expect(aiKeys.useCases.all[0]).toBe('ai-gateway')
    expect(aiKeys.virtualKeys.all[0]).toBe('ai-gateway')
    expect(aiKeys.budgets.all[0]).toBe('ai-gateway')
    expect(aiKeys.rateLimits.all[0]).toBe('ai-gateway')
    expect(aiKeys.costAlerts.all[0]).toBe('ai-gateway')
    expect(aiKeys.gateway.metrics[0]).toBe('ai-gateway')
  })
})
