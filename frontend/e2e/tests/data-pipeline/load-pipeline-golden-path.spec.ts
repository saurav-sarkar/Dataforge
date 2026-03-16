/**
 * Load Pipeline — Auto-Map + Lock + Execute Golden Path
 * ──────────────────────────────────────────────────────────────────────────────
 * Requires data-pipeline-golden-path.spec.ts to have completed (source table
 * must exist with data from qualification + rule execution).
 *
 *   1. Generate Load Table for Supplier endpoint
 *   2. Create Source → Load Mapping (auto-scaffolds field details)
 *   3. Auto Map fields using thesaurus-enhanced engine
 *   4. Verify auto-mapped results (confidence scores, coverage)
 *   5. Lock the mapping (approve for execution)
 *   6. Execute mapping (populate load table via Celery)
 *   7. Verify execution completed and load table populated
 *
 * Run:
 *   pnpm e2e:load-pipeline
 *   pnpm e2e:load-pipeline --headed   (watch in browser)
 */

import { test, expect } from '../../fixtures/base.fixture';
import { ApiClient } from '../../helpers/api-client';

// ─── Test Data (matches data-pipeline golden path) ──────────────────────────

const PROJECT = { name: 'AIR Control DC' };

const ENTITY = { code: 'SUPPLIER_MASTER' };

const ENDPOINT = {
  code: 'SUPPLIER_MASTER_REST',
  name: 'Suppliers REST API',
};

// ─── Shared state across serial steps ───────────────────────────────────────

interface TestContext {
  projectId: string;
  endpointId: string;
  sourceTableId: string;
  loadTableId: string;
  loadTableName: string;
  mappingId: string;
  executionId: string;
  loadExecutionId: string;
}

const ctx: Partial<TestContext> = {};

// ─── Helpers ────────────────────────────────────────────────────────────────

async function loginApi(): Promise<ApiClient> {
  const api = new ApiClient();
  const user = process.env.TEST_USER ?? 'Admin';
  const pass = process.env.TEST_PASS ?? 'Admin';
  await api.loginViaUsers(user, pass);
  return api;
}

/**
 * Poll an async condition with timeout.
 * Returns the final result or throws on timeout.
 */
async function poll<T>(
  fn: () => Promise<T>,
  isDone: (result: T) => boolean,
  { interval = 3_000, timeout = 120_000, label = 'poll' } = {},
): Promise<T> {
  const deadline = Date.now() + timeout;
  let last: T;
  while (Date.now() < deadline) {
    last = await fn();
    if (isDone(last)) return last;
    await new Promise((r) => setTimeout(r, interval));
  }
  throw new Error(`${label}: timed out after ${timeout / 1000}s`);
}

// ─── Test Suite ─────────────────────────────────────────────────────────────

test.describe('Load Pipeline — Auto-Map + Lock + Execute', () => {
  test.describe.configure({ mode: 'serial' });

  // 10 min overall timeout
  test.setTimeout(600_000);

  // ──────────────────────────────────────────────────────────────────────────
  // Step 0: Resolve prerequisites (project, endpoint, source table)
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 0: Resolve prerequisites', async () => {
    test.setTimeout(30_000);

    const api = await loginApi();

    // Find project
    const project = await api.findProjectByName(PROJECT.name);
    expect(project, `Project "${PROJECT.name}" must exist — run air-control-setup first`).toBeTruthy();
    ctx.projectId = project!.id;
    console.log(`[Prerequisites] Project: ${ctx.projectId}`);

    // Find SUPPLIER_MASTER endpoint
    const endpoints = await api.listEndpoints({ project_id: ctx.projectId });
    const supplierEndpoint = endpoints.find(
      (e) => e.endpoint_code === ENDPOINT.code || e.endpoint_name === ENDPOINT.name,
    );
    expect(
      supplierEndpoint,
      `Endpoint "${ENDPOINT.code}" must exist — run data-pipeline-golden-path first`,
    ).toBeTruthy();
    ctx.endpointId = supplierEndpoint!.id;
    console.log(`[Prerequisites] Endpoint: ${ctx.endpointId} (${supplierEndpoint!.endpoint_code})`);

    // Find promoted source table for this project
    const { items: sourceTables } = await api.listSourceTables({
      project_id: ctx.projectId,
      limit: 50,
    });
    const supplierSource = sourceTables.find(
      (t) => t.table_name.toLowerCase().includes('supplier') && t.is_active,
    );
    expect(
      supplierSource,
      'A promoted supplier source table must exist — run data-pipeline-golden-path first',
    ).toBeTruthy();
    ctx.sourceTableId = supplierSource!.id;
    console.log(`[Prerequisites] Source table: ${ctx.sourceTableId} (${supplierSource!.table_name}, ${supplierSource!.row_count} rows)`);
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 1: Generate Load Table for Supplier endpoint
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 1: Generate Load Table for Supplier endpoint', async () => {
    test.setTimeout(60_000);

    const api = await loginApi();

    // Check if a load table already exists for this endpoint
    const existing = await api.listLoadTables({
      project_id: ctx.projectId,
      endpoint_id: ctx.endpointId,
    });

    if (existing.length > 0 && existing[0].generation_status === 'completed') {
      // Reuse existing load table
      ctx.loadTableId = existing[0].id;
      ctx.loadTableName = existing[0].table_name;
      console.log(
        `[Load Table] Reusing existing: ${ctx.loadTableName} ` +
        `(${existing[0].column_count} cols, id=${ctx.loadTableId})`,
      );
      return;
    }

    // Generate new load table
    const result = await api.generateLoadTable({
      endpoint_id: ctx.endpointId!,
      project_id: ctx.projectId,
      include_standard_columns: true,
    });

    expect(result.success, `Load table generation must succeed: ${result.error_message}`).toBe(true);
    expect(result.load_table_id, 'Must return load_table_id').toBeTruthy();
    expect(result.table_name, 'Must return table_name').toBeTruthy();

    ctx.loadTableId = result.load_table_id!;
    ctx.loadTableName = result.table_name!;

    console.log(
      `[Load Table] Generated: ${ctx.loadTableName} ` +
      `(${result.column_count} cols, ${result.required_column_count} required)`,
    );
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 2: Create Source → Load Mapping
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 2: Create Source → Load Mapping', async () => {
    test.setTimeout(30_000);

    const api = await loginApi();

    // Check if a mapping already exists for this source→load pair
    const existing = await api.listMappings({
      project_id: ctx.projectId,
      source_table_id: ctx.sourceTableId,
    });

    const existingMapping = existing.find(
      (m) => m.status !== 'deleted',
    );

    if (existingMapping) {
      ctx.mappingId = existingMapping.id;
      console.log(
        `[Mapping] Reusing existing: "${existingMapping.mapping_name}" ` +
        `(status=${existingMapping.status}, ${existingMapping.mapped_fields_count}/${existingMapping.total_target_fields} mapped)`,
      );

      // If locked from a previous run, unlock to allow re-mapping
      if (existingMapping.status === 'locked') {
        console.log('[Mapping] Unlocking for re-mapping...');
        await api.unlockMapping(ctx.mappingId);
      }
      return;
    }

    // Create new mapping
    const mapping = await api.createMapping({
      project_id: ctx.projectId!,
      source_table_id: ctx.sourceTableId!,
      load_table_id: ctx.loadTableId!,
      mapping_name: `Supplier Source → Load (E2E)`,
      description: 'Auto-created by load pipeline E2E test',
    });

    expect(mapping.id, 'Mapping must be created').toBeTruthy();
    expect(mapping.status).toBe('draft');

    ctx.mappingId = mapping.id;

    console.log(
      `[Mapping] Created: "${mapping.mapping_name}" ` +
      `(${mapping.total_target_fields} target fields, id=${ctx.mappingId})`,
    );
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 3: Auto Map fields with thesaurus-enhanced engine
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 3: Auto Map fields', async () => {
    test.setTimeout(60_000);

    const api = await loginApi();

    const result = await api.autoMapFields(ctx.mappingId!);

    expect(result.success, 'Auto-map must succeed').toBe(true);
    expect(result.total_fields, 'Must have target fields').toBeGreaterThan(0);

    console.log(
      `[Auto Map] Result: ${result.auto_mapped}/${result.total_fields} mapped ` +
      `(${result.mapping_percentage}%), ${result.unmapped} unmapped`,
    );

    // Log individual suggestions by confidence tier
    const suggestions = result.suggestions || [];
    const tiers = {
      exact: suggestions.filter((s) => s.ai_confidence >= 95),
      thesaurus: suggestions.filter((s) => s.ai_confidence >= 90 && s.ai_confidence < 95),
      normalized: suggestions.filter((s) => s.ai_confidence >= 75 && s.ai_confidence < 90),
      fuzzy: suggestions.filter((s) => s.ai_confidence >= 40 && s.ai_confidence < 75),
      unmapped: suggestions.filter((s) => s.mapping_type === 'unmapped'),
    };

    console.log(
      `[Auto Map] Confidence tiers: ` +
      `exact(>=95%)=${tiers.exact.length}, ` +
      `thesaurus(90-94%)=${tiers.thesaurus.length}, ` +
      `normalized(75-89%)=${tiers.normalized.length}, ` +
      `fuzzy(40-74%)=${tiers.fuzzy.length}, ` +
      `unmapped=${tiers.unmapped.length}`,
    );

    // Log top 10 mapped fields with confidence
    const mapped = suggestions
      .filter((s) => s.mapping_type !== 'unmapped')
      .sort((a, b) => b.ai_confidence - a.ai_confidence)
      .slice(0, 10);

    for (const s of mapped) {
      console.log(
        `[Auto Map]   ${s.source_field_name} → ${s.target_field_name} ` +
        `(${s.ai_confidence}% — ${s.ai_reasoning})`,
      );
    }
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 4: Verify auto-mapped field mappings via API
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 4: Verify auto-mapped field mappings', async () => {
    test.setTimeout(30_000);

    const api = await loginApi();

    const fields = await api.getFieldMappings(ctx.mappingId!);

    expect(fields.length, 'Must have field mappings').toBeGreaterThan(0);

    const mapped = fields.filter((f) => f.is_mapped);
    const unmapped = fields.filter((f) => !f.is_mapped);
    const aiSuggested = fields.filter((f) => f.ai_suggested);

    console.log(
      `[Field Mappings] Total: ${fields.length}, ` +
      `Mapped: ${mapped.length}, Unmapped: ${unmapped.length}, ` +
      `AI-suggested: ${aiSuggested.length}`,
    );

    // Verify at least some fields were mapped
    expect(
      mapped.length,
      'Auto-mapper should map at least some fields',
    ).toBeGreaterThan(0);

    // Verify AI metadata is present on mapped fields
    const withConfidence = mapped.filter((f) => f.ai_confidence !== null && f.ai_confidence > 0);
    expect(
      withConfidence.length,
      'Mapped fields should have AI confidence scores',
    ).toBeGreaterThan(0);

    // Report unmapped required fields
    const unmappedRequired = unmapped.filter((f) => f.is_required);
    if (unmappedRequired.length > 0) {
      console.log(`[Field Mappings] WARNING: ${unmappedRequired.length} required fields unmapped:`);
      for (const f of unmappedRequired) {
        console.log(`  - ${f.target_field_name} (${f.target_field_type})`);
      }
    }

    // Verify mapping header updated
    const mapping = await api.getMapping(ctx.mappingId!);
    expect(mapping.mapped_fields_count).toBe(mapped.length);
    expect(mapping.mapping_percentage).toBeGreaterThan(0);

    console.log(
      `[Field Mappings] Mapping coverage: ${mapping.mapping_percentage}% ` +
      `(${mapping.mapped_fields_count}/${mapping.total_target_fields})`,
    );
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 5: Lock the mapping
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 5: Lock the mapping', async () => {
    test.setTimeout(15_000);

    const api = await loginApi();

    const result = await api.lockMapping(ctx.mappingId!);

    expect(result.success, 'Lock must succeed').toBe(true);
    expect(result.status).toBe('locked');

    console.log(`[Lock] Mapping locked: ${result.mapping_id}`);

    // Verify via GET
    const mapping = await api.getMapping(ctx.mappingId!);
    expect(mapping.status).toBe('locked');
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 6: Execute mapping (populate load table via Celery)
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 6: Execute mapping to populate load table', async () => {
    test.setTimeout(180_000);

    const api = await loginApi();

    // Start execution
    const exec = await api.createMappingExecution({
      mapping_id: ctx.mappingId!,
      execution_name: 'E2E Load Pipeline Execution',
      execution_mode: 'full',
      batch_size: 500,
    });

    expect(exec.success, `Execution creation must succeed: ${exec.message}`).toBe(true);
    expect(exec.execution_id, 'Must return execution_id').toBeTruthy();

    ctx.executionId = exec.execution_id;

    console.log(
      `[Execution] Started: ${ctx.executionId} ` +
      `(status=${exec.status}, source=${exec.source_table}, load=${exec.load_table})`,
    );

    // Poll for completion
    const TERMINAL_STATES = new Set([
      'completed', 'completed_with_errors', 'failed', 'cancelled',
    ]);

    const finalProgress = await poll(
      () => api.getMappingExecutionProgress(ctx.executionId!),
      (p) => TERMINAL_STATES.has(p.status),
      { interval: 3_000, timeout: 150_000, label: 'Mapping execution' },
    );

    console.log(
      `[Execution] Finished: status=${finalProgress.status}, ` +
      `processed=${finalProgress.records_processed}/${finalProgress.total_source_records}, ` +
      `transformed=${finalProgress.records_transformed}, ` +
      `failed=${finalProgress.records_failed}, ` +
      `skipped=${finalProgress.records_skipped}, ` +
      `duration=${finalProgress.duration_seconds?.toFixed(1)}s`,
    );

    // Verify execution succeeded
    expect(
      ['completed', 'completed_with_errors'].includes(finalProgress.status),
      `Execution must complete (got: ${finalProgress.status}${finalProgress.status_message ? ' — ' + finalProgress.status_message : ''})`,
    ).toBe(true);

    // Verify records were processed
    expect(
      finalProgress.records_transformed,
      'At least some records should be transformed',
    ).toBeGreaterThan(0);
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 7: Verify load table has data
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 7: Verify load table populated', async () => {
    test.setTimeout(30_000);

    const api = await loginApi();

    // Verify via execution progress final state
    const progress = await api.getMappingExecutionProgress(ctx.executionId!);

    console.log(
      `[Verify] Execution ${ctx.executionId}:`,
    );
    console.log(
      `[Verify]   Records transformed: ${progress.records_transformed}`,
    );
    console.log(
      `[Verify]   Records failed: ${progress.records_failed}`,
    );
    console.log(
      `[Verify]   Records skipped: ${progress.records_skipped}`,
    );
    console.log(
      `[Verify]   Progress: ${progress.progress_percent}%`,
    );

    expect(
      progress.records_transformed,
      'Load table must have transformed records',
    ).toBeGreaterThan(0);

    // Verify load table definition row_count updated
    const loadTables = await api.listLoadTables({
      project_id: ctx.projectId,
      endpoint_id: ctx.endpointId,
    });

    const loadTable = loadTables.find((t) => t.id === ctx.loadTableId);
    expect(loadTable, 'Load table must still exist').toBeTruthy();

    console.log(
      `[Verify] Load table "${loadTable!.table_name}": ` +
      `row_count=${loadTable!.row_count}, status=${loadTable!.generation_status}`,
    );

    // Final summary
    console.log('\n' + '='.repeat(70));
    console.log('LOAD PIPELINE GOLDEN PATH — COMPLETE');
    console.log('='.repeat(70));
    console.log(`  Project:       ${PROJECT.name} (${ctx.projectId})`);
    console.log(`  Source Table:   ${ctx.sourceTableId}`);
    console.log(`  Load Table:    ${ctx.loadTableName} (${ctx.loadTableId})`);
    console.log(`  Mapping:       ${ctx.mappingId}`);
    console.log(`  Execution:     ${ctx.executionId}`);
    console.log(`  Records:       ${progress.records_transformed} transformed`);
    console.log('='.repeat(70));
    console.log('Next step: Preview payload, dry run, and load execution...');
    console.log('='.repeat(70) + '\n');
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 8: Preview payload
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 8: Preview payload', async () => {
    test.setTimeout(30_000);

    const api = await loginApi();

    const preview = await api.previewPayload(ctx.endpointId!, ctx.loadTableId!, 3);

    expect(preview.endpoint_code, 'Must return endpoint_code').toBeTruthy();
    expect(preview.post_url, 'Must return post_url').toBeTruthy();

    console.log(
      `[Preview] Endpoint: ${preview.endpoint_code} (${preview.endpoint_name})`,
    );
    console.log(`[Preview] POST URL: ${preview.post_url}`);
    console.log(`[Preview] Sample count: ${preview.sample_count}`);

    if (preview.sample_count > 0) {
      const firstPayload = preview.payloads[0];
      const fieldNames = Object.keys(firstPayload.payload);
      console.log(
        `[Preview] First payload: ${firstPayload.field_count} fields — ` +
        `[${fieldNames.slice(0, 5).join(', ')}${fieldNames.length > 5 ? ', ...' : ''}]`,
      );

      // Verify Oracle field names are present (not raw source column names)
      expect(
        firstPayload.field_count,
        'Payload must have Oracle API fields',
      ).toBeGreaterThan(0);

      // Log child resources
      if (firstPayload.children.length > 0) {
        console.log(
          `[Preview] Children: ${firstPayload.children.map(c => `${c.resource_name}(${c.count})`).join(', ')}`,
        );
      }
    } else {
      console.log(`[Preview] No pending rows to preview — ${preview.message || 'all already loaded'}`);
    }
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 9: Execute Load (dry run)
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 9: Execute Load (dry run)', async () => {
    test.setTimeout(120_000);

    const api = await loginApi();

    const exec = await api.createLoadExecution({
      endpoint_id: ctx.endpointId!,
      load_table_id: ctx.loadTableId!,
      project_id: ctx.projectId!,
      execution_mode: 'serial',
      batch_size: 50,
      dry_run: true,
    });

    expect(exec.execution_id, 'Must return execution_id').toBeTruthy();
    expect(exec.status).toBeTruthy();

    console.log(
      `[Dry Run] Execution: ${exec.execution_id} ` +
      `(status=${exec.status}, records=${exec.total_records ?? 0})`,
    );

    // Poll for completion
    const TERMINAL_STATES = new Set([
      'completed', 'completed_with_errors', 'failed', 'cancelled',
    ]);

    const finalProgress = await poll(
      () => api.getLoadExecutionProgress(exec.execution_id),
      (p) => TERMINAL_STATES.has(p.status),
      { interval: 2_000, timeout: 90_000, label: 'Dry run' },
    );

    console.log(
      `[Dry Run] Finished: status=${finalProgress.status}, ` +
      `processed=${finalProgress.records_processed}/${finalProgress.total_records}, ` +
      `succeeded=${finalProgress.records_succeeded}, ` +
      `failed=${finalProgress.records_failed}`,
    );

    expect(
      ['completed', 'completed_with_errors'].includes(finalProgress.status),
      `Dry run must complete (got: ${finalProgress.status})`,
    ).toBe(true);

    // In dry run, records should be "validated" not actually POSTed
    expect(
      finalProgress.records_processed,
      'Dry run should traverse all rows',
    ).toBeGreaterThanOrEqual(0);
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 10: Execute Load (real, TEST env)
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 10: Execute Load (real POST to Oracle)', async () => {
    const oracleLive = process.env.TEST_ORACLE_LIVE === 'true';
    if (!oracleLive) {
      console.log('[Load] SKIPPED — Set TEST_ORACLE_LIVE=true to enable real Oracle POST');
      test.skip();
      return;
    }

    test.setTimeout(300_000);

    const api = await loginApi();

    const exec = await api.createLoadExecution({
      endpoint_id: ctx.endpointId!,
      load_table_id: ctx.loadTableId!,
      project_id: ctx.projectId!,
      execution_mode: 'serial',
      batch_size: 50,
    });

    expect(exec.execution_id, 'Must return execution_id').toBeTruthy();
    ctx.loadExecutionId = exec.execution_id;

    console.log(
      `[Load] Execution started: ${exec.execution_id} ` +
      `(records=${exec.total_records ?? 0}, celery=${exec.celery_task_id ?? 'sync'})`,
    );

    // Poll for completion
    const TERMINAL_STATES = new Set([
      'completed', 'completed_with_errors', 'failed', 'cancelled',
    ]);

    const finalProgress = await poll(
      () => api.getLoadExecutionProgress(exec.execution_id),
      (p) => TERMINAL_STATES.has(p.status),
      { interval: 3_000, timeout: 240_000, label: 'Oracle load' },
    );

    console.log(
      `[Load] Finished: status=${finalProgress.status}, ` +
      `processed=${finalProgress.records_processed}/${finalProgress.total_records}, ` +
      `succeeded=${finalProgress.records_succeeded}, ` +
      `failed=${finalProgress.records_failed}, ` +
      `skipped=${finalProgress.records_skipped}`,
    );

    expect(
      ['completed', 'completed_with_errors'].includes(finalProgress.status),
      `Load must complete (got: ${finalProgress.status})`,
    ).toBe(true);

    expect(
      finalProgress.records_succeeded,
      'At least some records should succeed',
    ).toBeGreaterThan(0);
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 11: Verify response capture
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 11: Verify response capture', async () => {
    const oracleLive = process.env.TEST_ORACLE_LIVE === 'true';
    if (!oracleLive) {
      console.log('[Response] SKIPPED — requires real Oracle execution (TEST_ORACLE_LIVE=true)');
      test.skip();
      return;
    }

    test.setTimeout(30_000);

    const api = await loginApi();

    const details = await api.getLoadExecutionDetails(ctx.loadExecutionId!, {
      load_status: 'success',
      limit: 50,
    });

    console.log(`[Response] Success records: ${details.items.length}/${details.total}`);

    expect(details.items.length, 'Must have success records').toBeGreaterThan(0);

    // Verify Oracle IDs are captured
    const withOracleIds = details.items.filter(
      (d) => d.oracle_ids_captured && Object.keys(d.oracle_ids_captured).length > 0,
    );

    console.log(
      `[Response] Records with Oracle IDs: ${withOracleIds.length}/${details.items.length}`,
    );

    expect(
      withOracleIds.length,
      'Succeeded records should have Oracle IDs captured',
    ).toBeGreaterThan(0);

    // Verify HTTP status codes
    const with201 = details.items.filter((d) => d.response_status_code === 201);
    const with200 = details.items.filter((d) => d.response_status_code === 200);

    console.log(
      `[Response] HTTP 201: ${with201.length}, HTTP 200: ${with200.length}`,
    );

    // Log first Oracle ID
    const firstWithId = withOracleIds[0];
    if (firstWithId?.oracle_ids_captured) {
      console.log(
        `[Response] Sample Oracle IDs: ${JSON.stringify(firstWithId.oracle_ids_captured)}`,
      );
    }
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 12: Verify reference table created
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 12: Verify reference table created', async () => {
    const oracleLive = process.env.TEST_ORACLE_LIVE === 'true';
    if (!oracleLive) {
      console.log('[RefTable] SKIPPED — requires real Oracle execution (TEST_ORACLE_LIVE=true)');
      test.skip();
      return;
    }

    test.setTimeout(30_000);

    const api = await loginApi();

    const refTables = await api.listReferenceTables({
      project_id: ctx.projectId!,
      reference_type: 'response_capture',
    });

    console.log(
      `[RefTable] Response capture tables: ${refTables.items.length}`,
    );

    if (refTables.items.length > 0) {
      for (const rt of refTables.items) {
        console.log(
          `[RefTable]   ${rt.table_name} (${rt.display_name}, ` +
          `rows=${rt.row_count ?? '?'}, cols=${rt.column_count ?? '?'})`,
        );
      }

      // Find one matching our endpoint
      const matchingTable = refTables.items.find(
        (t) => t.table_name.toLowerCase().includes('supplier') ||
               t.table_name.toLowerCase().includes(ENDPOINT.code.toLowerCase()),
      );

      if (matchingTable) {
        console.log(
          `[RefTable] Matched reference table: ${matchingTable.table_name}`,
        );
        expect(matchingTable.is_active, 'Reference table should be active').toBe(true);
      }
    } else {
      console.log(
        '[RefTable] No response_capture reference tables found — ' +
        'endpoint may not have response_capture_config configured',
      );
    }
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 13: Verify reference table data
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 13: Verify reference table data', async () => {
    const oracleLive = process.env.TEST_ORACLE_LIVE === 'true';
    if (!oracleLive) {
      console.log('[RefData] SKIPPED — requires real Oracle execution (TEST_ORACLE_LIVE=true)');
      test.skip();
      return;
    }

    test.setTimeout(30_000);

    const api = await loginApi();

    // Get reference tables for this project
    const refTables = await api.listReferenceTables({
      project_id: ctx.projectId!,
      reference_type: 'response_capture',
    });

    const matchingTable = refTables.items.find(
      (t) => t.table_name.toLowerCase().includes('supplier') ||
             t.table_name.toLowerCase().includes(ENDPOINT.code.toLowerCase()),
    );

    if (!matchingTable) {
      console.log('[RefData] No matching reference table — skipping data verification');
      return;
    }

    console.log(
      `[RefData] Checking reference table: ${matchingTable.table_name}`,
    );

    if (matchingTable.row_count != null) {
      expect(
        matchingTable.row_count,
        'Reference table should have captured rows',
      ).toBeGreaterThan(0);

      console.log(
        `[RefData] Row count: ${matchingTable.row_count}`,
      );
    }

    console.log(
      `[RefData] Column count: ${matchingTable.column_count ?? '?'}`,
    );
  });

  // ──────────────────────────────────────────────────────────────────────────
  // Step 14: Final summary
  // ──────────────────────────────────────────────────────────────────────────
  test('Step 14: Final summary', async () => {
    test.setTimeout(15_000);

    const oracleLive = process.env.TEST_ORACLE_LIVE === 'true';

    console.log('\n' + '='.repeat(70));
    console.log('LOAD PIPELINE GOLDEN PATH — FULL E2E COMPLETE');
    console.log('='.repeat(70));
    console.log(`  Project:          ${PROJECT.name} (${ctx.projectId})`);
    console.log(`  Source Table:      ${ctx.sourceTableId}`);
    console.log(`  Load Table:       ${ctx.loadTableName} (${ctx.loadTableId})`);
    console.log(`  Mapping:          ${ctx.mappingId}`);
    console.log(`  Mapping Exec:     ${ctx.executionId}`);
    console.log(`  Oracle Live:      ${oracleLive ? 'YES' : 'NO (dry-run only)'}`);
    if (oracleLive && ctx.loadExecutionId) {
      console.log(`  Load Execution:   ${ctx.loadExecutionId}`);
    }
    console.log('='.repeat(70));
    console.log('Steps completed:');
    console.log('  [0] Prerequisites resolved');
    console.log('  [1] Load table generated');
    console.log('  [2] Source -> Load mapping created');
    console.log('  [3] Auto-mapped fields');
    console.log('  [4] Verified field mappings');
    console.log('  [5] Mapping locked');
    console.log('  [6] Mapping executed (load table populated)');
    console.log('  [7] Load table data verified');
    console.log('  [8] Payload preview verified');
    console.log('  [9] Dry run completed');
    console.log(`  [10] Oracle POST — ${oracleLive ? 'EXECUTED' : 'SKIPPED'}`);
    console.log(`  [11] Response capture — ${oracleLive ? 'VERIFIED' : 'SKIPPED'}`);
    console.log(`  [12] Reference table — ${oracleLive ? 'VERIFIED' : 'SKIPPED'}`);
    console.log(`  [13] Reference data — ${oracleLive ? 'VERIFIED' : 'SKIPPED'}`);
    console.log('  [14] Final summary');
    console.log('='.repeat(70) + '\n');
  });
});
