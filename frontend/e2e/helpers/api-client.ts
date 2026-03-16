/**
 * Direct API client for E2E test setup/teardown.
 * Used to create and clean up test data without going through the UI.
 */

const API_URL = process.env.API_URL ?? 'http://localhost:8000';

export class ApiClient {
  private token: string | null;

  constructor(token: string | null = null) {
    this.token = token;
  }

  private async request<T>(
    method: string,
    endpoint: string,
    body?: unknown,
  ): Promise<T> {
    const res = await fetch(`${API_URL}${endpoint}`, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });

    if (!res.ok) {
      const text = await res.text();
      throw new Error(`API ${method} ${endpoint} failed (${res.status}): ${text}`);
    }

    // Handle 204 No Content
    if (res.status === 204) return undefined as T;
    return res.json() as Promise<T>;
  }

  /**
   * Non-throwing request — returns null on failure instead of throwing.
   * Useful for cleanup operations where 404/409 are expected.
   */
  private async tryRequest<T>(
    method: string,
    endpoint: string,
    body?: unknown,
  ): Promise<T | null> {
    try {
      return await this.request<T>(method, endpoint, body);
    } catch {
      return null;
    }
  }

  // ── Auth ─────────────────────────────────────────────────────────────────

  async login(username: string, password: string): Promise<string> {
    const data = await this.request<{ access_token: string }>('POST', '/api/v1/auth/login', {
      username,
      password,
    });
    this.token = data.access_token;
    return data.access_token;
  }

  /** Login via /users/login (returns { user, token: { access_token } }). */
  async loginViaUsers(username: string, password: string): Promise<string> {
    const data = await this.request<{
      token: { access_token: string };
    }>('POST', '/api/v1/users/login', { username, password });
    this.token = data.token.access_token;
    return data.token.access_token;
  }

  // ── Projects ─────────────────────────────────────────────────────────────

  async listProjects(limit = 10) {
    return this.request<{
      items: Array<{ id: string; project_code: string; project_name: string; status?: string }>;
    }>('GET', `/api/v1/projects/?limit=${limit}`);
  }

  /** Find a project by exact name match. Returns null if not found. */
  async findProjectByName(name: string): Promise<{ id: string; status: string } | null> {
    const { items } = await this.listProjects(100);
    const match = items.find((p) => p.project_name === name);
    return match ? { id: match.id, status: match.status ?? 'active' } : null;
  }

  /** Update a project (partial update). */
  async updateProject(id: string, data: Record<string, unknown>): Promise<void> {
    await this.request('PUT', `/api/v1/projects/${id}`, data);
  }

  /** Cancel a project (set status to cancelled). */
  async cancelProject(id: string, reason: string): Promise<void> {
    await this.tryRequest('PUT', `/api/v1/projects/${id}`, {
      status: 'cancelled',
      cancellation_reason: reason,
    });
  }

  // ── Oracle Fusion Schema Extraction ──────────────────────────────────────

  /** Extract schema for an Oracle Fusion endpoint (async Celery task). */
  async extractSchema(params: {
    endpoint_url: string;
    endpoint_code: string;
    protocol: string;
    project_id: string;
  }) {
    return this.request<{
      status: string;
      celery_task_id: string | null;
      schema_id: string | null;
      endpoint_code: string;
      fields_count: number | null;
      extraction_success: boolean;
    }>('POST', '/api/v1/oracle-fusion/schemas/extract', params);
  }

  /** Get schema by endpoint code. */
  async getSchemaByEndpointCode(endpointCode: string) {
    return this.tryRequest<{
      id: string;
      endpoint_code: string;
      fields_count: number | null;
    }>('GET', `/api/v1/oracle-fusion/schemas/${endpointCode}`);
  }

  // ── Oracle Fusion Endpoints ─────────────────────────────────────────────

  async listEndpoints(params?: { project_id?: string; entity_type_id?: string }) {
    const sp = new URLSearchParams();
    if (params?.project_id) sp.set('project_id', params.project_id);
    if (params?.entity_type_id) sp.set('entity_type_id', params.entity_type_id);
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<Array<{
      id: string;
      endpoint_code: string;
      endpoint_name: string;
      entity_type_id: string | null;
      protocol: string;
      rest_endpoint_url: string | null;
      is_active: boolean;
    }>>('GET', `/api/v1/oracle-fusion/endpoints${qs}`);
  }

  async createEndpoint(data: {
    endpoint_code: string;
    endpoint_name: string;
    description?: string;
    protocol: string;
    rest_endpoint_url?: string;
    rest_method?: string;
    project_id?: string;
    erp_system_id?: string;
    clientdata_table_name?: string;
    field_mappings?: Record<string, unknown>;
    [key: string]: unknown;
  }) {
    return this.request<{
      id: string;
      endpoint_code: string;
      endpoint_name: string;
      rest_endpoint_url: string | null;
      project_id: string | null;
      [key: string]: unknown;
    }>('POST', '/api/v1/oracle-fusion/endpoints', {
      clientdata_table_name: data.clientdata_table_name || '',
      field_mappings: data.field_mappings || {},
      ...data,
    });
  }

  async updateEndpoint(id: string, data: Record<string, unknown>) {
    return this.request<Record<string, unknown>>('PUT', `/api/v1/oracle-fusion/endpoints/${id}`, data);
  }

  async deleteEndpoint(id: string) {
    return this.tryRequest<void>('DELETE', `/api/v1/oracle-fusion/endpoints/${id}`);
  }

  // ── Oracle Configs (credentials) ───────────────────────────────────────

  async listOracleConfigs(params?: { project_id?: string }) {
    const qs = params?.project_id ? `?project_id=${params.project_id}` : '';
    const data = await this.request<{
      configs: Array<{ id: string; config_name: string }>;
      total: number;
    }>('GET', `/api/v1/oracle-configs${qs}`);
    return data.configs;
  }

  async createOracleConfig(data: Record<string, unknown>) {
    return this.request<{ id: string; config_name: string; project_id: string }>('POST', '/api/v1/oracle-configs', data);
  }

  async updateOracleConfig(id: string, data: Record<string, unknown>) {
    return this.request<{ id: string; config_name: string; project_id: string }>('PUT', `/api/v1/oracle-configs/${id}`, data);
  }

  async deleteOracleConfig(id: string) {
    return this.tryRequest<void>('DELETE', `/api/v1/oracle-configs/${id}`);
  }

  // ── Waves ──────────────────────────────────────────────────────────────

  async listWaves(params?: { project_id?: string }) {
    const qs = params?.project_id ? `?project_id=${params.project_id}` : '';
    const data = await this.request<
      { items: Array<{ id: string; wave_code: string }> } | Array<{ id: string; wave_code: string }>
    >('GET', `/api/v1/waves/${qs}`);
    return Array.isArray(data) ? data : data.items;
  }

  async deleteWave(id: string) {
    return this.tryRequest<void>('DELETE', `/api/v1/waves/${id}`);
  }

  // ── Operating Companies ────────────────────────────────────────────────

  async listOpcos(params?: { project_id?: string }) {
    const qs = params?.project_id ? `?project_id=${params.project_id}` : '';
    const data = await this.request<
      { items: Array<{ id: string; opco_code: string }> } | Array<{ id: string; opco_code: string }>
    >('GET', `/api/v1/operating-companies/${qs}`);
    return Array.isArray(data) ? data : data.items;
  }

  async deleteOpco(id: string) {
    return this.tryRequest<void>('DELETE', `/api/v1/operating-companies/${id}`);
  }

  async createProject(data: {
    project_code: string;
    project_name: string;
    description?: string;
  }) {
    return this.request<{ id: string; project_code: string }>('POST', '/api/v1/projects', {
      status: 'active',
      ...data,
    });
  }

  async deleteProject(id: string) {
    return this.request<void>('DELETE', `/api/v1/projects/${id}`);
  }

  // ── Oracle Discovery ─────────────────────────────────────────────────────

  async listDiscoveryRuns(params?: { project_id?: string }) {
    const qs = params?.project_id ? `?project_id=${params.project_id}` : '';
    const data = await this.request<{
      items: Array<{ id: string; status: string }>;
    }>('GET', `/api/v1/oracle-discovery/runs${qs}`);
    return Array.isArray(data) ? data : data.items;
  }

  async cancelDiscoveryRun(id: string) {
    return this.tryRequest<void>('POST', `/api/v1/oracle-discovery/runs/${id}/cancel`);
  }

  /** Get paginated discovery results for a run. */
  async getDiscoveryResults(runId: string, params?: { limit?: number; skip?: number }) {
    const sp = new URLSearchParams();
    if (params?.limit) sp.set('limit', String(params.limit));
    if (params?.skip) sp.set('skip', String(params.skip));
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    const data = await this.request<{
      items: Array<{
        id: string;
        resource_name: string;
        resource_url: string | null;
        suggested_entity_code: string | null;
        matched_entity_type_id: string | null;
        action: string;
        discovered_child_resources: Array<Record<string, unknown>> | null;
      }>;
      total: number;
    }>('GET', `/api/v1/oracle-discovery/runs/${runId}/results${qs}`);
    return data;
  }

  /** Fetch ALL discovery results across pages (max limit per page = 500). */
  async getAllDiscoveryResults(runId: string) {
    const pageSize = 500;
    let allItems: Array<{
      id: string;
      resource_name: string;
      resource_url: string | null;
      suggested_entity_code: string | null;
      matched_entity_type_id: string | null;
      action: string;
      discovered_child_resources: Array<Record<string, unknown>> | null;
    }> = [];
    let skip = 0;
    let total = 0;

    do {
      const page = await this.getDiscoveryResults(runId, { limit: pageSize, skip });
      total = page.total;
      allItems = allItems.concat(page.items);
      skip += pageSize;
    } while (skip < total);

    return { items: allItems, total };
  }

  // ── Entity Types ────────────────────────────────────────────────────────

  /** Get an entity type by its unique code. Returns null if not found. */
  async getEntityTypeByCode(code: string) {
    return this.tryRequest<{
      id: string;
      entity_code: string;
      entity_name: string;
      erp_module_id: string | null;
      parent_entity_type_id: string | null;
      level: number;
      is_standalone: boolean;
      category: string | null;
      domain: string | null;
    }>('GET', `/api/v1/entity-types/by-code/${code}`);
  }

  /** Get direct children of an entity type. */
  async getEntityTypeChildren(parentId: string) {
    return this.request<Array<{
      id: string;
      entity_code: string;
      entity_name: string;
      level: number;
    }>>('GET', `/api/v1/entity-types/${parentId}/children`);
  }

  // ── Files ──────────────────────────────────────────────────────────────

  /** Find ALL projects matching a name (there may be cancelled copies from re-runs). */
  async findAllProjectsByName(name: string): Promise<Array<{ id: string; status: string }>> {
    const { items } = await this.listProjects(100);
    return items.filter((p) => p.project_name === name).map((p) => ({ id: p.id, status: p.status ?? 'active' }));
  }

  async searchFiles(params?: { project_id?: string; search?: string; include_deleted?: boolean }) {
    const body: Record<string, unknown> = {};
    if (params?.project_id) body.project_ids = [params.project_id];
    if (params?.search) body.search_query = params.search;
    if (params?.include_deleted) body.include_deleted = true;
    const data = await this.request<{
      files: Array<{
        file_id: string;
        original_filename: string;
      }>;
    }>('POST', '/api/v1/files/search', body);
    return data.files;
  }

  async getFileDetail(fileId: string) {
    return this.request<{
      file_id: string;
      original_filename: string;
      entity_type_id: string | null;
      entity_type_name: string | null;
    }>('GET', `/api/v1/files/${fileId}`);
  }

  async updateFile(fileId: string, data: Record<string, unknown>) {
    return this.request<Record<string, unknown>>(
      'PATCH',
      `/api/v1/files/${fileId}`,
      data,
    );
  }

  async deleteFile(fileId: string) {
    return this.tryRequest<void>('DELETE', `/api/v1/files/${fileId}?hard_delete=true`);
  }

  // ── Qualification ──────────────────────────────────────────────────────

  async getQualificationScore(fileId: string) {
    return this.tryRequest<{
      id: string;
      file_id: string;
      profile_id: string;
      entity_type_id: string;
      project_id: string;
      d1_structural_integrity: number | null;
      d2_mandatory_completeness: number | null;
      d3_domain_validity: number | null;
      d4_reference_validity: number | null;
      d5_uniqueness_duplicates: number | null;
      d6_mapping_coverage: number | null;
      d7_date_effectivity: number | null;
      d8_business_rule_compliance: number | null;
      dimension_details: Record<string, any>;
      readiness_score: number | string | null;
      confidence_score: number | string | null;
      decision: string;
      decision_reason: string | null;
      hard_blocks: Array<Record<string, any>>;
      confidence_penalties: Array<Record<string, any>>;
      weights_snapshot: Record<string, any>;
      recommended_actions: string[];
      issues_created_count: number;
      decision_override: string | null;
      scored_at: string | null;
    }>('GET', `/api/v1/qualification/score/${fileId}`);
  }

  /** Override qualification decision (e.g., BLOCKED → READY_FOR_LOAD). */
  async overrideDecision(fileId: string, decision: string, reason: string) {
    return this.request<{
      decision: string;
      decision_override: string;
    }>('PUT', `/api/v1/qualification/score/${fileId}/decision`, { decision, reason });
  }

  // ── Promotions ────────────────────────────────────────────────────────

  async listPromotions(params?: { project_id?: string }) {
    const qs = params?.project_id ? `?project_id=${params.project_id}` : '';
    const data = await this.tryRequest<{
      items: Array<{
        id: string;
        file_id: string;
        promotion_status: string;
        source_table_name: string | null;
        source_table_id: string | null;
      }>;
      total: number;
    }>('GET', `/api/v1/file-promotions${qs}`);
    return data?.items ?? [];
  }

  async getPromotionStatus(fileId: string) {
    return this.tryRequest<{
      id: string;
      file_id: string;
      promotion_status: string;
      source_table_name: string | null;
      source_table_id: string | null;
      row_count: number | null;
      column_count: number | null;
      error_message: string | null;
    }>('GET', `/api/v1/file-promotions/status/${fileId}`);
  }

  /** Promote a file to a source table (async Celery task). */
  async promoteFile(params: { file_id: string; project_id: string; entity_name: string; promoted_by?: string }) {
    return this.request<{
      id: string;
      file_id: string;
      promotion_status: string;
      task_id: string | null;
    }>('POST', '/api/v1/file-promotions/promote', {
      file_id: params.file_id,
      project_id: params.project_id,
      entity_name: params.entity_name,
      promoted_by: params.promoted_by ?? 'admin',
    });
  }

  async deletePromotion(promotionId: string) {
    return this.tryRequest<void>('DELETE', `/api/v1/file-promotions/${promotionId}`);
  }

  // ── Source Tables ─────────────────────────────────────────────────────

  async listSourceTables(params?: { project_id?: string; limit?: number }) {
    const sp = new URLSearchParams();
    if (params?.project_id) sp.set('project_id', params.project_id);
    if (params?.limit) sp.set('limit', String(params.limit));
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<{
      items: Array<{
        id: string;
        table_name: string;
        project_id: string;
        entity_type_id: string | null;
        file_catalog_id: string | null;
        original_filename: string | null;
        total_columns: number;
        row_count: number;
        is_active: boolean;
      }>;
      total: number;
    }>('GET', `/api/v1/source-tables${qs}`);
  }

  async dropSourceTable(sourceTableId: string) {
    return this.tryRequest<{ success: boolean }>('DELETE', `/api/v1/source-tables/${sourceTableId}?force=true`);
  }

  // ── Rule Execution ──────────────────────────────────────────────────

  async executeRules(data: {
    source_table_id: string;
    project_id: string;
    entity_type: string;
    executed_by?: string;
  }) {
    return this.request<{
      task_id: string;
      run_id: string | null;
      status: string;
      source_table_id: string;
      active_executions: number;
      max_concurrent: number;
      queue_position: number;
    }>('POST', '/api/v1/source-table-rules/execute', {
      executed_by: 'e2e-test',
      ...data,
    });
  }

  async getRuleExecutionStatus(taskId: string) {
    return this.request<{
      task_id: string;
      state: string;
      progress: number;
      records_processed: number;
      total_rows: number;
      total_rules: number;
      groups_completed: number;
      total_groups: number;
      step: string | null;
      result: Record<string, unknown> | null;
      error: string | null;
    }>('GET', `/api/v1/source-table-rules/status/${taskId}`);
  }

  async getRuleExecutionRuns(sourceTableId: string) {
    return this.request<{
      runs: Array<{
        id: string;
        status: string;
        entity_type: string;
        total_rules: number;
        total_rows: number;
        total_groups: number;
        groups_completed: number;
        duration_ms: number | null;
        started_at: string | null;
        completed_at: string | null;
        celery_task_id: string | null;
        error_message: string | null;
      }>;
      total: number;
    }>('GET', `/api/v1/source-table-rules/runs/${sourceTableId}`);
  }

  async getColumnSummary(runId: string) {
    return this.request<{
      run_id: string;
      columns: Array<{
        field_name: string;
        total_records: number;
        failed_count: number;
        passed_count: number;
        pass_rate: number;
        rules_applied: number;
        rules_with_failures: number;
      }>;
      total_columns_with_rules: number;
    }>('GET', `/api/v1/source-table-rules/runs/${runId}/column-summary`);
  }

  async getColumnRules(runId: string, fieldName: string) {
    return this.request<{
      run_id: string;
      field_name: string;
      rules: Array<{
        execution_id: string;
        rule_code: string;
        rule_name: string;
        rule_description: string;
        category_name: string;
        records_processed: number;
        records_passed: number;
        records_failed: number;
        records_modified: number;
        execution_status: string;
        failure_details: Array<Record<string, unknown>>;
      }>;
      total_rules: number;
    }>('GET', `/api/v1/source-table-rules/runs/${runId}/column/${encodeURIComponent(fieldName)}/rules`);
  }

  // ── Auto-Issue Creation from Rule Execution ────────────────────────────

  async createIssuesFromRun(runId: string, createdBy = 'e2e-test') {
    return this.request<{
      issues_created: number;
      issue_ids: string[];
      skipped_healthy: number;
      skipped_duplicate: number;
    }>('POST', `/api/v1/source-table-rules/runs/${runId}/create-issues?created_by=${encodeURIComponent(createdBy)}`);
  }

  // ── Issues ───────────────────────────────────────────────────────────────

  async listIssues(params?: { project_id?: string; source?: string; limit?: number }) {
    const sp = new URLSearchParams();
    if (params?.project_id) sp.set('project_id', params.project_id);
    if (params?.source) sp.set('source', params.source);
    if (params?.limit) sp.set('limit', String(params.limit));
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<{
      items: Array<{
        id: string;
        issue_number: string;
        title: string;
        status: string;
        severity: string;
        source: string;
        is_auto_generated: boolean;
        affected_fields: string[] | null;
      }>;
      total: number;
    }>('GET', `/api/v1/issues/issues${qs}`);
  }

  async createIssue(projectId: string, data: Record<string, unknown> = {}) {
    return this.request<{ id: string; issue_number: string }>('POST', '/api/v1/issues', {
      project_id: projectId,
      title: `E2E Issue ${Date.now()}`,
      description: 'Auto-created for E2E test',
      issue_type: 'data_quality',
      severity: 'medium',
      priority: 3,
      raised_by: 'e2e-test',
      source: 'manual',
      ...data,
    });
  }

  async deleteIssue(id: string) {
    return this.request<void>('DELETE', `/api/v1/issues/${id}`);
  }

  // ── Decisions ────────────────────────────────────────────────────────────

  async createDecision(projectId: string, data: Record<string, unknown> = {}) {
    return this.request<{ id: string; decision_number: string }>('POST', '/api/v1/decisions', {
      project_id: projectId,
      title: `E2E Decision ${Date.now()}`,
      description: 'Auto-created for E2E test',
      decision_type: 'business_rule',
      impact: 'medium',
      proposed_by: 'e2e-test',
      ...data,
    });
  }

  async deleteDecision(id: string) {
    return this.request<void>('DELETE', `/api/v1/decisions/${id}?deleted_by=e2e-test`);
  }

  // ── Tasks ────────────────────────────────────────────────────────────────

  async createTask(projectId: string, data: Record<string, unknown> = {}) {
    return this.request<{ id: string; task_number: string }>('POST', '/api/v1/governance-tasks', {
      project_id: projectId,
      title: `E2E Task ${Date.now()}`,
      description: 'Auto-created for E2E test',
      task_type: 'data_mapping',
      priority: 3,
      created_by: 'e2e-test',
      ...data,
    });
  }

  async deleteTask(id: string) {
    return this.request<void>('DELETE', `/api/v1/governance-tasks/${id}?deleted_by=e2e-test`);
  }

  // ── Load Tables (Table Registry) ─────────────────────────────────────────

  async generateLoadTable(data: {
    endpoint_id: string;
    project_id?: string;
    table_name_override?: string;
    include_standard_columns?: boolean;
  }) {
    return this.request<{
      success: boolean;
      load_table_id: string | null;
      table_name: string | null;
      column_count: number;
      required_column_count: number;
      generated_ddl: string | null;
      error_message: string | null;
    }>('POST', '/api/v1/oracle-fusion/table-registry/load-tables/generate', data);
  }

  async listLoadTables(params?: { project_id?: string; endpoint_id?: string }) {
    const sp = new URLSearchParams();
    if (params?.project_id) sp.set('project_id', params.project_id);
    if (params?.endpoint_id) sp.set('endpoint_id', params.endpoint_id);
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<Array<{
      id: string;
      table_name: string;
      endpoint_id: string;
      project_id: string | null;
      column_count: number;
      row_count: number;
      generation_status: string;
      is_active: boolean;
    }>>('GET', `/api/v1/oracle-fusion/table-registry/load-tables${qs}`);
  }

  // ── Mappings (Table Registry) ────────────────────────────────────────────

  async createMapping(data: {
    project_id: string;
    source_table_id: string;
    load_table_id: string;
    mapping_name: string;
    description?: string;
  }) {
    return this.request<{
      id: string;
      mapping_name: string;
      status: string;
      total_target_fields: number;
      mapped_fields_count: number;
      mapping_percentage: number;
      source_table_name: string;
      load_table_name: string;
    }>('POST', '/api/v1/oracle-fusion/table-registry/mappings', data);
  }

  async listMappings(params?: { project_id?: string; source_table_id?: string }) {
    const sp = new URLSearchParams();
    if (params?.project_id) sp.set('project_id', params.project_id);
    if (params?.source_table_id) sp.set('source_table_id', params.source_table_id);
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<Array<{
      id: string;
      mapping_name: string;
      status: string;
      source_table_name: string | null;
      load_table_name: string | null;
      total_target_fields: number;
      mapped_fields_count: number;
      mapping_percentage: number;
    }>>('GET', `/api/v1/oracle-fusion/table-registry/mappings${qs}`);
  }

  async getMapping(mappingId: string) {
    return this.request<{
      id: string;
      mapping_name: string;
      status: string;
      source_table_id: string;
      load_table_id: string;
      total_target_fields: number;
      mapped_fields_count: number;
      mapping_percentage: number;
    }>('GET', `/api/v1/oracle-fusion/table-registry/mappings/${mappingId}`);
  }

  async deleteMapping(mappingId: string) {
    return this.tryRequest<{ success: boolean }>('DELETE', `/api/v1/oracle-fusion/table-registry/mappings/${mappingId}`);
  }

  async getFieldMappings(mappingId: string) {
    return this.request<Array<{
      id: string;
      target_field_name: string;
      target_field_type: string;
      source_field_name: string | null;
      mapping_type: string;
      is_required: boolean;
      is_mapped: boolean;
      ai_suggested: boolean | null;
      ai_confidence: number | null;
      ai_reasoning: string | null;
    }>>('GET', `/api/v1/oracle-fusion/table-registry/mappings/${mappingId}/field-mappings`);
  }

  async autoMapFields(mappingId: string) {
    return this.request<{
      success: boolean;
      mapping_id: string;
      total_fields: number;
      auto_mapped: number;
      unmapped: number;
      mapping_percentage: number;
      suggestions: Array<{
        target_field_name: string;
        source_field_name: string | null;
        mapping_type: string;
        ai_confidence: number;
        ai_reasoning: string;
        ai_suggested: boolean;
      }>;
    }>('POST', `/api/v1/oracle-fusion/table-registry/mappings/${mappingId}/auto-map`);
  }

  async saveFieldMappings(mappingId: string, fieldMappings: Array<{
    target_field_name: string;
    target_field_type?: string;
    is_required?: boolean;
    mapping_type: string;
    source_field_name?: string | null;
    constant_value?: string | null;
    default_value?: string | null;
  }>) {
    return this.request<{
      success: boolean;
      total_fields: number;
      mapped_fields: number;
    }>('PUT', `/api/v1/oracle-fusion/table-registry/mappings/${mappingId}/field-mappings`, {
      field_mappings: fieldMappings,
    });
  }

  async lockMapping(mappingId: string) {
    return this.request<{
      success: boolean;
      mapping_id: string;
      status: string;
      message: string;
    }>('POST', `/api/v1/oracle-fusion/table-registry/mappings/${mappingId}/lock`);
  }

  async unlockMapping(mappingId: string) {
    return this.request<{
      success: boolean;
      mapping_id: string;
      status: string;
      message: string;
    }>('POST', `/api/v1/oracle-fusion/table-registry/mappings/${mappingId}/unlock`);
  }

  // ── Mapping Execution ─────────────────────────────────────────────────────

  async createMappingExecution(data: {
    mapping_id: string;
    execution_name?: string;
    execution_mode?: 'full' | 'incremental' | 'retry_failed' | 'preview';
    batch_size?: number;
  }) {
    return this.request<{
      success: boolean;
      execution_id: string;
      celery_task_id: string | null;
      status: string;
      message: string;
      source_table: string;
      load_table: string;
      estimated_records: number | null;
    }>('POST', '/api/v1/mapping-executions', data);
  }

  async getMappingExecutionProgress(executionId: string) {
    return this.request<{
      execution_id: string;
      status: string;
      status_message: string | null;
      total_source_records: number | null;
      records_processed: number;
      records_transformed: number;
      records_skipped: number;
      records_failed: number;
      progress_percent: number;
      current_batch: number;
      total_batches: number | null;
      started_at: string | null;
      duration_seconds: number | null;
    }>('GET', `/api/v1/mapping-executions/${executionId}/progress`);
  }

  async listMappingExecutions(params?: { mapping_id?: string; project_id?: string }) {
    const sp = new URLSearchParams();
    if (params?.mapping_id) sp.set('mapping_id', params.mapping_id);
    if (params?.project_id) sp.set('project_id', params.project_id);
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<{
      items: Array<{
        id: string;
        mapping_id: string;
        status: string;
        total_source_records: number | null;
        records_transformed: number;
        records_failed: number;
      }>;
      total: number;
    }>('GET', `/api/v1/mapping-executions${qs}`);
  }

  // ── Load Execution ─────────────────────────────────────────────────────────

  async listLoadExecutions(params?: { project_id?: string; limit?: number }) {
    const sp = new URLSearchParams();
    if (params?.project_id) sp.set('project_id', params.project_id);
    if (params?.limit) sp.set('limit', String(params.limit));
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<{
      items: Array<{
        id: string;
        status: string;
        endpoint_id: string;
        load_table_id: string;
        total_records: number | null;
        records_succeeded: number;
        records_failed: number;
        created_at: string;
      }>;
      total: number;
    }>('GET', `/api/v1/load-executions${qs}`);
  }

  async createLoadExecution(data: {
    endpoint_id: string;
    load_table_id: string;
    project_id: string;
    mapping_id?: string;
    execution_mode?: 'serial' | 'parallel';
    batch_size?: number;
    dry_run?: boolean;
    record_filter?: Record<string, unknown>;
  }) {
    return this.request<{
      execution_id: string;
      status: string;
      message: string;
      total_records: number | null;
      celery_task_id: string | null;
    }>('POST', '/api/v1/load-executions', data);
  }

  async getLoadExecutionProgress(id: string) {
    return this.request<{
      execution_id: string;
      status: string;
      total_records: number | null;
      records_processed: number;
      records_succeeded: number;
      records_failed: number;
      records_skipped: number;
      progress_percent: number;
      started_at: string | null;
      estimated_completion: string | null;
    }>('GET', `/api/v1/load-executions/${id}/progress`);
  }

  async getLoadExecutionDetails(id: string, params?: { load_status?: string; limit?: number }) {
    const sp = new URLSearchParams();
    if (params?.load_status) sp.set('load_status', params.load_status);
    if (params?.limit) sp.set('limit', String(params.limit));
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<{
      items: Array<{
        id: string;
        source_record_id: string | null;
        load_status: string;
        response_status_code: number | null;
        response_body: Record<string, unknown> | null;
        oracle_ids_captured: Record<string, string> | null;
        error_message: string | null;
        processing_time_ms: number | null;
      }>;
      total: number;
    }>('GET', `/api/v1/load-executions/${id}/details${qs}`);
  }

  async cancelLoadExecution(id: string, reason?: string) {
    return this.request<{
      id: string;
      status: string;
    }>('POST', `/api/v1/load-executions/${id}/cancel`, { reason });
  }

  async retryFailedRecords(id: string, maxRetries = 3, executionMode: 'serial' | 'parallel' = 'serial') {
    return this.request<{
      execution_id: string;
      status: string;
      message: string;
      total_records: number | null;
      celery_task_id: string | null;
    }>('POST', `/api/v1/load-executions/${id}/retry-failed`, {
      max_retries: maxRetries,
      execution_mode: executionMode,
    });
  }

  async previewPayload(endpointId: string, loadTableId: string, sampleSize = 3) {
    const qs = new URLSearchParams({
      endpoint_id: endpointId,
      load_table_id: loadTableId,
      sample_size: String(sampleSize),
    }).toString();
    return this.request<{
      endpoint_code: string;
      endpoint_name: string;
      post_url: string;
      sample_count: number;
      payloads: Array<{
        payload: Record<string, unknown>;
        field_count: number;
        children: Array<{ endpoint_code: string; resource_name: string; count: number }>;
      }>;
      message?: string;
    }>('POST', `/api/v1/load-executions/preview-payload?${qs}`);
  }

  // ── Load Orchestration ────────────────────────────────────────────────────

  async getLoadSequence(projectId: string) {
    return this.request<{
      project_id: string;
      entities: Array<{
        endpoint_id: string;
        endpoint_name: string;
        entity_name: string;
        load_table_id: string | null;
        load_table_name: string | null;
        load_sequence: number;
        pending_records: number;
        total_records: number;
        mapping_approved: boolean;
        sign_off_status: string;
      }>;
      total: number;
    }>('GET', `/api/v1/load-orchestrations/sequence?project_id=${projectId}`);
  }

  async startOrchestration(data: {
    project_id: string;
    execution_mode?: 'serial' | 'parallel';
    batch_size?: number;
    dry_run?: boolean;
  }) {
    return this.request<{
      orchestration_id: string;
      project_id: string;
      total_entities: number;
      status: string;
      celery_task_id?: string;
    }>('POST', '/api/v1/load-orchestrations', data);
  }

  async getOrchestrationStatus(id: string) {
    return this.request<{
      orchestration_id: string;
      status: string;
      total_entities: number;
      completed_entities: number;
      failed_entities: number;
      entity_statuses: Array<{
        endpoint_id: string;
        endpoint_name: string;
        status: string;
        records_processed?: number;
        records_succeeded?: number;
        records_failed?: number;
        total_records?: number;
        error_message?: string;
      }>;
    }>('GET', `/api/v1/load-orchestrations/${id}/status`);
  }

  // ── Reference Tables ─────────────────────────────────────────────────────

  // ── Schema Extraction ────────────────────────────────────────────────────

  async extractSchema(data: {
    endpoint_url: string;
    protocol: string;
    endpoint_code: string;
    project_id?: string;
  }) {
    return this.request<{
      schema_id: string | null;
      endpoint_code: string;
      status: string;
      message: string;
      celery_task_id: string | null;
    }>('POST', '/api/v1/oracle-fusion/schemas/extract', data);
  }

  async getSchema(endpointCode: string) {
    return this.request<{
      id: string;
      endpoint_code: string;
      fields: Record<string, unknown> | null;
      extraction_success: boolean;
      extraction_timestamp: string | null;
    }>('GET', `/api/v1/oracle-fusion/schemas/${endpointCode}`);
  }

  // ── Reference Tables ─────────────────────────────────────────────────────

  async listReferenceTables(params?: { project_id?: string; reference_type?: string }) {
    const sp = new URLSearchParams();
    if (params?.project_id) sp.set('project_id', params.project_id);
    if (params?.reference_type) sp.set('reference_type', params.reference_type);
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<Array<{
      id: string;
      table_name: string;
      display_name: string;
      reference_type: string;
      row_count: number | null;
      column_count: number | null;
      is_active: boolean;
    }>>('GET', `/api/v1/oracle-fusion/table-registry/reference-data/tables${qs}`);
  }

  async queryReferenceTableData(referenceTableId: string, params?: { limit?: number; offset?: number }) {
    const sp = new URLSearchParams();
    if (params?.limit) sp.set('limit', String(params.limit));
    if (params?.offset) sp.set('offset', String(params.offset));
    const qs = sp.toString() ? `?${sp.toString()}` : '';
    return this.request<{
      table_name: string;
      total_rows: number;
      columns: string[];
      rows: Array<Record<string, unknown>>;
    }>('GET', `/api/v1/oracle-fusion/table-registry/reference-data/tables/${referenceTableId}/data${qs}`);
  }
}
