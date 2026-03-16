// ─── ERP Modules Tab ──────────────────────────────────────────────────
// frontend/src/pages/settings/ERPModulesTab.tsx
//
// Full CRUD for erp_modules table (Global Settings → ERP Configuration).
// Features:
//   - System filter dropdown at top
//   - Table with code, name, functional_area, entity count, active
//   - Create / Edit dialog with system pre-selected
//   - Delete with confirmation (blocked if has entity types)
//
// API endpoints (already exist):
//   GET/POST   /api/v1/erp-modules/
//   GET/PUT/DELETE /api/v1/erp-modules/{id}
// ────────────────────────────────────────────────────────────────────────

import React, { useState, useCallback } from 'react';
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
  FormControlLabel,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Skeleton,
  Switch,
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
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
} from '@mui/icons-material';
import { useERPSystems } from '../../hooks/useProjectData';
import {
  useERPModuleList,
  useCreateERPModule,
  useUpdateERPModule,
  useDeleteERPModule,
} from '../../hooks/useERPModules';
import type { ERPModuleResponse, ERPModuleCreate, ERPModuleUpdate } from '../../lib/erp-modules-api';

// ─── Constants ─────────────────────────────────────────────────────────

const FUNCTIONAL_AREAS = [
  'Finance', 'Procurement', 'HCM', 'Supply Chain', 'Manufacturing',
  'Order Management', 'Payroll', 'Recruiting', 'Projects',
] as const;

// ─── Main Component ────────────────────────────────────────────────────

export default function ERPModulesTab() {
  // Filter state
  const [systemFilter, setSystemFilter] = useState<string>('');
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(25);

  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingModule, setEditingModule] = useState<ERPModuleResponse | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);
  const [deleteConfirmName, setDeleteConfirmName] = useState('');

  // Queries
  const { data: systemsData } = useERPSystems({ limit: 100 });
  const systems = systemsData?.items ?? [];

  const { data: modulesData, isLoading, error } = useERPModuleList({
    erp_system_id: systemFilter || undefined,
    skip: page * rowsPerPage,
    limit: rowsPerPage,
  });

  // Mutations
  const createMutation = useCreateERPModule();
  const updateMutation = useUpdateERPModule();
  const deleteMutation = useDeleteERPModule();

  const modules = modulesData?.items ?? [];

  const handleCreate = useCallback(() => {
    setEditingModule(null);
    setDialogOpen(true);
  }, []);

  const handleEdit = useCallback((mod: ERPModuleResponse) => {
    setEditingModule(mod);
    setDialogOpen(true);
  }, []);

  const handleDeleteClick = useCallback((mod: ERPModuleResponse) => {
    setDeleteConfirmId(mod.id);
    setDeleteConfirmName(mod.module_name);
  }, []);

  const handleDeleteConfirm = useCallback(() => {
    if (deleteConfirmId) {
      deleteMutation.mutate(deleteConfirmId, {
        onSuccess: () => setDeleteConfirmId(null),
      });
    }
  }, [deleteConfirmId, deleteMutation]);

  const handleSave = useCallback(
    (formData: ERPModuleCreate | ERPModuleUpdate, isEdit: boolean) => {
      if (isEdit && editingModule) {
        updateMutation.mutate(
          { id: editingModule.id, payload: formData as ERPModuleUpdate },
          { onSuccess: () => setDialogOpen(false) }
        );
      } else {
        createMutation.mutate(formData as ERPModuleCreate, {
          onSuccess: () => setDialogOpen(false),
        });
      }
    },
    [editingModule, updateMutation, createMutation]
  );

  if (error) {
    return <Alert severity="error">Failed to load ERP modules: {(error as Error).message}</Alert>;
  }

  return (
    <Box>
      {/* Toolbar */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2, flexWrap: 'wrap' }}>
        {/* System filter */}
        <FormControl size="small" sx={{ minWidth: 200 }}>
          <InputLabel>ERP System</InputLabel>
          <Select
            value={systemFilter}
            label="ERP System"
            onChange={(e: SelectChangeEvent<string>) => {
              setSystemFilter(e.target.value);
              setPage(0);
            }}
          >
            <MenuItem value="">All Systems</MenuItem>
            {systems.map((sys) => (
              <MenuItem key={sys.id} value={sys.id}>
                {sys.system_name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <Box sx={{ flex: 1 }} />

        {modulesData && (
          <Chip
            label={`${modulesData.total} modules`}
            size="small"
            variant="outlined"
            sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}
          />
        )}

        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={handleCreate}
          size="small"
          sx={{ textTransform: 'none' }}
        >
          Add Module
        </Button>
      </Box>

      {/* Table */}
      <Paper variant="outlined" sx={{ overflow: 'hidden' }}>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow sx={{ '& th': { fontWeight: 600, fontSize: '0.75rem' } }}>
                <TableCell>Code</TableCell>
                <TableCell>Name</TableCell>
                <TableCell>ERP System</TableCell>
                <TableCell>Functional Area</TableCell>
                <TableCell>Entities</TableCell>
                <TableCell>Status</TableCell>
                <TableCell align="center" sx={{ width: 90 }}>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {isLoading
                ? Array.from({ length: 5 }).map((_, i) => (
                    <TableRow key={i}>
                      {Array.from({ length: 7 }).map((_, j) => (
                        <TableCell key={j}>
                          <Skeleton variant="text" width={j === 1 ? 150 : 80} />
                        </TableCell>
                      ))}
                    </TableRow>
                  ))
                : modules.map((mod) => (
                    <TableRow key={mod.id} hover sx={{ '& td': { fontSize: '0.8rem' } }}>
                      <TableCell>
                        <Typography
                          variant="body2"
                          sx={{ fontFamily: 'monospace', fontWeight: 600, fontSize: '0.78rem', color: 'primary.main' }}
                        >
                          {mod.module_code}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" sx={{ fontWeight: 500 }}>
                          {mod.module_name}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="caption" color="text.secondary">
                          {mod.erp_system_name ?? '—'}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        {mod.functional_area ? (
                          <Chip
                            label={mod.functional_area}
                            size="small"
                            variant="outlined"
                            sx={{ height: 20, fontSize: '0.65rem' }}
                          />
                        ) : (
                          <Typography variant="caption" color="text.disabled">—</Typography>
                        )}
                      </TableCell>
                      <TableCell>
                        <Typography variant="caption" color="text.secondary">
                          {mod.child_count ?? 0}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={mod.is_active ? 'Active' : 'Inactive'}
                          size="small"
                          color={mod.is_active ? 'success' : 'default'}
                          sx={{ height: 20, fontSize: '0.65rem' }}
                        />
                      </TableCell>
                      <TableCell align="center">
                        <Tooltip title="Edit">
                          <IconButton size="small" onClick={() => handleEdit(mod)}>
                            <EditIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                        <Tooltip title="Delete">
                          <IconButton size="small" onClick={() => handleDeleteClick(mod)} color="error">
                            <DeleteIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      </TableCell>
                    </TableRow>
                  ))}

              {!isLoading && modules.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7} align="center" sx={{ py: 4 }}>
                    <Typography variant="body2" color="text.secondary">
                      No modules found.{systemFilter ? ' Try clearing the system filter.' : ' Click "Add Module" to create one.'}
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        {modulesData && modulesData.total > 0 && (
          <TablePagination
            component="div"
            count={modulesData.total}
            page={page}
            onPageChange={(_, p) => setPage(p)}
            rowsPerPage={rowsPerPage}
            onRowsPerPageChange={(e) => {
              setRowsPerPage(parseInt(e.target.value, 10));
              setPage(0);
            }}
            rowsPerPageOptions={[10, 25, 50]}
            sx={{ '& .MuiTablePagination-toolbar': { minHeight: 40 } }}
          />
        )}
      </Paper>

      {/* Create/Edit Dialog */}
      <ERPModuleDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        module={editingModule}
        systems={systems}
        defaultSystemId={systemFilter}
        onSave={handleSave}
        isSaving={createMutation.isPending || updateMutation.isPending}
      />

      {/* Delete Confirmation */}
      <Dialog open={!!deleteConfirmId} onClose={() => setDeleteConfirmId(null)} maxWidth="xs" fullWidth>
        <DialogTitle>Delete Module</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will permanently remove <strong>{deleteConfirmName}</strong>.
            If this module has entity types, the delete will be blocked.
          </Alert>
          <Typography variant="body2" color="text.secondary">
            Are you sure you want to continue?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteConfirmId(null)} size="small">Cancel</Button>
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

// ─── Create / Edit Dialog ──────────────────────────────────────────────

interface ModuleDialogProps {
  open: boolean;
  onClose: () => void;
  module: ERPModuleResponse | null;
  systems: { id: string; system_name: string }[];
  defaultSystemId: string;
  onSave: (data: ERPModuleCreate | ERPModuleUpdate, isEdit: boolean) => void;
  isSaving: boolean;
}

interface ModuleForm {
  erp_system_id: string;
  module_code: string;
  module_name: string;
  functional_area: string;
  description: string;
  is_active: boolean;
}

const EMPTY_MODULE_FORM: ModuleForm = {
  erp_system_id: '',
  module_code: '',
  module_name: '',
  functional_area: '',
  description: '',
  is_active: true,
};

function ERPModuleDialog({
  open,
  onClose,
  module,
  systems,
  defaultSystemId,
  onSave,
  isSaving,
}: ModuleDialogProps) {
  const isEdit = !!module;
  const [form, setForm] = useState<ModuleForm>(EMPTY_MODULE_FORM);

  React.useEffect(() => {
    if (open) {
      if (module) {
        setForm({
          erp_system_id: module.erp_system_id,
          module_code: module.module_code,
          module_name: module.module_name,
          functional_area: module.functional_area ?? '',
          description: module.description ?? '',
          is_active: module.is_active,
        });
      } else {
        setForm({
          ...EMPTY_MODULE_FORM,
          erp_system_id: defaultSystemId || '',
        });
      }
    }
  }, [open, module, defaultSystemId]);

  const updateField = <K extends keyof ModuleForm>(field: K, value: ModuleForm[K]) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isEdit) {
      const payload: ERPModuleUpdate = {
        module_code: form.module_code,
        module_name: form.module_name,
        functional_area: form.functional_area || null,
        description: form.description || null,
        is_active: form.is_active,
      };
      onSave(payload, true);
    } else {
      const payload: ERPModuleCreate = {
        erp_system_id: form.erp_system_id,
        module_code: form.module_code,
        module_name: form.module_name,
        functional_area: form.functional_area || undefined,
        description: form.description || undefined,
        is_active: form.is_active,
      };
      onSave(payload, false);
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <form onSubmit={handleSubmit}>
        <DialogTitle>{isEdit ? `Edit: ${module.module_name}` : 'Add ERP Module'}</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 1 }}>
          {/* ERP System (only on create) */}
          {!isEdit && (
            <FormControl size="small" required sx={{ mt: 1 }}>
              <InputLabel>ERP System</InputLabel>
              <Select
                value={form.erp_system_id}
                label="ERP System"
                onChange={(e: SelectChangeEvent<string>) => updateField('erp_system_id', e.target.value)}
              >
                {systems.map((sys) => (
                  <MenuItem key={sys.id} value={sys.id}>
                    {sys.system_name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          )}

          {/* Code + Name */}
          <Box sx={{ display: 'flex', gap: 2, mt: isEdit ? 1 : 0 }}>
            <TextField
              label="Module Code"
              value={form.module_code}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('module_code', e.target.value.toUpperCase())}
              required
              size="small"
              sx={{ flex: 1 }}
              inputProps={{ maxLength: 50 }}
              placeholder="e.g. GL"
              helperText="Unique per ERP system"
            />
            <TextField
              label="Module Name"
              value={form.module_name}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('module_name', e.target.value)}
              required
              size="small"
              sx={{ flex: 1.5 }}
              inputProps={{ maxLength: 255 }}
              placeholder="e.g. General Ledger"
            />
          </Box>

          {/* Functional Area */}
          <FormControl size="small">
            <InputLabel>Functional Area</InputLabel>
            <Select
              value={form.functional_area}
              label="Functional Area"
              onChange={(e: SelectChangeEvent<string>) => updateField('functional_area', e.target.value)}
            >
              <MenuItem value="">None</MenuItem>
              {FUNCTIONAL_AREAS.map((area) => (
                <MenuItem key={area} value={area}>{area}</MenuItem>
              ))}
            </Select>
          </FormControl>

          {/* Description */}
          <TextField
            label="Description"
            value={form.description}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('description', e.target.value)}
            size="small"
            multiline
            minRows={2}
            maxRows={4}
            placeholder="Optional description"
          />

          {/* Active toggle */}
          <FormControlLabel
            control={
              <Switch
                checked={form.is_active}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('is_active', e.target.checked)}
                size="small"
              />
            }
            label="Active"
            sx={{ '& .MuiFormControlLabel-label': { fontSize: '0.82rem' } }}
          />
        </DialogContent>

        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={onClose} size="small">Cancel</Button>
          <Button
            type="submit"
            variant="contained"
            size="small"
            disabled={
              isSaving ||
              !form.module_code ||
              !form.module_name ||
              (!isEdit && !form.erp_system_id)
            }
            sx={{ textTransform: 'none' }}
          >
            {isSaving ? 'Saving…' : isEdit ? 'Update Module' : 'Create Module'}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}
