/**
 * Generate Word Document: DataForgeAI Supplier Load User Guide
 * ──────────────────────────────────────────────────────────────
 * Reads screenshots from e2e/screenshots/supplier-load-guide/
 * and generates a comprehensive .docx user guide.
 *
 * Run: node e2e/scripts/generate-supplier-load-guide.mjs
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  Document, Packer, Paragraph, TextRun, ImageRun,
  HeadingLevel, AlignmentType, PageBreak, BorderStyle,
  Table, TableRow, TableCell, WidthType, ShadingType,
  TableBorders, Header, Footer, PageNumber, NumberFormat,
  TabStopPosition, TabStopType, convertInchesToTwip,
} from 'docx';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const SCREENSHOTS_DIR = path.resolve(__dirname, '..', 'screenshots', 'supplier-load-guide');
const OUTPUT_PATH = path.resolve(__dirname, '..', '..', '..', 'docs', 'DataForgeAI_Supplier_Load_User_Guide.docx');

// ─── Screenshot metadata with descriptions ───────────────────────────────────

const GUIDE_SECTIONS = [
  {
    step: 1,
    title: 'Step 1: Create a New Project',
    overview: `Navigate to the Projects page and create a new project. The project defines the scope of the data migration and links all subsequent activities (waves, business units, file uploads, mappings, and load executions) to a single organizational unit.

Every project targets one or more Oracle Fusion Cloud ERP systems. When creating a project, you must select the target ERP system (e.g., "Oracle Fusion Cloud") to ensure the correct endpoints, entity types, and API configurations are available downstream.`,
    screenshots: [
      { file: '01-step01-projects-page.png', caption: 'Navigate to the Projects page from the sidebar. This page lists all existing projects and allows you to create new ones.' },
      { file: '02-step01-new-project-dialog-empty.png', caption: 'Click the "New Project" button to open the Create Project dialog.' },
      { file: '03-step01-new-project-dialog-filled.png', caption: 'Fill in the project details: Project Name, Client, Description, and select the target ERP system checkbox (Oracle Fusion Cloud). All fields are required.' },
      { file: '04-step01-project-created.png', caption: 'After clicking "Create Project", the project appears in the project list. The project is created in "Draft" status and must be activated before use.' },
    ],
  },
  {
    step: 2,
    title: 'Step 2: Create Wave, Business Unit, and Assign Scope',
    overview: `Projects are organized into Waves (migration phases) and Business Units (BU\'s). Each wave defines a time-bound scope of work, and BU\'s represent organizational divisions within the client.

The scope assignment links BU\'s and Entity Types to a wave. For supplier migration, the entity type is "SUPPLIER_MASTER". This assignment determines which data objects are in scope for this wave and which BU\'s participate.

**Hierarchy:** Project > Wave > BU\'s > Entity Types`,
    screenshots: [
      { file: '05-step02-project-detail.png', caption: 'Click on the project name to open the project detail view. This page has tabs for Waves, BU\'s, Settings, and more.' },
      { file: '06-step02-waves-tab.png', caption: 'Click the "Waves" tab to manage migration waves for this project.' },
      { file: '07-step02-create-wave-dialog-filled.png', caption: 'Click "Add Wave" and fill in the Wave Code, Wave Name, and planned start/end dates. Click "Create" to save.' },
      { file: '08-step02-wave-created.png', caption: 'The wave is now visible in the waves list.' },
      { file: '09-step02-bus-tab.png', caption: 'Switch to the "BU\'s" tab to manage Business Units for this project.' },
      { file: '10-step02-create-bu-dialog-filled.png', caption: 'Click "Add BU" and enter the BU Code and Name. Click "Create" to save.' },
      { file: '11-step02-bu-created.png', caption: 'The Business Unit is now listed under the project.' },
      { file: '12-step02-wave-detail.png', caption: 'Go back to the Waves tab and click on the wave name to open the wave detail view.' },
      { file: '13-step02-scope-tab.png', caption: 'Click the "Scope" tab within the wave detail to manage BU and entity type assignments.' },
      { file: '14-step02-assign-bu-dialog.png', caption: 'Click "Assign BU" to open the assignment dialog. Available BU\'s from the project are listed.' },
      { file: '15-step02-bu-selected.png', caption: 'Select the BU to assign to this wave by clicking on it.' },
      { file: '16-step02-bu-assigned.png', caption: 'After clicking "Assign", the BU appears in the scope panel.' },
      { file: '17-step02-assign-entity-dialog.png', caption: 'Click "Assign Entity" to open the entity type assignment dialog. Entity types are filtered by the project\'s target ERP system.' },
      { file: '18-step02-entity-selected.png', caption: 'Select "SUPPLIER_MASTER" from the list. This is the entity type for supplier data migration.' },
      { file: '19-step02-entity-assigned.png', caption: 'The entity type is now assigned to the wave scope. Both BU and SUPPLIER_MASTER entity are visible in the scope view.' },
    ],
  },
  {
    step: 3,
    title: 'Step 3: Add Oracle Fusion Credential & Test Connection',
    overview: `Before loading data to Oracle Fusion, you must configure the connection credentials. DataForgeAI stores Oracle Fusion instance credentials (URL, username, password, environment) securely and allows you to test the connection before proceeding.

The connection test verifies that the credentials are valid and the Oracle Fusion REST API is accessible. Once verified, you can fetch available endpoints from the Oracle instance.

**Oracle Fusion REST API Base URL:** \`https://<instance>.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05\`

**Authentication:** Basic Auth (username:password encoded as Base64)

**Required Role:** Supplier Manager (\`ORA_PO_SUPPLIER_MANAGER_JOB\`) for full CRUD on supplier records via REST.`,
    screenshots: [
      { file: '20-step03-settings-tab.png', caption: 'In the project detail view, click the "Settings" tab to manage Oracle Fusion instance credentials.' },
      { file: '21-step03-add-credential-dialog-empty.png', caption: 'Click "Add Credential" to open the Oracle Fusion Instance Credential dialog.' },
      { file: '22-step03-add-credential-dialog-filled.png', caption: 'Fill in the Config Name, Instance URL, Environment (TEST/PROD), Username, and Password. All fields are required.' },
      { file: '23-step03-credential-created.png', caption: 'After clicking "Create Instance", the credential is listed under Settings. The "Test" button becomes available.' },
      { file: '24-step03-connection-testing.png', caption: 'Click the "Test" button to verify the connection. The system sends a test request to the Oracle Fusion REST API.' },
      { file: '25-step03-connection-tested-success.png', caption: 'A successful connection test shows the "Fetch Endpoints" button, confirming the Oracle Fusion instance is reachable with the provided credentials.' },
    ],
  },
  {
    step: 4,
    title: 'Step 4: Upload Source Data File (EBS_Vendor_Listing.xlsx)',
    overview: `Navigate to the Data Pipeline and upload the source data file. The Data Pipeline is the central workflow engine in DataForgeAI, organized into stages: Acquire > Transform > Map > Load > Recon.

During the Acquire stage, you upload source data files and associate them with a Wave, BU, and Entity Type. The file is stored in MinIO (S3-compatible object storage) and registered in the file catalog.

**Supported formats:** .xlsx, .csv, .json
**Maximum file size:** Configurable (default 100MB)`,
    screenshots: [
      { file: '26-step04-pipeline-acquire-file-management.png', caption: 'Navigate to Data Pipeline from the sidebar. Select your project in the context bar, then click the "Acquire" stage and the "File Management" sub-tab.' },
      { file: '27-step04-upload-dialog-empty.png', caption: 'Click "Upload Files" to open the upload dialog. The dialog has a file picker and dropdowns for Wave, BU, and Entity Type.' },
      { file: '28-step04-file-selected.png', caption: 'Select the source file (EBS_Vendor_Listing.xlsx) from your local filesystem. The filename appears in the dialog.' },
      { file: '29-step04-wave-selected.png', caption: 'Select the Wave from the dropdown. BU and Entity Type dropdowns cascade based on the wave\'s scope assignments.' },
      { file: '30-step04-upload-form-complete.png', caption: 'All fields are filled: File, Wave, BU, and Entity Type (Supplier Master). Click "Upload" to start the upload.' },
      { file: '31-step04-file-uploaded-visible.png', caption: 'After upload completes, the file appears in the File Management list with its metadata (filename, entity type, upload date, status).' },
    ],
  },
  {
    step: 5,
    title: 'Step 5: Qualify the Source File',
    overview: `Data qualification (profiling) analyzes the uploaded file to assess data quality, completeness, and readiness for migration. The qualification engine runs as an asynchronous Celery task and produces a readiness score.

**Readiness Score:** A percentage (0-100%) indicating how ready the data is for migration. Scores below the threshold result in a "BLOCKED" decision.

**Qualification checks include:**
- Column completeness (% of non-null values)
- Data type consistency
- Duplicate detection
- Required field coverage
- Value distribution analysis

If the file is BLOCKED, you can still accept it for the next phase by providing a justification reason. This allows you to proceed with imperfect data while documenting the decision for audit purposes.`,
    screenshots: [
      { file: '32-step05-data-profiling-tab.png', caption: 'Navigate to Data Pipeline > Acquire > Data Profiling. Your uploaded file is listed here.' },
      { file: '33-step05-before-qualify.png', caption: 'The "Qualify All" button triggers data profiling for all unqualified files in the list.' },
      { file: '34-step05-qualification-in-progress.png', caption: 'Qualification runs as an asynchronous Celery background task. The UI shows the processing status.' },
      { file: '35-step05-qualification-complete.png', caption: 'Qualification is complete. The readiness score, decision (BLOCKED/READY), and column-level statistics are displayed.' },
    ],
  },
  {
    step: 6,
    title: 'Step 6: Accept & Promote to Source Table',
    overview: `If the qualification decision is "BLOCKED" (readiness below threshold), you must explicitly accept the file before promotion. This is a governance decision that is audit-logged.

**Promotion** converts the raw file data into a structured source table in the Client Data database. The source table:
- Creates a PostgreSQL table with all columns as TEXT (preserving raw data)
- Loads all rows from the file
- Registers the table in the source_table_definitions registry
- Records the row count and schema metadata

The source table name follows the pattern: \`src_YYMMDD_<hash>_<entity>_batch_YYYYMMDD_HHMMSS_v1\``,
    screenshots: [
      { file: '36-step06-qualification-report-expanded.png', caption: 'Click on the file row to expand the qualification report. The "Accept for Next Phase" button is visible in the report action bar.' },
      { file: '37-step06-accept-dialog-filled.png', caption: 'Click "Accept for Next Phase" to open the acceptance dialog. Enter a justification reason (required for audit trail) and click "Confirm".' },
      { file: '38-step06-decision-overridden.png', caption: 'The decision is now overridden to "READY_FOR_LOAD". The page refreshes to reflect the updated status.' },
      { file: '39-step06-promote-button-visible.png', caption: 'The "Promote" button is now enabled on the file row, indicating the file is ready for promotion to a source table.' },
      { file: '40-step06-promote-dialog.png', caption: 'Click "Promote" to open the promotion confirmation dialog. Click "Promote" to start the source table generation.' },
      { file: '41-step06-promotion-initiated.png', caption: 'Promotion runs as an asynchronous Celery task. The source table is being created in the Client Data database.' },
      { file: '42-step06-promotion-complete.png', caption: 'Promotion is complete. The source table has been created with 1,227 rows of vendor data.' },
    ],
  },
  {
    step: 7,
    title: 'Step 7: View Source Table Data',
    overview: `After promotion, you can view the source table data in a full-screen data grid. This allows you to inspect the raw data before proceeding with transformation and mapping.

The data grid (OracleDataGrid) supports:
- Column sorting and filtering
- Row-level transpose view (RecordDetailDrawer)
- Full-screen mode
- Export to Excel/CSV`,
    screenshots: [
      { file: '43-step07-source-tables-tab.png', caption: 'Navigate to Data Pipeline > Acquire > Source Tables. The promoted source table is listed with its metadata.' },
      { file: '44-step07-source-table-data-view.png', caption: 'Click the "View Data" button (eye icon) to open the source table data in the OracleDataGrid. All 1,227 vendor records are visible.' },
    ],
  },
  {
    step: 8,
    title: 'Step 8: Run Data Rules (Transform Stage)',
    overview: `The Transform stage allows you to apply data quality rules to the source data. Rules can cleanse, standardize, and enrich data before mapping.

**Rule types include:**
- Data cleansing (trim whitespace, standardize case)
- Value validation (against lookup lists)
- Cross-field validation
- Transformation expressions

**Note:** If no rules are configured for the SUPPLIER_MASTER entity type, the "Run Rules" button will not appear, and you can skip directly to the Map stage.`,
    screenshots: [
      { file: '45-step08-transform-rules-tab.png', caption: 'Navigate to Data Pipeline > Transform > Rules. If no rules are configured for SUPPLIER_MASTER, the tab shows an empty state. Proceed to the next step.' },
    ],
  },
  {
    step: 9,
    title: 'Step 9: Endpoint Discovery & Load Table Generation',
    overview: `Before mapping source data to Oracle Fusion, you must discover the target API endpoint and generate a load table that mirrors the Oracle REST API schema.

**Endpoint Discovery** connects to the Oracle Fusion REST API and retrieves the schema definition for the supplier endpoint. This includes all fields, their data types, required/optional flags, and nested object structures.

**Load Table Generation** creates a PostgreSQL table in the Client Data database that matches the Oracle REST API schema. This load table becomes the target for field mapping and is used to stage data before sending it to Oracle.

**Oracle Supplier REST API Hierarchy:**
\`\`\`
Supplier (Header)
    |-- Address
    |-- Contact
    |       |-- Contact Address
    |-- Site
            |-- Site Assignment
\`\`\`

The primary endpoint for creating suppliers is \`POST /fscmRestApi/resources/11.13.18.05/suppliers\` with required fields: Supplier (name), TaxOrganizationType, and BusinessRelationship.`,
    screenshots: [
      { file: '46-step09-endpoint-discovery-page.png', caption: 'Navigate to Endpoint Discovery from the sidebar. This page shows all discovered Oracle Fusion REST API endpoints organized by module.' },
      { file: '47-step09-endpoint-search-supplier.png', caption: 'Search for "Supplier" in the search box. The endpoint tree filters to show matching endpoints.' },
      { file: '48-step09-supplier-endpoint-selected.png', caption: 'Click on the "Supplier REST Create" endpoint (FIN_SUPPLIER_REST_CREATE) to view its details, including the API path and available operations.' },
      { file: '49-step09-before-extract-schema.png', caption: 'Click the "Schema" tab, then click "Extract Schema" to fetch the schema definition from Oracle Fusion. This connects to the live Oracle instance.' },
      { file: '50-step09-schema-extracted.png', caption: 'Schema extraction complete. The endpoint schema shows all available fields (80+ fields for the supplier endpoint).' },
      { file: '51-step09-load-table-tab.png', caption: 'Switch to the "Load Table" tab to generate the load table from the extracted schema.' },
      { file: '52-step09-before-generate-load-table.png', caption: 'Click "Generate Load Table" to create a PostgreSQL table that mirrors the Oracle REST API schema.' },
      { file: '53-step09-load-table-generated.png', caption: 'Load table generated successfully. The table name follows the pattern: load_fin_supplier_rest_create_v1.' },
    ],
  },
  {
    step: 10,
    title: 'Step 10: Review Reference Tables',
    overview: `Reference tables provide lookup data used during mapping and load execution. They can be created by DFMiner queries, imported from Excel, or generated by the system during load execution (response capture tables).

At this stage, there may be no reference tables yet. They will be populated after load execution (Step 13) when Oracle Fusion response data is captured.`,
    screenshots: [
      { file: '54-step10-reference-table-manager.png', caption: 'Navigate to Reference Table Manager from the sidebar. Select your project to view any existing reference tables. At this stage, the list may be empty.' },
    ],
  },
  {
    step: 11,
    title: 'Step 11: Create Schema Mapping & Auto-Map Fields',
    overview: `Schema Mapping is the core transformation step that links source data fields to target Oracle Fusion API fields. A mapping defines which source columns feed into which Oracle fields.

**Mapping creation requires:**
- A mapping name
- A source table (from Step 6)
- A load table (from Step 9)

**Auto-Map** uses intelligent name matching and synonyms to automatically map fields where source and target names are similar (e.g., "vendor_name" -> "Supplier").

**Constant Mappings** allow you to set fixed values for required Oracle fields that don't have corresponding source columns (e.g., BusinessRelationship = "Spend Authorized", TaxOrganizationType = "Corporation").

After auto-mapping, you can manually adjust individual field mappings in the field mapping grid.`,
    screenshots: [
      { file: '55-step11-pipeline-map-stage.png', caption: 'Navigate to Data Pipeline > Map. The Schema Mapping canvas shows the mapping toolbar and field mapping grid.' },
      { file: '56-step11-mapping-selector-dropdown.png', caption: 'Click the mapping selector dropdown in the toolbar, then click "+ Create New Mapping" to create a new mapping definition.' },
      { file: '57-step11-create-mapping-dialog-empty.png', caption: 'The Create Mapping dialog opens. Enter a mapping name and select the source and load tables from the dropdowns.' },
      { file: '58-step11-source-table-dropdown.png', caption: 'Click the "Source Table" dropdown and select the promoted source table from Step 6.' },
      { file: '59-step11-source-table-selected.png', caption: 'Source table selected. Now select the load table.' },
      { file: '60-step11-load-table-dropdown.png', caption: 'Click the "Load Table" dropdown and select "Fin Supplier Rest Create" — the load table generated in Step 9.' },
    ],
  },
  {
    step: 12,
    title: 'Step 12: Lock Mapping & Execute Transformation',
    overview: `After field mappings are configured, you must lock the mapping to prevent further changes, then execute the mapping transformation.

**Lock** freezes the mapping definition so no accidental changes can be made during execution. The lock icon in the toolbar toggles between locked (amber padlock) and unlocked states.

**Execute** runs the mapping transformation as an asynchronous Celery task. It reads all rows from the source table, applies the field mappings (including auto-mapped fields and constants), and writes the transformed data into the load table.

**Execution output:**
- Records transformed: Total rows successfully mapped
- Records failed: Rows that could not be mapped (missing required fields)
- Load table populated with mapped data ready for Oracle Fusion

*Note: Screenshots for this step are captured during the full E2E test run.*`,
    screenshots: [],
  },
  {
    step: 13,
    title: 'Step 13: Load Supplier Records to Oracle Fusion',
    overview: `The Load stage sends mapped records from the load table to Oracle Fusion via REST API. DataForgeAI's Load Orchestration UI allows you to select how many records to load and monitors the execution in real-time.

**Load Orchestration Flow:**
1. Select the project, Oracle endpoint, and load table
2. Set the number of records to load (e.g., 1 for testing)
3. Click "Execute" to start the load
4. DataForgeAI sends POST requests to the Oracle Fusion REST API for each record
5. Responses are captured and stored in response tables

**Oracle Supplier Create API:**
\`POST /fscmRestApi/resources/11.13.18.05/suppliers\`

**Required fields:**
| Field | Example Value |
|-------|--------------|
| Supplier | "TPI CORPORATION" |
| TaxOrganizationType | "Corporation" |
| BusinessRelationship | "Spend Authorized" |

**Oracle Supplier Data Hierarchy (for full migration):**
\`\`\`
Supplier (Header) ........... POST /suppliers
    |-- Address ............. POST /suppliers/{id}/child/addresses
    |-- Contact ............. POST /suppliers/{id}/child/contacts
    |       |-- Contact Address  POST .../contacts/{id}/child/addresses
    |-- Site ................ POST /suppliers/{id}/child/sites
            |-- Site Assignment  GET/PATCH .../sites/{id}/child/assignments
\`\`\`

Each resource depends on its parent — you must create the Supplier header before adding addresses, sites, or contacts. Site Assignments are auto-generated by Oracle when a Site is created.

**Duplicate handling:** If a supplier already exists in Oracle (error code POZ-2130594), the system logs the duplicate and continues without failing the execution.

*Note: Screenshots for this step are captured during the full E2E test run.*`,
    screenshots: [],
  },
];

// ─── Build Document ──────────────────────────────────────────────────────────

async function buildDocument() {
  const children = [];

  // ── Title Page ──
  children.push(
    new Paragraph({ spacing: { before: 4000 } }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
      children: [new TextRun({ text: 'DataForgeAI', size: 72, bold: true, color: '1a365d' })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 400 },
      children: [new TextRun({ text: 'Supplier Load — Step-by-Step User Guide', size: 36, color: '2d3748' })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
      children: [new TextRun({ text: 'EBS Vendor Data → Oracle Fusion Cloud (Procurement Module)', size: 24, color: '4a5568', italics: true })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 600 },
      children: [new TextRun({ text: `Generated: ${new Date().toISOString().slice(0, 10)}`, size: 20, color: '718096' })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
      children: [new TextRun({ text: 'DataForge AI — Intelligent Data Conversion & Governance Workbench', size: 20, color: '718096' })],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  );

  // ── Table of Contents ──
  children.push(
    new Paragraph({
      heading: HeadingLevel.HEADING_1,
      spacing: { after: 300 },
      children: [new TextRun({ text: 'Table of Contents', bold: true, size: 32, color: '1a365d' })],
    }),
  );

  for (const section of GUIDE_SECTIONS) {
    children.push(
      new Paragraph({
        spacing: { after: 100 },
        indent: { left: 200 },
        children: [new TextRun({ text: section.title, size: 22, color: '2d3748' })],
      }),
    );
  }

  // Add appendix entries
  children.push(
    new Paragraph({
      spacing: { after: 100 },
      indent: { left: 200 },
      children: [new TextRun({ text: 'Appendix A: Oracle Fusion Supplier REST API Reference', size: 22, color: '2d3748' })],
    }),
    new Paragraph({
      spacing: { after: 100 },
      indent: { left: 200 },
      children: [new TextRun({ text: 'Appendix B: Prerequisites & System Requirements', size: 22, color: '2d3748' })],
    }),
  );

  children.push(new Paragraph({ children: [new PageBreak()] }));

  // ── Introduction ──
  children.push(
    new Paragraph({
      heading: HeadingLevel.HEADING_1,
      spacing: { after: 200 },
      children: [new TextRun({ text: 'Introduction', bold: true, size: 32, color: '1a365d' })],
    }),
    new Paragraph({
      spacing: { after: 200 },
      children: [new TextRun({
        text: 'This guide walks you through the complete process of loading supplier data from an EBS (E-Business Suite) vendor listing into Oracle Fusion Cloud using the DataForgeAI platform. The process follows the Data Pipeline stages: Acquire, Transform, Map, and Load.',
        size: 22,
      })],
    }),
    new Paragraph({
      spacing: { after: 200 },
      children: [new TextRun({
        text: 'DataForgeAI automates the data conversion lifecycle — from file upload and profiling through schema mapping and REST API execution — while maintaining full audit trails and governance controls.',
        size: 22,
      })],
    }),
    new Paragraph({
      spacing: { after: 200 },
      children: [
        new TextRun({ text: 'Pipeline Stages: ', size: 22, bold: true }),
        new TextRun({ text: 'Acquire (upload & profile) → Transform (cleanse & rules) → Map (schema mapping) → Load (Oracle Fusion REST) → Recon (reconciliation)', size: 22 }),
      ],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  );

  // ── Step Sections ──
  for (const section of GUIDE_SECTIONS) {
    // Section heading
    children.push(
      new Paragraph({
        heading: HeadingLevel.HEADING_1,
        spacing: { before: 200, after: 200 },
        children: [new TextRun({ text: section.title, bold: true, size: 32, color: '1a365d' })],
      }),
    );

    // Overview text — split by paragraphs
    const overviewParagraphs = section.overview.split('\n\n');
    for (const para of overviewParagraphs) {
      if (para.startsWith('```')) {
        // Code block
        const codeContent = para.replace(/```[a-z]*/g, '').trim();
        children.push(
          new Paragraph({
            spacing: { before: 100, after: 100 },
            shading: { type: ShadingType.SOLID, color: 'f7fafc' },
            indent: { left: 400 },
            children: [new TextRun({ text: codeContent, size: 18, font: 'Consolas' })],
          }),
        );
      } else if (para.startsWith('|')) {
        // Table-like content — render as formatted text
        const lines = para.split('\n').filter(l => l.trim() && !l.startsWith('|--'));
        for (const line of lines) {
          children.push(
            new Paragraph({
              spacing: { after: 40 },
              indent: { left: 400 },
              children: [new TextRun({ text: line, size: 18, font: 'Consolas' })],
            }),
          );
        }
      } else if (para.startsWith('**') && para.includes(':')) {
        // Bold label with description
        const parts = para.split('\n');
        for (const part of parts) {
          const boldMatch = part.match(/^\*\*(.+?)\*\*\s*(.*)/);
          if (boldMatch) {
            children.push(
              new Paragraph({
                spacing: { after: 80 },
                children: [
                  new TextRun({ text: boldMatch[1], size: 22, bold: true }),
                  new TextRun({ text: ' ' + boldMatch[2], size: 22 }),
                ],
              }),
            );
          } else if (part.startsWith('- ')) {
            children.push(
              new Paragraph({
                spacing: { after: 40 },
                indent: { left: 400 },
                bullet: { level: 0 },
                children: [new TextRun({ text: part.replace(/^- /, ''), size: 22 })],
              }),
            );
          } else {
            children.push(
              new Paragraph({
                spacing: { after: 80 },
                children: [new TextRun({ text: part, size: 22 })],
              }),
            );
          }
        }
      } else {
        // Regular paragraph (strip markdown bold/italic/backtick markers)
        const cleanText = para
          .replace(/\*\*(.+?)\*\*/g, '$1')
          .replace(/`(.+?)`/g, '$1')
          .replace(/\\`/g, '`');
        children.push(
          new Paragraph({
            spacing: { after: 200 },
            children: [new TextRun({ text: cleanText, size: 22 })],
          }),
        );
      }
    }

    // Screenshots
    for (const ss of section.screenshots) {
      const imgPath = path.join(SCREENSHOTS_DIR, ss.file);
      if (!fs.existsSync(imgPath)) {
        console.warn(`  [WARN] Screenshot not found: ${ss.file}`);
        continue;
      }

      const imgData = fs.readFileSync(imgPath);

      // Add screenshot image (scale to ~6.5 inches wide, keeping aspect ratio)
      children.push(
        new Paragraph({
          spacing: { before: 200, after: 100 },
          alignment: AlignmentType.CENTER,
          children: [
            new ImageRun({
              data: imgData,
              transformation: { width: 680, height: 383 },  // 16:9 at ~680px
              type: 'png',
            }),
          ],
        }),
      );

      // Caption
      children.push(
        new Paragraph({
          spacing: { after: 300 },
          alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: ss.caption, size: 20, italics: true, color: '4a5568' })],
        }),
      );
    }

    // Page break between steps
    if (section.step < GUIDE_SECTIONS.length) {
      children.push(new Paragraph({ children: [new PageBreak()] }));
    }
  }

  // ── Appendix A: Oracle REST API Reference ──
  children.push(
    new Paragraph({ children: [new PageBreak()] }),
    new Paragraph({
      heading: HeadingLevel.HEADING_1,
      spacing: { after: 200 },
      children: [new TextRun({ text: 'Appendix A: Oracle Fusion Supplier REST API Reference', bold: true, size: 32, color: '1a365d' })],
    }),
    new Paragraph({
      spacing: { after: 200 },
      children: [new TextRun({
        text: 'The Oracle Fusion Supplier REST API follows a strict parent-to-child hierarchy. Each resource depends on the one above it.',
        size: 22,
      })],
    }),
  );

  // API Sequence table
  const apiRows = [
    ['Step', 'Action', 'Method', 'Endpoint', 'Output Key'],
    ['1', 'Create Supplier header', 'POST', '/suppliers', 'SupplierId'],
    ['2', 'Add Supplier Address', 'POST', '/suppliers/{id}/child/addresses', 'SupplierAddressId'],
    ['3', 'Create Procurement Site', 'POST', '/suppliers/{id}/child/sites', 'SupplierSiteId'],
    ['4', 'Verify Site Assignment', 'GET', '.../sites/{id}/child/assignments', 'AssignmentId'],
    ['5', 'Update Site Assignment', 'PATCH', '.../assignments/{AssignmentId}', '—'],
    ['6', 'Add Supplier Contact', 'POST', '/suppliers/{id}/child/contacts', 'SupplierContactId'],
    ['7', 'Link Contact to Address', 'POST', '.../contacts/{id}/child/addresses', 'ContactAddressId'],
  ];

  for (const row of apiRows) {
    const isHeader = row[0] === 'Step';
    children.push(
      new Paragraph({
        spacing: { after: 40 },
        shading: isHeader ? { type: ShadingType.SOLID, color: 'e2e8f0' } : undefined,
        children: [
          new TextRun({ text: `${row[0].padEnd(6)} ${row[1].padEnd(30)} ${row[2].padEnd(8)} ${row[3].padEnd(45)} ${row[4]}`, size: 18, font: 'Consolas', bold: isHeader }),
        ],
      }),
    );
  }

  children.push(
    new Paragraph({ spacing: { before: 200, after: 200 }, children: [new TextRun({ text: 'Endpoint Validation Summary', size: 24, bold: true, color: '2d3748' })] }),
    new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: 'All 25 supplier REST API endpoints have been validated against the TEST environment. Results: 25/25 endpoints accessible (HTTP 200/201/204).', size: 22 })] }),
  );

  // Role matrix
  children.push(
    new Paragraph({ spacing: { before: 200, after: 200 }, children: [new TextRun({ text: 'Required Oracle Roles', size: 24, bold: true, color: '2d3748' })] }),
  );

  const roles = [
    ['Supplier Manager', 'ORA_PO_SUPPLIER_MANAGER_JOB', 'Full CRUD on suppliers, addresses, sites, contacts via REST'],
    ['Supplier Administrator', 'ORA_PO_SUPPLIER_ADMINISTRATOR_JOB', 'All Supplier Manager access + approval and duplicate resolution'],
    ['AP Manager', 'ORA_AP_ACCOUNTS_PAYABLE_MANAGER_JOB', 'Full AP transaction management + read supplier data'],
    ['AP Supervisor', 'ORA_AP_ACCOUNTS_PAYABLE_SUPERVISOR_JOB', 'All AP access + bulk supplier import (FBDI)'],
  ];

  for (const [name, code, desc] of roles) {
    children.push(
      new Paragraph({
        spacing: { after: 80 },
        indent: { left: 200 },
        children: [
          new TextRun({ text: `${name} `, size: 22, bold: true }),
          new TextRun({ text: `(${code})`, size: 18, font: 'Consolas', color: '718096' }),
        ],
      }),
      new Paragraph({
        spacing: { after: 120 },
        indent: { left: 400 },
        children: [new TextRun({ text: desc, size: 20, color: '4a5568' })],
      }),
    );
  }

  // ── Appendix B: Prerequisites ──
  children.push(
    new Paragraph({ children: [new PageBreak()] }),
    new Paragraph({
      heading: HeadingLevel.HEADING_1,
      spacing: { after: 200 },
      children: [new TextRun({ text: 'Appendix B: Prerequisites & System Requirements', bold: true, size: 32, color: '1a365d' })],
    }),
  );

  const prereqs = [
    ['DataForgeAI Stack', 'Docker Compose stack running: API (port 8000), Frontend (port 3001), PostgreSQL, Redis, MinIO, Celery workers'],
    ['Oracle Fusion Access', 'Valid credentials with Supplier Manager role on the target Oracle Fusion Cloud instance'],
    ['Source Data File', 'EBS_Vendor_Listing.xlsx or equivalent supplier/vendor extract from the source ERP system'],
    ['Browser', 'Chrome (recommended), Edge, or Firefox with JavaScript enabled'],
    ['Network', 'Access to Oracle Fusion Cloud REST API (HTTPS, port 443) from the DataForgeAI server'],
  ];

  for (const [title, desc] of prereqs) {
    children.push(
      new Paragraph({
        spacing: { after: 60 },
        children: [new TextRun({ text: title, size: 22, bold: true })],
      }),
      new Paragraph({
        spacing: { after: 200 },
        indent: { left: 400 },
        children: [new TextRun({ text: desc, size: 22 })],
      }),
    );
  }

  // ── Build Document ──
  const doc = new Document({
    creator: 'DataForgeAI',
    title: 'DataForgeAI — Supplier Load User Guide',
    description: 'Step-by-step guide for loading supplier data from EBS to Oracle Fusion Cloud using DataForgeAI',
    sections: [{
      properties: {
        page: {
          margin: {
            top: convertInchesToTwip(0.75),
            bottom: convertInchesToTwip(0.75),
            left: convertInchesToTwip(1),
            right: convertInchesToTwip(1),
          },
        },
      },
      headers: {
        default: new Header({
          children: [
            new Paragraph({
              alignment: AlignmentType.RIGHT,
              children: [new TextRun({ text: 'DataForgeAI — Supplier Load User Guide', size: 16, color: '718096', italics: true })],
            }),
          ],
        }),
      },
      footers: {
        default: new Footer({
          children: [
            new Paragraph({
              alignment: AlignmentType.CENTER,
              children: [
                new TextRun({ text: 'Page ', size: 16, color: '718096' }),
                new TextRun({ children: [PageNumber.CURRENT], size: 16, color: '718096' }),
                new TextRun({ text: ' of ', size: 16, color: '718096' }),
                new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: '718096' }),
              ],
            }),
          ],
        }),
      },
      children,
    }],
  });

  const buffer = await Packer.toBuffer(doc);
  fs.writeFileSync(OUTPUT_PATH, buffer);
  console.log(`\nWord document generated: ${OUTPUT_PATH}`);
  console.log(`  Size: ${(buffer.length / 1024).toFixed(1)} KB`);
  console.log(`  Screenshots: ${GUIDE_SECTIONS.reduce((sum, s) => sum + s.screenshots.length, 0)}`);
  console.log(`  Sections: ${GUIDE_SECTIONS.length}`);
}

buildDocument().catch((e) => {
  console.error('Failed to generate document:', e);
  process.exit(1);
});
