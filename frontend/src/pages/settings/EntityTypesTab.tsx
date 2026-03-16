// ─── Entity Types Tab ──────────────────────────────────────────────────
// frontend/src/pages/settings/EntityTypesTab.tsx
//
// Full CRUD management for global entity_types catalog.
// Features:
//   - Paginated list with domain/level filtering
//   - Create / Edit dialog
//   - Tree view toggle (parent → children hierarchy)
//   - Delete with confirmation
//   - Domain chips (PROCUREMENT, HCM, FINANCIALS, RECEIVABLES)
//
// API endpoints (already exist, no backend changes needed):
//   GET    /api/v1/entity-types/            → listEntityTypes
//   POST   /api/v1/entity-types/            → createEntityType
//   GET    /api/v1/entity-types/{id}        → getEntityType
//   PUT    /api/v1/entity-types/{id}        → updateEntityType
//   DELETE /api/v1/entity-types/{id}        → deleteEntityType
//   GET    /api/v1/entity-types/hierarchy   → getEntityTypeTree
//
// Design doc ref: Section 7.1 — moved from Project tabs to Settings
// ────────────────────────────────────────────────────────────────────────

import React, { useState, useMemo, useCallback } from 'react';
import type { SelectChangeEvent } from '@mui/material';
import {
  Box,
  Button,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Skeleton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  TextField,
  Tooltip,
  Typography,
  Alert,
  Switch,
  FormControlLabel,
  Collapse,
  InputAdornment,
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  AccountTree as TreeIcon,
  ViewList as ListIcon,
  Search as SearchIcon,
  ExpandMore as ExpandIcon,
  ChevronRight as CollapseIcon,
  SubdirectoryArrowRight as ChildIcon,
} from '@mui/icons-material';
import {
  useEntityTypeList,
  useEntityTypeTree,
  useCreateEntityType,
  useUpdateEntityType,
  useDeleteEntityType,
} from '../../hooks/useEntityTypes';
import { useERPSystems } from '../../hooks/useProjectData';
import { useERPModuleList } from '../../hooks/useERPModules';
import type {
  EntityTypeResponse,
  EntityTypeCreate,
  EntityTypeUpdate,
  EntityTypeTreeNode,
} from '../../lib/entity-types-api';

// ─── Constants ─────────────────────────────────────────────────────────

const DOMAINS = ['PROCUREMENT', 'HCM', 'FINANCIALS', 'RECEIVABLES', 'SCM', 'PPM'] as const;
const CATEGORIES = ['MASTER', 'TRANSACTION', 'REFERENCE', 'CONFIG'] as const;
const LOAD_METHODS = ['FBDI', 'REST_API', 'SOAP', 'HDL', 'CUSTOM'] as const;

const DOMAIN_COLORS: Record<string, string> = {
  PROCUREMENT: '#3b82f6',
  HCM: '#8b5cf6',
  FINANCIALS: '#10b981',
  RECEIVABLES: '#f59e0b',
  SCM: '#ef4444',
  PPM: '#06b6d4',
};

// ─── Main Component ────────────────────────────────────────────────────

export default function EntityTypesTab() {
  // View state
  const [viewMode, setViewMode] = useState<'list' | 'tree'>('list');
  const [systemFilter, setSystemFilter] = useState<string>('');
  const [moduleFilter, setModuleFilter] = useState<string>('');
  const [domainFilter, setDomainFilter] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(25);

  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingEntity, setEditingEntity] = useState<EntityTypeResponse | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);
  const [deleteConfirmName, setDeleteConfirmName] = useState('');

  // ERP data for filters
  const { data: erpSystemsData } = useERPSystems();
  const { data: erpModulesData } = useERPModuleList(
    systemFilter ? { erp_system_id: systemFilter, limit: 100 } : { limit: 100 }
  );
  const erpSystems = erpSystemsData?.items ?? [];
  const erpModules = erpModulesData?.items ?? [];

  // Queries
  const listQuery = useEntityTypeList({
    erp_system_id: systemFilter || undefined,
    erp_module_id: moduleFilter || undefined,
    domain: domainFilter || undefined,
    search: searchQuery || undefined,
    skip: page * rowsPerPage,
    limit: rowsPerPage,
  });
  const treeQuery = useEntityTypeTree(
    (systemFilter || moduleFilter)
      ? { erp_system_id: systemFilter || undefined, erp_module_id: moduleFilter || undefined }
      : undefined
  );

  // Mutations
  const createMutation = useCreateEntityType();
  const updateMutation = useUpdateEntityType();
  const deleteMutation = useDeleteEntityType();

  // Handlers
  const handleCreate = useCallback(() => {
    setEditingEntity(null);
    setDialogOpen(true);
  }, []);

  const handleEdit = useCallback((entity: EntityTypeResponse) => {
    setEditingEntity(entity);
    setDialogOpen(true);
  }, []);

  const handleDeleteClick = useCallback((entity: EntityTypeResponse) => {
    setDeleteConfirmId(entity.id);
    setDeleteConfirmName(entity.entity_name);
  }, []);

  const handleDeleteConfirm = useCallback(() => {
    if (deleteConfirmId) {
      deleteMutation.mutate(deleteConfirmId, {
        onSuccess: () => setDeleteConfirmId(null),
      });
    }
  }, [deleteConfirmId, deleteMutation]);

  const handleSave = useCallback(
    (formData: EntityTypeCreate | EntityTypeUpdate) => {
      if (editingEntity) {
        updateMutation.mutate(
          { id: editingEntity.id, payload: formData as EntityTypeUpdate },
          { onSuccess: () => setDialogOpen(false) }
        );
      } else {
        createMutation.mutate(formData as EntityTypeCreate, {
          onSuccess: () => setDialogOpen(false),
        });
      }
    },
    [editingEntity, updateMutation, createMutation]
  );

  // All entity types for parent dropdown (from list query)
  const allEntities = listQuery.data?.items ?? [];

  return (
    <Box>
      {/* Toolbar */}
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          gap: 2,
          mb: 2,
          flexWrap: 'wrap',
        }}
      >
        {/* Search */}
        <TextField
          size="small"
          placeholder="Search entities…"
          value={searchQuery}
          onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
            setSearchQuery(e.target.value);
            setPage(0);
          }}
          InputProps={{
            startAdornment: (
              <InputAdornment position="start">
                <SearchIcon fontSize="small" color="disabled" />
              </InputAdornment>
            ),
          }}
          sx={{ minWidth: 220 }}
        />

        {/* ERP System filter */}
        <FormControl size="small" sx={{ minWidth: 160 }}>
          <InputLabel>ERP System</InputLabel>
          <Select
            value={systemFilter}
            label="ERP System"
            onChange={(e: SelectChangeEvent<string>) => {
              setSystemFilter(e.target.value);
              setModuleFilter(''); // Reset module when system changes
              setPage(0);
            }}
          >
            <MenuItem value="">All Systems</MenuItem>
            {erpSystems.map((s) => (
              <MenuItem key={s.id} value={s.id}>
                {s.system_name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* ERP Module filter */}
        <FormControl size="small" sx={{ minWidth: 160 }}>
          <InputLabel>Module</InputLabel>
          <Select
            value={moduleFilter}
            label="Module"
            onChange={(e: SelectChangeEvent<string>) => {
              setModuleFilter(e.target.value);
              setPage(0);
            }}
          >
            <MenuItem value="">All Modules</MenuItem>
            {erpModules.map((m) => (
              <MenuItem key={m.id} value={m.id}>
                {m.module_name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* Domain filter */}
        <FormControl size="small" sx={{ minWidth: 150 }}>
          <InputLabel>Domain</InputLabel>
          <Select
            value={domainFilter}
            label="Domain"
            onChange={(e: SelectChangeEvent<string>) => {
              setDomainFilter(e.target.value);
              setPage(0);
            }}
          >
            <MenuItem value="">All Domains</MenuItem>
            {DOMAINS.map((d) => (
              <MenuItem key={d} value={d}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Box
                    sx={{
                      width: 8,
                      height: 8,
                      borderRadius: '50%',
                      bgcolor: DOMAIN_COLORS[d] ?? '#888',
                    }}
                  />
                  {d}
                </Box>
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {/* View toggle */}
        <Box sx={{ display: 'flex', border: 1, borderColor: 'divider', borderRadius: 1 }}>
          <Tooltip title="List view">
            <IconButton
              size="small"
              onClick={() => setViewMode('list')}
              color={viewMode === 'list' ? 'primary' : 'default'}
            >
              <ListIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Tree view">
            <IconButton
              size="small"
              onClick={() => setViewMode('tree')}
              color={viewMode === 'tree' ? 'primary' : 'default'}
            >
              <TreeIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>

        <Box sx={{ flex: 1 }} />

        {/* Stats chip */}
        {listQuery.data && (
          <Chip
            label={`${listQuery.data.total} entities`}
            size="small"
            variant="outlined"
            sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}
          />
        )}

        {/* Create button */}
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={handleCreate}
          size="small"
          sx={{ textTransform: 'none' }}
        >
          Add Entity Type
        </Button>
      </Box>

      {/* Content */}
      {viewMode === 'list' ? (
        <EntityTypeListView
          data={listQuery.data}
          isLoading={listQuery.isLoading}
          error={listQuery.error}
          page={page}
          rowsPerPage={rowsPerPage}
          onPageChange={(_, p) => setPage(p)}
          onRowsPerPageChange={(e) => {
            setRowsPerPage(parseInt(e.target.value, 10));
            setPage(0);
          }}
          onEdit={handleEdit}
          onDelete={handleDeleteClick}
        />
      ) : (
        <EntityTypeTreeView
          data={treeQuery.data}
          isLoading={treeQuery.isLoading}
          error={treeQuery.error}
          onEdit={handleEdit}
          onDelete={handleDeleteClick}
        />
      )}

      {/* Create/Edit Dialog */}
      <EntityTypeDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        entity={editingEntity}
        allEntities={allEntities}
        onSave={handleSave}
        isSaving={createMutation.isPending || updateMutation.isPending}
      />

      {/* Delete Confirmation */}
      <Dialog
        open={!!deleteConfirmId}
        onClose={() => setDeleteConfirmId(null)}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Delete Entity Type</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will permanently remove <strong>{deleteConfirmName}</strong> from the global
            catalog. Any wave assignments referencing this entity will also be affected.
          </Alert>
          <Typography variant="body2" color="text.secondary">
            Are you sure you want to continue?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteConfirmId(null)} size="small">
            Cancel
          </Button>
          <Button
            onClick={handleDeleteConfirm}
            color="error"
            variant="contained"
            size="small"
            disabled={deleteMutation.isPending}
          >
            {deleteMutation.isPending ? 'Deleting…' : 'Delete'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

// ─── List View ─────────────────────────────────────────────────────────

interface ListViewProps {
  data: { total: number; items: EntityTypeResponse[] } | undefined;
  isLoading: boolean;
  error: Error | null;
  page: number;
  rowsPerPage: number;
  onPageChange: (e: unknown, page: number) => void;
  onRowsPerPageChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  onEdit: (entity: EntityTypeResponse) => void;
  onDelete: (entity: EntityTypeResponse) => void;
}

function EntityTypeListView({
  data,
  isLoading,
  error,
  page,
  rowsPerPage,
  onPageChange,
  onRowsPerPageChange,
  onEdit,
  onDelete,
}: ListViewProps) {
  if (error) {
    return (
      <Alert severity="error">
        Failed to load entity types: {error.message}
      </Alert>
    );
  }

  return (
    <Paper variant="outlined" sx={{ overflow: 'hidden' }}>
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow sx={{ '& th': { fontWeight: 600, fontSize: '0.75rem' } }}>
              <TableCell>Code</TableCell>
              <TableCell>Name</TableCell>
              <TableCell>Domain</TableCell>
              <TableCell>Category</TableCell>
              <TableCell>Level</TableCell>
              <TableCell>Parent</TableCell>
              <TableCell>Module</TableCell>
              <TableCell>Load Method</TableCell>
              <TableCell align="center" sx={{ width: 90 }}>
                Actions
              </TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading
              ? Array.from({ length: 5 }).map((_, i) => (
                  <TableRow key={i}>
                    {Array.from({ length: 9 }).map((_, j) => (
                      <TableCell key={j}>
                        <Skeleton variant="text" width={j === 1 ? 150 : 80} />
                      </TableCell>
                    ))}
                  </TableRow>
                ))
              : (data?.items ?? []).map((entity) => (
                  <TableRow
                    key={entity.id}
                    hover
                    sx={{
                      '& td': { fontSize: '0.8rem' },
                      ...(entity.level > 1 && {
                        bgcolor: 'action.hover',
                      }),
                    }}
                  >
                    <TableCell>
                      <Typography
                        variant="body2"
                        sx={{
                          fontFamily: 'monospace',
                          fontWeight: 600,
                          fontSize: '0.78rem',
                          color: 'primary.main',
                        }}
                      >
                        {entity.entity_code}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        {entity.level > 1 && (
                          <ChildIcon
                            sx={{ fontSize: 14, color: 'text.disabled' }}
                          />
                        )}
                        {entity.entity_name}
                      </Box>
                    </TableCell>
                    <TableCell>
                      {entity.domain ? (
                        <Chip
                          label={entity.domain}
                          size="small"
                          sx={{
                            height: 20,
                            fontSize: '0.65rem',
                            fontWeight: 600,
                            bgcolor: `${DOMAIN_COLORS[entity.domain] ?? '#888'}20`,
                            color: DOMAIN_COLORS[entity.domain] ?? '#888',
                            border: `1px solid ${DOMAIN_COLORS[entity.domain] ?? '#888'}40`,
                          }}
                        />
                      ) : (
                        <Typography variant="caption" color="text.disabled">
                          —
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>
                      <Typography variant="caption" color="text.secondary">
                        {entity.category ?? '—'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={entity.level === 1 ? 'Parent' : `L${entity.level}`}
                        size="small"
                        variant={entity.level === 1 ? 'filled' : 'outlined'}
                        color={entity.level === 1 ? 'primary' : 'default'}
                        sx={{ height: 20, fontSize: '0.65rem' }}
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="caption" color="text.secondary">
                        {entity.parent_entity_name ?? '—'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="caption" color="text.secondary">
                        {entity.erp_module_name ?? '—'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography
                        variant="caption"
                        sx={{ fontFamily: 'monospace', fontSize: '0.7rem' }}
                      >
                        {entity.default_load_method ?? '—'}
                      </Typography>
                    </TableCell>
                    <TableCell align="center">
                      <Tooltip title="Edit">
                        <IconButton size="small" onClick={() => onEdit(entity)}>
                          <EditIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Delete">
                        <IconButton
                          size="small"
                          onClick={() => onDelete(entity)}
                          color="error"
                        >
                          <DeleteIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}

            {!isLoading && (data?.items ?? []).length === 0 && (
              <TableRow>
                <TableCell colSpan={9} align="center" sx={{ py: 4 }}>
                  <Typography variant="body2" color="text.secondary">
                    No entity types found. Click "Add Entity Type" to create one.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      {data && data.total > 0 && (
        <TablePagination
          component="div"
          count={data.total}
          page={page}
          onPageChange={onPageChange}
          rowsPerPage={rowsPerPage}
          onRowsPerPageChange={onRowsPerPageChange}
          rowsPerPageOptions={[10, 25, 50]}
          sx={{ '& .MuiTablePagination-toolbar': { minHeight: 40 } }}
        />
      )}
    </Paper>
  );
}

// ─── Tree View ─────────────────────────────────────────────────────────

interface TreeViewProps {
  data: EntityTypeTreeNode[] | undefined;
  isLoading: boolean;
  error: Error | null;
  onEdit: (entity: EntityTypeResponse) => void;
  onDelete: (entity: EntityTypeResponse) => void;
}

function EntityTypeTreeView({ data, isLoading, error }: TreeViewProps) {
  if (error) {
    return <Alert severity="error">Failed to load hierarchy: {error.message}</Alert>;
  }

  if (isLoading) {
    return (
      <Paper variant="outlined" sx={{ p: 2 }}>
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} variant="text" width={200 + i * 40} sx={{ mb: 1 }} />
        ))}
      </Paper>
    );
  }

  if (!data || data.length === 0) {
    return (
      <Paper variant="outlined" sx={{ p: 3, textAlign: 'center' }}>
        <Typography variant="body2" color="text.secondary">
          No entity hierarchy found.
        </Typography>
      </Paper>
    );
  }

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="caption" color="text.secondary" sx={{ mb: 2, display: 'block' }}>
        Entity hierarchy showing parent → sub-entity relationships
      </Typography>
      {data.map((node) => (
        <TreeNodeRow key={node.id} node={node} depth={0} />
      ))}
    </Paper>
  );
}

function TreeNodeRow({ node, depth }: { node: EntityTypeTreeNode; depth: number }) {
  const [expanded, setExpanded] = useState(true);
  const hasChildren = node.children && node.children.length > 0;

  return (
    <Box>
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          gap: 1,
          pl: depth * 3,
          py: 0.75,
          px: 1,
          borderRadius: 1,
          '&:hover': { bgcolor: 'action.hover' },
        }}
      >
        {hasChildren ? (
          <IconButton size="small" onClick={() => setExpanded(!expanded)} sx={{ p: 0.25 }}>
            {expanded ? <ExpandIcon fontSize="small" /> : <CollapseIcon fontSize="small" />}
          </IconButton>
        ) : (
          <Box sx={{ width: 24 }} />
        )}

        {depth > 0 && <ChildIcon sx={{ fontSize: 14, color: 'text.disabled' }} />}

        <Typography
          variant="body2"
          sx={{
            fontFamily: 'monospace',
            fontWeight: 600,
            fontSize: '0.78rem',
            color: depth === 0 ? 'primary.main' : 'text.secondary',
          }}
        >
          {node.entity_code}
        </Typography>

        <Typography variant="body2" sx={{ fontSize: '0.82rem' }}>
          {node.entity_name}
        </Typography>

        {node.domain && (
          <Chip
            label={node.domain}
            size="small"
            sx={{
              height: 18,
              fontSize: '0.6rem',
              bgcolor: `${DOMAIN_COLORS[node.domain] ?? '#888'}20`,
              color: DOMAIN_COLORS[node.domain] ?? '#888',
            }}
          />
        )}

        <Chip
          label={`L${node.level}`}
          size="small"
          variant="outlined"
          sx={{ height: 18, fontSize: '0.6rem' }}
        />

        {hasChildren && (
          <Typography variant="caption" color="text.disabled">
            ({node.children.length} sub-{node.children.length === 1 ? 'entity' : 'entities'})
          </Typography>
        )}
      </Box>

      {hasChildren && (
        <Collapse in={expanded}>
          {node.children.map((child) => (
            <TreeNodeRow key={child.id} node={child} depth={depth + 1} />
          ))}
        </Collapse>
      )}
    </Box>
  );
}

// ─── Create / Edit Dialog ──────────────────────────────────────────────

interface DialogProps {
  open: boolean;
  onClose: () => void;
  entity: EntityTypeResponse | null;
  allEntities: EntityTypeResponse[];
  onSave: (data: EntityTypeCreate | EntityTypeUpdate) => void;
  isSaving: boolean;
}

const EMPTY_FORM: EntityTypeCreate = {
  entity_code: '',
  entity_name: '',
  category: null,
  domain: null,
  level: 1,
  is_standalone: true,
  description: null,
  erp_object_name: null,
  fbdi_template_name: null,
  api_endpoint: null,
  expected_row_count_range: null,
  default_load_method: null,
  supported_load_methods: null,
  erp_module_id: null,
  parent_entity_type_id: null,
};

function EntityTypeDialog({
  open,
  onClose,
  entity,
  allEntities,
  onSave,
  isSaving,
}: DialogProps) {
  const isEdit = !!entity;

  // Form state
  const [form, setForm] = useState<EntityTypeCreate>(EMPTY_FORM);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [dialogSystemId, setDialogSystemId] = useState<string>('');

  // ERP data for module dropdown
  const { data: dialogErpSystems } = useERPSystems();
  const { data: dialogModulesData } = useERPModuleList(
    dialogSystemId ? { erp_system_id: dialogSystemId, limit: 100 } : { limit: 100 }
  );
  const dialogSystems = dialogErpSystems?.items ?? [];
  const dialogModules = dialogModulesData?.items ?? [];

  // Reset form when dialog opens
  React.useEffect(() => {
    if (open) {
      if (entity) {
        setForm({
          entity_code: entity.entity_code,
          entity_name: entity.entity_name,
          category: entity.category,
          domain: entity.domain,
          level: entity.level,
          is_standalone: entity.is_standalone,
          description: entity.description,
          erp_object_name: entity.erp_object_name,
          fbdi_template_name: entity.fbdi_template_name,
          api_endpoint: entity.api_endpoint,
          expected_row_count_range: entity.expected_row_count_range,
          default_load_method: entity.default_load_method,
          supported_load_methods: entity.supported_load_methods,
          erp_module_id: entity.erp_module_id,
          parent_entity_type_id: entity.parent_entity_type_id,
        });
        setShowAdvanced(
          !!(entity.erp_object_name || entity.fbdi_template_name || entity.api_endpoint)
        );
        setDialogSystemId(''); // Will be derived once modules load
      } else {
        setForm(EMPTY_FORM);
        setShowAdvanced(false);
        setDialogSystemId('');
      }
    }
  }, [open, entity]);

  // Derive system from module when editing
  React.useEffect(() => {
    if (form.erp_module_id && dialogModules.length > 0 && !dialogSystemId) {
      const mod = dialogModules.find((m) => m.id === form.erp_module_id);
      if (mod) setDialogSystemId(mod.erp_system_id);
    }
  }, [form.erp_module_id, dialogModules, dialogSystemId]);

  const updateField = <K extends keyof EntityTypeCreate>(
    field: K,
    value: EntityTypeCreate[K]
  ) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  // Parent entities for dropdown (only level 1 entities, exclude self)
  const parentOptions = useMemo(
    () =>
      allEntities.filter(
        (e) => e.level === 1 && e.id !== entity?.id
      ),
    [allEntities, entity?.id]
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    // Clean empty strings to null
    const cleaned = Object.fromEntries(
      Object.entries(form).map(([k, v]) => [k, v === '' ? null : v])
    ) as EntityTypeCreate;
    onSave(cleaned);
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <form onSubmit={handleSubmit}>
        <DialogTitle>
          {isEdit ? `Edit: ${entity.entity_name}` : 'Add Entity Type'}
        </DialogTitle>

        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 1 }}>
          {/* Row 1: Code + Name */}
          <Box sx={{ display: 'flex', gap: 2, mt: 1 }}>
            <TextField
              label="Entity Code"
              value={form.entity_code}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('entity_code', e.target.value.toUpperCase())}
              required
              size="small"
              sx={{ flex: 1 }}
              inputProps={{ maxLength: 100 }}
              placeholder="e.g. CUSTOMER_MASTER"
              helperText="Unique identifier (uppercase)"
            />
            <TextField
              label="Entity Name"
              value={form.entity_name}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('entity_name', e.target.value)}
              required
              size="small"
              sx={{ flex: 1.5 }}
              inputProps={{ maxLength: 255 }}
              placeholder="e.g. Customer Master"
            />
          </Box>

          {/* Row 1b: ERP System + Module */}
          <Box sx={{ display: 'flex', gap: 2 }}>
            <FormControl size="small" sx={{ flex: 1 }}>
              <InputLabel>ERP System</InputLabel>
              <Select
                value={dialogSystemId}
                label="ERP System"
                onChange={(e: SelectChangeEvent<string>) => {
                  setDialogSystemId(e.target.value);
                  updateField('erp_module_id', null); // Reset module when system changes
                }}
              >
                <MenuItem value="">None</MenuItem>
                {dialogSystems.map((s) => (
                  <MenuItem key={s.id} value={s.id}>
                    {s.system_name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ flex: 1 }}>
              <InputLabel>ERP Module</InputLabel>
              <Select
                value={form.erp_module_id ?? ''}
                label="ERP Module"
                onChange={(e: SelectChangeEvent<string>) => updateField('erp_module_id', e.target.value || null)}
                disabled={!dialogSystemId}
              >
                <MenuItem value="">None</MenuItem>
                {dialogModules.map((m) => (
                  <MenuItem key={m.id} value={m.id}>
                    {m.module_code} — {m.module_name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>

          {/* Row 2: Domain + Category */}
          <Box sx={{ display: 'flex', gap: 2 }}>
            <FormControl size="small" sx={{ flex: 1 }}>
              <InputLabel>Domain</InputLabel>
              <Select
                value={form.domain ?? ''}
                label="Domain"
                onChange={(e: SelectChangeEvent<string>) => updateField('domain', e.target.value || null)}
              >
                <MenuItem value="">None</MenuItem>
                {DOMAINS.map((d) => (
                  <MenuItem key={d} value={d}>
                    {d}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ flex: 1 }}>
              <InputLabel>Category</InputLabel>
              <Select
                value={form.category ?? ''}
                label="Category"
                onChange={(e: SelectChangeEvent<string>) => updateField('category', e.target.value || null)}
              >
                <MenuItem value="">None</MenuItem>
                {CATEGORIES.map((c) => (
                  <MenuItem key={c} value={c}>
                    {c}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>

          {/* Row 3: Parent entity + Level */}
          <Box sx={{ display: 'flex', gap: 2 }}>
            <FormControl size="small" sx={{ flex: 1.5 }}>
              <InputLabel>Parent Entity</InputLabel>
              <Select
                value={form.parent_entity_type_id ?? ''}
                label="Parent Entity"
                onChange={(e: SelectChangeEvent<string>) => {
                  const val = e.target.value || null;
                  updateField('parent_entity_type_id', val);
                  // Auto-set level when parent selected
                  if (val) {
                    updateField('level', 2);
                    updateField('is_standalone', false);
                  } else {
                    updateField('level', 1);
                    updateField('is_standalone', true);
                  }
                }}
              >
                <MenuItem value="">None (Top-level)</MenuItem>
                {parentOptions.map((p) => (
                  <MenuItem key={p.id} value={p.id}>
                    {p.entity_code} — {p.entity_name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              label="Level"
              type="number"
              value={form.level ?? 1}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('level', parseInt(e.target.value) || 1)}
              size="small"
              sx={{ width: 90 }}
              inputProps={{ min: 1, max: 5 }}
            />
            <FormControlLabel
              control={
                <Switch
                  checked={form.is_standalone ?? true}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('is_standalone', e.target.checked)}
                  size="small"
                />
              }
              label="Standalone"
              sx={{ '& .MuiFormControlLabel-label': { fontSize: '0.82rem' } }}
            />
          </Box>

          {/* Description */}
          <TextField
            label="Description"
            value={form.description ?? ''}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('description', e.target.value)}
            size="small"
            multiline
            minRows={2}
            maxRows={4}
            placeholder="Optional description of this entity type"
          />

          {/* Load Method */}
          <Box sx={{ display: 'flex', gap: 2 }}>
            <FormControl size="small" sx={{ flex: 1 }}>
              <InputLabel>Default Load Method</InputLabel>
              <Select
                value={form.default_load_method ?? ''}
                label="Default Load Method"
                onChange={(e: SelectChangeEvent<string>) => updateField('default_load_method', e.target.value || null)}
              >
                <MenuItem value="">None</MenuItem>
                {LOAD_METHODS.map((m) => (
                  <MenuItem key={m} value={m}>
                    {m}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              label="Expected Row Count"
              value={form.expected_row_count_range ?? ''}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('expected_row_count_range', e.target.value)}
              size="small"
              sx={{ flex: 1 }}
              placeholder="e.g. 1K-50K"
            />
          </Box>

          {/* Advanced section */}
          <Box>
            <Button
              size="small"
              onClick={() => setShowAdvanced(!showAdvanced)}
              sx={{ textTransform: 'none', fontSize: '0.78rem', color: 'text.secondary' }}
            >
              {showAdvanced ? '▾ Hide' : '▸ Show'} Oracle Fusion Details
            </Button>
            <Collapse in={showAdvanced}>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1 }}>
                <TextField
                  label="ERP Object Name"
                  value={form.erp_object_name ?? ''}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('erp_object_name', e.target.value)}
                  size="small"
                  placeholder="e.g. receivablesCustomers"
                />
                <TextField
                  label="FBDI Template Name"
                  value={form.fbdi_template_name ?? ''}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('fbdi_template_name', e.target.value)}
                  size="small"
                  placeholder="e.g. CustomerInterface.xlsm"
                />
                <TextField
                  label="REST API Endpoint"
                  value={form.api_endpoint ?? ''}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('api_endpoint', e.target.value)}
                  size="small"
                  placeholder="e.g. /fscmRestApi/resources/latest/receivablesCustomers"
                />
              </Box>
            </Collapse>
          </Box>
        </DialogContent>

        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={onClose} size="small">
            Cancel
          </Button>
          <Button
            type="submit"
            variant="contained"
            size="small"
            disabled={isSaving || !form.entity_code || !form.entity_name}
            sx={{ textTransform: 'none' }}
          >
            {isSaving ? 'Saving…' : isEdit ? 'Update Entity Type' : 'Create Entity Type'}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}
