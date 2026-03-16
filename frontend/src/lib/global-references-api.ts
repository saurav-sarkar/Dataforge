/**
 * Global Reference Data API client.
 *
 * Read-only access to ref_global_* tables (Platform DB).
 * Uses the shared `api` instance pattern.
 */

import { api } from './api';

// ── Types ──────────────────────────────────────────────────────────────

export interface GlobalRefTableInfo {
  table_name: string;
  display_name: string;
  row_count: number;
  natural_key: string;
  description: string;
}

export interface GlobalRefTablesResponse {
  tables: GlobalRefTableInfo[];
}

export interface GlobalRefDataResponse {
  table_name: string;
  total: number;
  skip: number;
  limit: number;
  columns: string[];
  rows: Record<string, unknown>[];
}

export interface GlobalRefSearchResponse {
  table_name: string;
  query: string;
  total: number;
  columns: string[];
  rows: Record<string, unknown>[];
}

export interface CountryResponse {
  id: string;
  country_code_a2: string;
  country_code_a3: string;
  numeric_code: string | null;
  country_name: string;
  official_name: string | null;
  region: string | null;
  sub_region: string | null;
  intermediate_region: string | null;
  capital: string | null;
  currency_code: string | null;
  dialing_code: string | null;
  tld: string | null;
  oracle_territory_code: string | null;
  address_style: string | null;
  is_eu_member: boolean;
  is_un_member: boolean;
  is_independent: boolean;
  developed_status: string | null;
  primary_language_code: string | null;
  is_active: boolean;
}

export interface CurrencyResponse {
  id: string;
  currency_code: string;
  numeric_code: string | null;
  currency_name: string;
  minor_unit: number | null;
  symbol: string | null;
  used_by_countries: string | null;
  is_active: boolean;
}

export interface SubdivisionResponse {
  id: string;
  subdivision_code: string;
  country_code_a2: string;
  subdivision_name: string;
  subdivision_type: string | null;
  oracle_state_code: string | null;
  is_active: boolean;
}

export interface SubdivisionListResponse {
  country_code: string;
  total: number;
  items: SubdivisionResponse[];
}

export interface ValidationRequest {
  country_code: string;
  postal_code?: string;
  tax_id_type?: string;
  tax_id_value?: string;
  phone_number?: string;
}

export interface ValidationResponse {
  valid: boolean;
  country_code: string;
  value: string;
  expected_format: string | null;
  regex_used: string | null;
  message: string;
}

// ── API client ─────────────────────────────────────────────────────────

const BASE = '/api/v1/global-references';

export const globalReferencesApi = {
  /** List all available global reference tables with row counts */
  listTables: async (): Promise<GlobalRefTablesResponse> => {
    const { data } = await api.get<GlobalRefTablesResponse>(`${BASE}/tables`);
    return data;
  },

  /** Get paginated data from a global reference table */
  getTableData: async (
    tableName: string,
    params: { skip?: number; limit?: number; active_only?: boolean } = {},
  ): Promise<GlobalRefDataResponse> => {
    const qs = new URLSearchParams();
    if (params.skip !== undefined) qs.set('skip', String(params.skip));
    if (params.limit !== undefined) qs.set('limit', String(params.limit));
    if (params.active_only !== undefined) qs.set('active_only', String(params.active_only));
    const q = qs.toString();
    const { data } = await api.get<GlobalRefDataResponse>(
      `${BASE}/${tableName}/data${q ? `?${q}` : ''}`,
    );
    return data;
  },

  /** Search a global reference table */
  searchTable: async (
    tableName: string,
    query: string,
    limit = 50,
  ): Promise<GlobalRefSearchResponse> => {
    const qs = new URLSearchParams({ q: query, limit: String(limit) });
    const { data } = await api.get<GlobalRefSearchResponse>(
      `${BASE}/${tableName}/search?${qs.toString()}`,
    );
    return data;
  },

  /** Get country by ISO alpha-2 code */
  getCountry: async (code: string): Promise<CountryResponse> => {
    const { data } = await api.get<CountryResponse>(`${BASE}/countries/${code}`);
    return data;
  },

  /** Get currency by ISO 4217 code */
  getCurrency: async (code: string): Promise<CurrencyResponse> => {
    const { data } = await api.get<CurrencyResponse>(`${BASE}/currencies/${code}`);
    return data;
  },

  /** Get subdivisions for a country */
  getSubdivisions: async (countryCode: string): Promise<SubdivisionListResponse> => {
    const { data } = await api.get<SubdivisionListResponse>(
      `${BASE}/subdivisions/${countryCode}`,
    );
    return data;
  },

  /** Validate postal code */
  validatePostalCode: async (
    countryCode: string,
    postalCode: string,
  ): Promise<ValidationResponse> => {
    const { data } = await api.post<ValidationResponse>(`${BASE}/validate/postal-code`, {
      country_code: countryCode,
      postal_code: postalCode,
    });
    return data;
  },

  /** Validate tax ID */
  validateTaxId: async (
    countryCode: string,
    taxIdType: string,
    taxIdValue: string,
  ): Promise<ValidationResponse> => {
    const { data } = await api.post<ValidationResponse>(`${BASE}/validate/tax-id`, {
      country_code: countryCode,
      tax_id_type: taxIdType,
      tax_id_value: taxIdValue,
    });
    return data;
  },

  /** Validate phone number */
  validatePhone: async (
    countryCode: string,
    phoneNumber: string,
  ): Promise<ValidationResponse> => {
    const { data } = await api.post<ValidationResponse>(`${BASE}/validate/phone`, {
      country_code: countryCode,
      phone_number: phoneNumber,
    });
    return data;
  },
};
