// ============================================================================
// DFMiner — Per-Dialect SQL Keyword Registry
// Comprehensive keyword sets for autocomplete across Oracle, PostgreSQL,
// MySQL, T-SQL (MSSQL), and IBM Db2.
// ============================================================================

// ─── Common SQL Keywords (shared across all dialects) ────────────────────────

const COMMON_SQL = [
  // DQL
  'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'NOT', 'IN', 'EXISTS', 'BETWEEN',
  'LIKE', 'IS', 'NULL', 'AS', 'ON', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END',
  // JOINs
  'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER', 'CROSS', 'FULL', 'NATURAL',
  // Ordering & grouping
  'ORDER', 'BY', 'ASC', 'DESC', 'GROUP', 'HAVING', 'DISTINCT', 'ALL',
  // Set ops
  'UNION', 'INTERSECT', 'EXCEPT',
  // CTEs
  'WITH', 'RECURSIVE',
  // FETCH / OFFSET
  'FETCH', 'FIRST', 'ROWS', 'ONLY', 'NEXT', 'PERCENT', 'OFFSET',
  // Aggregates
  'COUNT', 'SUM', 'AVG', 'MIN', 'MAX',
  // General functions
  'COALESCE', 'NULLIF', 'CAST', 'TRIM', 'UPPER', 'LOWER', 'CONCAT',
  'REPLACE', 'SUBSTRING', 'LENGTH', 'ABS', 'ROUND', 'FLOOR', 'CEIL',
  // Window functions
  'OVER', 'PARTITION', 'ROW_NUMBER', 'RANK', 'DENSE_RANK', 'LAG', 'LEAD',
  'FIRST_VALUE', 'LAST_VALUE', 'NTILE',
  // Misc
  'CURRENT_DATE', 'CURRENT_TIMESTAMP', 'EXTRACT', 'YEAR', 'MONTH', 'DAY',
  'TRUE', 'FALSE',
]

// ─── Oracle PL/SQL ──────────────────────────────────────────────────────────

const ORACLE_KEYWORDS = [
  ...COMMON_SQL,
  // Oracle-specific
  'ROWNUM', 'ROWID', 'LEVEL', 'CONNECT_BY_ROOT', 'DUAL',
  'SYSDATE', 'SYSTIMESTAMP',
  'MINUS',
  // Null handling
  'NVL', 'NVL2', 'DECODE',
  // String
  'TO_CHAR', 'TO_DATE', 'TO_NUMBER', 'TO_TIMESTAMP',
  'SUBSTR', 'INSTR', 'INITCAP', 'LPAD', 'RPAD',
  'TRUNC',
  // Date
  'ADD_MONTHS', 'MONTHS_BETWEEN', 'LAST_DAY', 'NEXT_DAY',
  // Aggregate
  'LISTAGG', 'WITHIN GROUP',
  // Hierarchical
  'START WITH', 'CONNECT BY', 'PRIOR', 'SYS_CONNECT_BY_PATH',
  // Pivot
  'PIVOT', 'UNPIVOT',
  // Regex
  'REGEXP_LIKE', 'REGEXP_REPLACE', 'REGEXP_SUBSTR', 'REGEXP_INSTR',
  // XML
  'DBMS_XMLGEN', 'XMLELEMENT', 'XMLFOREST', 'XMLAGG', 'XMLTABLE',
  'EXTRACTVALUE', 'XMLTYPE',
  // Analytics
  'KEEP', 'RANGE', 'UNBOUNDED', 'PRECEDING', 'FOLLOWING', 'CURRENT ROW',
  // PL/SQL inline
  'FUNCTION', 'RETURN', 'DETERMINISTIC', 'PIPELINED',
  // Fusion-specific
  'EFFECTIVE_START_DATE', 'EFFECTIVE_END_DATE',
]

// ─── PostgreSQL ──────────────────────────────────────────────────────────────

const POSTGRESQL_KEYWORDS = [
  ...COMMON_SQL,
  // PostgreSQL-specific
  'LIMIT', 'ILIKE', 'RETURNING', 'LATERAL',
  'NOW', 'GENERATE_SERIES', 'STRING_AGG', 'ARRAY_AGG',
  'BOOL_AND', 'BOOL_OR',
  // Date/time
  'DATE_TRUNC', 'DATE_PART', 'AGE', 'INTERVAL',
  'CURRENT_TIME', 'LOCALTIME', 'LOCALTIMESTAMP',
  // JSON/JSONB
  'JSONB', 'JSON_BUILD_OBJECT', 'JSON_BUILD_ARRAY',
  'JSON_AGG', 'JSONB_AGG',
  'JSON_OBJECT_KEYS', 'JSONB_EACH', 'JSONB_EACH_TEXT',
  'JSONB_EXTRACT_PATH', 'JSONB_EXTRACT_PATH_TEXT',
  'TO_JSONB', 'TO_JSON',
  // Array
  'ARRAY', 'UNNEST', 'ARRAY_LENGTH', 'ARRAY_POSITION',
  // String
  'STRING_TO_ARRAY', 'ARRAY_TO_STRING',
  'INITCAP', 'LPAD', 'RPAD', 'REPEAT',
  'REGEXP_REPLACE', 'REGEXP_MATCHES',
  // PL/pgSQL anonymous block
  'DO', 'RAISE', 'NOTICE', 'EXCEPTION',
  'DECLARE', 'BEGIN',
  // Type casting
  'TEXT', 'INTEGER', 'BIGINT', 'BOOLEAN', 'NUMERIC', 'UUID',
  // Window
  'FILTER',
  // CTE
  'MATERIALIZED', 'NOT MATERIALIZED',
]

// ─── T-SQL (Microsoft SQL Server) ────────────────────────────────────────────

const MSSQL_KEYWORDS = [
  ...COMMON_SQL,
  // MSSQL-specific
  'TOP', 'NOLOCK', 'WITH',
  'GETDATE', 'SYSDATETIME', 'GETUTCDATE',
  'ISNULL', 'IIF', 'CHOOSE',
  // Date
  'DATEADD', 'DATEDIFF', 'DATEPART', 'DATENAME',
  'EOMONTH', 'DATEFROMPARTS',
  // String
  'STRING_AGG', 'CHARINDEX', 'PATINDEX', 'STUFF',
  'LEN', 'LEFT', 'RIGHT', 'REVERSE',
  'STRING_SPLIT', 'STRING_ESCAPE',
  // Type
  'TRY_CAST', 'TRY_CONVERT', 'CONVERT', 'FORMAT',
  // Apply
  'CROSS APPLY', 'OUTER APPLY',
  // JSON
  'FOR JSON', 'FOR XML', 'OPENJSON', 'JSON_VALUE', 'JSON_QUERY', 'JSON_MODIFY',
  // Identity
  'SCOPE_IDENTITY', 'IDENT_CURRENT',
  // Window
  'ROWS', 'RANGE', 'UNBOUNDED', 'PRECEDING', 'FOLLOWING',
  // CTE
  'OPTION', 'MAXRECURSION',
  // Temp
  'DECLARE', 'SET',
]

// ─── MySQL ──────────────────────────────────────────────────────────────────

const MYSQL_KEYWORDS = [
  ...COMMON_SQL,
  // MySQL-specific
  'LIMIT', 'IFNULL', 'IF',
  'NOW', 'CURDATE', 'CURTIME', 'UTC_DATE', 'UTC_TIMESTAMP',
  // String
  'GROUP_CONCAT', 'CONCAT_WS',
  'LOCATE', 'INSTR', 'SUBSTR', 'SUBSTRING_INDEX',
  'LPAD', 'RPAD', 'REVERSE',
  // Date
  'DATE_FORMAT', 'STR_TO_DATE', 'DATE_ADD', 'DATE_SUB',
  'DATEDIFF', 'TIMESTAMPDIFF', 'LAST_DAY',
  // JSON
  'JSON_EXTRACT', 'JSON_UNQUOTE', 'JSON_ARRAYAGG', 'JSON_OBJECTAGG',
  'JSON_CONTAINS', 'JSON_LENGTH', 'JSON_KEYS',
  // Regex
  'REGEXP', 'RLIKE',
  // Full text
  'MATCH', 'AGAINST', 'IN BOOLEAN MODE', 'IN NATURAL LANGUAGE MODE',
  // Hints
  'FORCE INDEX', 'USE INDEX', 'IGNORE INDEX',
  'STRAIGHT_JOIN',
  // Type
  'SIGNED', 'UNSIGNED', 'BINARY',
]

// ─── IBM Db2 ────────────────────────────────────────────────────────────────

const DB2_KEYWORDS = [
  ...COMMON_SQL,
  // Db2-specific
  'FETCH FIRST', 'ROWS ONLY',
  'VALUE', 'VALUES',
  'CURRENT DATE', 'CURRENT TIME', 'CURRENT TIMESTAMP',
  // Date/time
  'DAYS', 'MONTHS', 'YEARS', 'HOURS', 'MINUTES', 'SECONDS',
  'DATE', 'TIME', 'TIMESTAMP',
  'DAYOFWEEK', 'DAYOFYEAR', 'DAYNAME', 'MONTHNAME',
  // String
  'LISTAGG', 'STRIP', 'LOCATE', 'POSSTR',
  'LPAD', 'RPAD', 'INITCAP',
  // XML
  'XMLTABLE', 'XMLQUERY', 'XMLPARSE', 'XMLSERIALIZE',
  'XMLELEMENT', 'XMLFOREST', 'XMLAGG',
  // Aggregate
  'STDDEV', 'VARIANCE', 'CORRELATION',
  // Type
  'CLOB', 'BLOB', 'DECFLOAT', 'GRAPHIC', 'VARGRAPHIC',
  // Misc
  'LATERAL', 'TABLESAMPLE',
  'WITH UR', 'WITH CS', 'WITH RS', 'WITH RR',
  'OPTIMIZE FOR',
]

// ─── Dialect Lookup ──────────────────────────────────────────────────────────

const DIALECT_MAP: Record<string, string[]> = {
  ORACLE_FUSION: ORACLE_KEYWORDS,
  ORACLE_DB: ORACLE_KEYWORDS,
  ORACLE_EBS: ORACLE_KEYWORDS,
  POSTGRESQL: POSTGRESQL_KEYWORDS,
  MSSQL: MSSQL_KEYWORDS,
  MYSQL: MYSQL_KEYWORDS,
  DB2: DB2_KEYWORDS,
}

/**
 * Returns the appropriate keyword set for the given connector type.
 * Falls back to COMMON_SQL for unknown dialects.
 */
export function getKeywordsForDialect(connectorType: string | undefined): string[] {
  if (!connectorType) return ORACLE_KEYWORDS // default (Oracle Fusion)
  return DIALECT_MAP[connectorType] ?? COMMON_SQL
}
