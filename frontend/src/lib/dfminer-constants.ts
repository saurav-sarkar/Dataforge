// ============================================================================
// DFMiner — Constants for BIP multi-datasource UX
// Maps data source identifiers to labels, colors, and allowed module codes.
// ============================================================================

/** Human-readable labels for BIP data sources */
export const DATA_SOURCE_LABELS: Record<string, string> = {
  ApplicationDB_FSCM: 'FSCM',
  ApplicationDB_HCM: 'HCM',
  ApplicationDB_CRM: 'CRM',
}

/** Tailwind badge classes per data source */
export const DATA_SOURCE_COLORS: Record<string, string> = {
  ApplicationDB_FSCM: 'border-blue-400/50 text-blue-400',
  ApplicationDB_HCM: 'border-purple-400/50 text-purple-400',
  ApplicationDB_CRM: 'border-amber-400/50 text-amber-400',
}

/** Module codes that belong to each data source */
export const DATA_SOURCE_MODULES: Record<string, string[]> = {
  ApplicationDB_FSCM: [
    'PO', 'AP', 'AR', 'GL', 'FA', 'CE', 'PAY', 'TAX', 'INV', 'OM',
    'FND', 'PIM', 'SCM', 'RCV', 'OKC', 'FUN', 'COST', 'PRICE', 'PROC', 'WF', 'PLAN',
  ],
  ApplicationDB_HCM: ['HCM'],
  ApplicationDB_CRM: ['CRM'],
}

/** Extract hostname from a pod URL for grouping connections */
export function extractPodHost(podUrl: string): string {
  try {
    return new URL(podUrl).hostname
  } catch {
    return podUrl
  }
}

// ============================================================================
// Multi-Source Connector Constants
// ============================================================================

/** Human-readable labels for connector types */
export const CONNECTOR_TYPE_LABELS: Record<string, string> = {
  ORACLE_FUSION: 'Oracle Fusion Cloud',
  ORACLE_DB: 'Oracle Database',
  MSSQL: 'Microsoft SQL Server',
  POSTGRESQL: 'PostgreSQL',
  MYSQL: 'MySQL',
  DB2: 'IBM Db2',
  ORACLE_EBS: 'Oracle E-Business Suite',
  SAP_ECC: 'SAP ECC',
  SALESFORCE: 'Salesforce',
  WORKDAY: 'Workday',
  DYNAMICS365: 'Dynamics 365',
  QUICKBOOKS: 'QuickBooks',
  GOLDMINE: 'GoldMine',
}

/** Tailwind badge classes per connector type */
export const CONNECTOR_TYPE_COLORS: Record<string, string> = {
  ORACLE_FUSION: 'border-red-400/50 text-red-400',
  ORACLE_DB: 'border-red-500/50 text-red-500',
  MSSQL: 'border-blue-500/50 text-blue-500',
  POSTGRESQL: 'border-sky-400/50 text-sky-400',
  MYSQL: 'border-orange-400/50 text-orange-400',
  DB2: 'border-green-500/50 text-green-500',
  ORACLE_EBS: 'border-red-300/50 text-red-300',
  SAP_ECC: 'border-yellow-400/50 text-yellow-400',
  SALESFORCE: 'border-cyan-400/50 text-cyan-400',
  WORKDAY: 'border-indigo-400/50 text-indigo-400',
  DYNAMICS365: 'border-violet-400/50 text-violet-400',
  QUICKBOOKS: 'border-emerald-400/50 text-emerald-400',
  GOLDMINE: 'border-amber-500/50 text-amber-500',
}

/** Default adapter types per connector type */
export const CONNECTOR_ADAPTER_MAP: Record<string, string> = {
  ORACLE_FUSION: 'BIP_SOAP',
  ORACLE_DB: 'JDBC',
  MSSQL: 'JDBC',
  POSTGRESQL: 'JDBC',
  MYSQL: 'JDBC',
  DB2: 'JDBC',
  ORACLE_EBS: 'JDBC',
  SAP_ECC: 'RFC_BAPI',
  SALESFORCE: 'REST_API',
  WORKDAY: 'REST_API',
  DYNAMICS365: 'ODATA',
  QUICKBOOKS: 'REST_API',
  GOLDMINE: 'ODBC',
}

/** Default ports per connector type */
export const CONNECTOR_DEFAULT_PORTS: Record<string, number> = {
  ORACLE_DB: 1521,
  MSSQL: 1433,
  POSTGRESQL: 5432,
  MYSQL: 3306,
  DB2: 50000,
  ORACLE_EBS: 1521,
}

/** Seed pack domain labels */
export const DOMAIN_LABELS: Record<string, string> = {
  PROCUREMENT: 'Procurement',
  RECEIVABLES: 'Receivables',
  HCM: 'Human Capital Management',
  FINANCIALS: 'Financials',
  INVENTORY: 'Inventory',
  SALES: 'Sales',
}

/** Seed pack category labels */
export const CATEGORY_LABELS: Record<string, string> = {
  MASTER: 'Master Data',
  TRANSACTION: 'Transactions',
  SETUP: 'Setup/Config',
  REFERENCE: 'Reference',
}
