/**
 * File Management React Query Hooks
 * ─────────────────────────────────────────────────────────────────────────────
 * TanStack Query hooks for file catalog operations: search, detail, content
 * preview, statistics, upload, update, delete, download, and batch management.
 *
 * Pattern: Matches useWaveScope.ts (queries + mutations + toast notifications)
 *
 * File: frontend/src/hooks/useFiles.ts
 */

import { useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useToast } from './use-toast';
import {
  searchFiles,
  getFileDetail,
  getFileContent,
  getFileStatistics,
  getMinioStatus,
  getFileVersions,
  uploadFile,
  updateFile,
  deleteFile,
  downloadFile,
  getPresignedUrl,
  listBatches,
  createBatch,
  saveFileContent,
} from '@/lib/files-api';
import type {
  FileSearchRequest,
  FileUploadRequest,
  FileUpdateRequest,
  FileSaveContentRequest,
} from '@/lib/files-types';
import type { BatchCreate } from '@/lib/project-types';

// ═══════════════════════════════════════════════════════════════════════════════
// Query Keys
// ═══════════════════════════════════════════════════════════════════════════════

export const fileKeys = {
  all: ['files'] as const,
  search: (projectId: string, filters?: Partial<FileSearchRequest>) =>
    ['files', 'search', projectId, filters] as const,
  detail: (fileId: string) => ['files', 'detail', fileId] as const,
  content: (fileId: string) => ['files', 'content', fileId] as const,
  statistics: (projectId: string) => ['files', 'statistics', projectId] as const,
  versions: (fileId: string) => ['files', 'versions', fileId] as const,
  minioStatus: (fileId: string) => ['files', 'minio-status', fileId] as const,
  batches: (projectId: string, filters?: Record<string, string | undefined>) =>
    ['batches', projectId, filters] as const,
};

/** Invalidate all file-related queries for a project */
function invalidateFileQueries(
  queryClient: ReturnType<typeof useQueryClient>,
  projectId?: string,
) {
  // Invalidate all queries under the 'files' key
  queryClient.invalidateQueries({ queryKey: fileKeys.all });
  // Also invalidate batches if project is known
  if (projectId) {
    queryClient.invalidateQueries({ queryKey: ['batches', projectId] });
  }
}

// ═══════════════════════════════════════════════════════════════════════════════
// Queries
// ═══════════════════════════════════════════════════════════════════════════════

/**
 * Search files with advanced filters.
 * Wraps POST /files/search — project_id is injected automatically.
 */
export function useFileSearch(
  projectId: string | null,
  filters?: Partial<FileSearchRequest>,
) {
  return useQuery({
    queryKey: fileKeys.search(projectId ?? '', filters),
    queryFn: () =>
      searchFiles({
        project_ids: projectId ? [projectId] : undefined,
        is_latest_version: true,
        include_deleted: false,
        page: 1,
        page_size: 50,
        sort_by: 'upload_timestamp',
        sort_order: 'desc',
        ...filters,
      }),
    enabled: !!projectId,
  });
}

/** Fetch full file detail (110+ fields) for a single file. */
export function useFileDetail(fileId: string | null) {
  return useQuery({
    queryKey: fileKeys.detail(fileId ?? ''),
    queryFn: () => getFileDetail(fileId!),
    enabled: !!fileId,
  });
}

/**
 * Fetch parsed file content (JSON grid) for preview.
 * Only runs when fileId is provided — use for the Content Preview tab.
 */
export function useFileContent(
  fileId: string | null,
  params?: { version?: string; offset?: number; limit?: number },
) {
  return useQuery({
    queryKey: fileKeys.content(fileId ?? ''),
    queryFn: () => getFileContent(fileId!, params),
    enabled: !!fileId,
  });
}

/** Fetch file catalog statistics for a project (stats cards). */
export function useFileStatistics(projectId: string | null) {
  return useQuery({
    queryKey: fileKeys.statistics(projectId ?? ''),
    queryFn: () => getFileStatistics(projectId!),
    enabled: !!projectId,
    staleTime: 1000 * 60 * 2, // Cache for 2 minutes — stats don't change rapidly
  });
}

/** Fetch MinIO storage status for a file (Storage tab in detail drawer). */
export function useMinioStatus(fileId: string | null) {
  return useQuery({
    queryKey: fileKeys.minioStatus(fileId ?? ''),
    queryFn: () => getMinioStatus(fileId!),
    enabled: !!fileId,
  });
}

/** Fetch version history for a file. */
export function useFileVersions(fileId: string | null) {
  return useQuery({
    queryKey: fileKeys.versions(fileId ?? ''),
    queryFn: () => getFileVersions(fileId!),
    enabled: !!fileId,
  });
}

/** Fetch batches for a project, optionally filtered by wave/opco/entity. */
export function useBatches(
  projectId: string | null,
  filters?: {
    wave_id?: string;
    operating_company_id?: string;
    entity_type_id?: string;
  },
) {
  return useQuery({
    queryKey: fileKeys.batches(projectId ?? '', filters as any),
    queryFn: () =>
      listBatches({
        project_id: projectId!,
        ...filters,
      }),
    enabled: !!projectId,
  });
}

// ═══════════════════════════════════════════════════════════════════════════════
// Mutations
// ═══════════════════════════════════════════════════════════════════════════════

/** Upload a file with hierarchy context. Invalidates file list + stats on success. */
export function useUploadFile() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (req: FileUploadRequest) => uploadFile(req),
    onSuccess: (result) => {
      invalidateFileQueries(queryClient, result.file_id ? undefined : undefined);
      // Broad invalidation since we don't have projectId in the response easily
      queryClient.invalidateQueries({ queryKey: fileKeys.all });
      toast({
        title: 'File Uploaded',
        description: `Uploaded successfully (${result.file_size_bytes ? Math.round(result.file_size_bytes / 1024) + ' KB' : ''}).`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Upload Failed',
        description: error.message || 'Failed to upload file.',
        variant: 'destructive',
      });
    },
  });
}

/** Update file metadata. Invalidates file list + detail on success. */
export function useUpdateFile() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ fileId, data }: { fileId: string; data: FileUpdateRequest }) =>
      updateFile(fileId, data),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: fileKeys.all });
      queryClient.invalidateQueries({
        queryKey: fileKeys.detail(result.file_id),
      });
      toast({
        title: 'File Updated',
        description: 'File metadata updated successfully.',
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Update Failed',
        description: error.message || 'Failed to update file.',
        variant: 'destructive',
      });
    },
  });
}

/** Delete a file (soft or hard). Invalidates file list on success. */
export function useDeleteFile() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ fileId, hard }: { fileId: string; hard?: boolean }) =>
      deleteFile(fileId, hard),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: fileKeys.all });
      toast({
        title: 'File Deleted',
        description: 'File removed from catalog.',
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Delete Failed',
        description: error.message || 'Failed to delete file.',
        variant: 'destructive',
      });
    },
  });
}

/** Save edited file content to MinIO. Invalidates content + detail on success. */
export function useSaveFileContent() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ fileId, data }: { fileId: string; data: FileSaveContentRequest }) =>
      saveFileContent(fileId, data),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: fileKeys.content(result.file_id) });
      queryClient.invalidateQueries({ queryKey: fileKeys.detail(result.file_id) });
      queryClient.invalidateQueries({ queryKey: fileKeys.all });
      toast({
        title: 'File Saved',
        description: `${result.row_count} rows saved as ${result.version} version.`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Save Failed',
        description: error.message || 'Failed to save file content.',
        variant: 'destructive',
      });
    },
  });
}

/** Create a new batch. Invalidates batch list on success. */
export function useCreateBatch() {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (req: BatchCreate) => createBatch(req),
    onSuccess: (result) => {
      // Invalidate batches for the project
      queryClient.invalidateQueries({
        queryKey: ['batches', result.project_id],
      });
      toast({
        title: 'Batch Created',
        description: `Batch "${result.batch_name}" created.`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Batch Creation Failed',
        description: error.message || 'Failed to create batch.',
        variant: 'destructive',
      });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════════
// Utility Hooks
// ═══════════════════════════════════════════════════════════════════════════════

/**
 * Download file utility — not a query, returns a callback.
 * Fetches blob from API and triggers browser download via hidden <a> element.
 */
export function useDownloadFile() {
  const { toast } = useToast();

  const download = useCallback(
    async (fileId: string, version = 'raw') => {
      try {
        const { blob, filename } = await downloadFile(fileId, version);
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      } catch (error: any) {
        toast({
          title: 'Download Failed',
          description: error?.message || 'Failed to download file.',
          variant: 'destructive',
        });
      }
    },
    [toast],
  );

  return { download };
}

/**
 * Copy presigned URL to clipboard — not a query, returns a callback.
 * Generates a time-limited URL and copies it.
 */
export function useCopyPresignedUrl() {
  const { toast } = useToast();

  const copyUrl = useCallback(
    async (fileId: string, expiresHours = 1) => {
      try {
        const result = await getPresignedUrl(fileId, expiresHours);
        await navigator.clipboard.writeText(result.download_url);
        toast({
          title: 'URL Copied',
          description: `Download link copied (expires in ${expiresHours}h).`,
        });
      } catch (error: any) {
        toast({
          title: 'Copy Failed',
          description: error?.message || 'Failed to generate download URL.',
          variant: 'destructive',
        });
      }
    },
    [toast],
  );

  return { copyUrl };
}
