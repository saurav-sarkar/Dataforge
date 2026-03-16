/**
 * React Query hooks for Global Reference Data.
 */

import { useMutation, useQuery } from '@tanstack/react-query';
import { globalReferencesApi } from '../lib/global-references-api';

// ── Query keys ─────────────────────────────────────────────────────────

export const globalRefKeys = {
  tables: ['globalRefTables'] as const,
  tableData: (name: string, skip?: number, limit?: number) =>
    ['globalRefData', name, skip, limit] as const,
  tableSearch: (name: string, q: string) =>
    ['globalRefSearch', name, q] as const,
  country: (code: string) => ['globalRefCountry', code] as const,
  currency: (code: string) => ['globalRefCurrency', code] as const,
  subdivisions: (countryCode: string) =>
    ['globalRefSubdivisions', countryCode] as const,
};

// ── Table discovery ────────────────────────────────────────────────────

export function useGlobalRefTables() {
  return useQuery({
    queryKey: globalRefKeys.tables,
    queryFn: () => globalReferencesApi.listTables(),
    staleTime: 1000 * 60 * 30, // 30 min — rarely changes
  });
}

// ── Generic data access ────────────────────────────────────────────────

export function useGlobalRefTableData(
  tableName: string | undefined,
  skip = 0,
  limit = 100,
) {
  return useQuery({
    queryKey: globalRefKeys.tableData(tableName ?? '', skip, limit),
    queryFn: () =>
      globalReferencesApi.getTableData(tableName!, { skip, limit }),
    enabled: !!tableName,
  });
}

export function useGlobalRefSearch(
  tableName: string | undefined,
  query: string,
  limit = 50,
) {
  return useQuery({
    queryKey: globalRefKeys.tableSearch(tableName ?? '', query),
    queryFn: () => globalReferencesApi.searchTable(tableName!, query, limit),
    enabled: !!tableName && query.length >= 1,
  });
}

// ── Specific lookups ───────────────────────────────────────────────────

export function useCountry(code: string | undefined) {
  return useQuery({
    queryKey: globalRefKeys.country(code ?? ''),
    queryFn: () => globalReferencesApi.getCountry(code!),
    enabled: !!code,
  });
}

export function useCurrency(code: string | undefined) {
  return useQuery({
    queryKey: globalRefKeys.currency(code ?? ''),
    queryFn: () => globalReferencesApi.getCurrency(code!),
    enabled: !!code,
  });
}

export function useSubdivisions(countryCode: string | undefined) {
  return useQuery({
    queryKey: globalRefKeys.subdivisions(countryCode ?? ''),
    queryFn: () => globalReferencesApi.getSubdivisions(countryCode!),
    enabled: !!countryCode,
  });
}

// ── Validation mutations ───────────────────────────────────────────────

export function useValidatePostalCode() {
  return useMutation({
    mutationFn: ({
      countryCode,
      postalCode,
    }: {
      countryCode: string;
      postalCode: string;
    }) => globalReferencesApi.validatePostalCode(countryCode, postalCode),
  });
}

export function useValidateTaxId() {
  return useMutation({
    mutationFn: ({
      countryCode,
      taxIdType,
      taxIdValue,
    }: {
      countryCode: string;
      taxIdType: string;
      taxIdValue: string;
    }) =>
      globalReferencesApi.validateTaxId(countryCode, taxIdType, taxIdValue),
  });
}

export function useValidatePhone() {
  return useMutation({
    mutationFn: ({
      countryCode,
      phoneNumber,
    }: {
      countryCode: string;
      phoneNumber: string;
    }) => globalReferencesApi.validatePhone(countryCode, phoneNumber),
  });
}
