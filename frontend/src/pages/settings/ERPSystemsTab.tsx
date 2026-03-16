// ─── ERP Systems Tab ──────────────────────────────────────────────────
// frontend/src/pages/settings/ERPSystemsTab.tsx
//
// Full CRUD for erp_systems table (Global Settings → ERP Configuration).
// Features:
//   - Table with code, name, vendor, capability badges, active status
//   - Create / Edit dialog
//   - Delete with confirmation (blocked if modules exist)
//
// API endpoints (already exist):
//   GET/POST   /api/v1/erp-systems/
//   GET/PUT/DELETE /api/v1/erp-systems/{id}
// ────────────────────────────────────────────────────────────────────────

import React, { useState, useCallback } from 'react';
import {
  Box,
  Button,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControlLabel,
  IconButton,
  Paper,
  Skeleton,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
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
import {
  useERPSystems,
  useCreateERPSystem,
  useUpdateERPSystem,
  useDeleteERPSystem,
} from '../../hooks/useProjectData';
import type { ERPSystemResponse } from '../../lib/project-types';

// ─── Main Component ────────────────────────────────────────────────────

export default function ERPSystemsTab() {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingSystem, setEditingSystem] = useState<ERPSystemResponse | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);
  const [deleteConfirmName, setDeleteConfirmName] = useState('');

  const { data, isLoading, error } = useERPSystems({ limit: 100 });
  const createMutation = useCreateERPSystem();
  const updateMutation = useUpdateERPSystem();
  const deleteMutation = useDeleteERPSystem();

  const systems = data?.items ?? [];

  const handleCreate = useCallback(() => {
    setEditingSystem(null);
    setDialogOpen(true);
  }, []);

  const handleEdit = useCallback((system: ERPSystemResponse) => {
    setEditingSystem(system);
    setDialogOpen(true);
  }, []);

  const handleDeleteClick = useCallback((system: ERPSystemResponse) => {
    setDeleteConfirmId(system.id);
    setDeleteConfirmName(system.system_name);
  }, []);

  const handleDeleteConfirm = useCallback(() => {
    if (deleteConfirmId) {
      deleteMutation.mutate(deleteConfirmId, {
        onSuccess: () => setDeleteConfirmId(null),
      });
    }
  }, [deleteConfirmId, deleteMutation]);

  const handleSave = useCallback(
    (formData: Partial<ERPSystemResponse>) => {
      if (editingSystem) {
        updateMutation.mutate(
          { id: editingSystem.id, data: formData },
          { onSuccess: () => setDialogOpen(false) }
        );
      } else {
        createMutation.mutate(formData, {
          onSuccess: () => setDialogOpen(false),
        });
      }
    },
    [editingSystem, updateMutation, createMutation]
  );

  if (error) {
    return <Alert severity="error">Failed to load ERP systems: {(error as Error).message}</Alert>;
  }

  return (
    <Box>
      {/* Toolbar */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
        <Box sx={{ flex: 1 }} />
        {data && (
          <Chip
            label={`${systems.length} systems`}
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
          Add ERP System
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
                <TableCell>Vendor</TableCell>
                <TableCell>Version</TableCell>
                <TableCell>Capabilities</TableCell>
                <TableCell>Status</TableCell>
                <TableCell align="center" sx={{ width: 90 }}>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {isLoading
                ? Array.from({ length: 4 }).map((_, i) => (
                    <TableRow key={i}>
                      {Array.from({ length: 7 }).map((_, j) => (
                        <TableCell key={j}>
                          <Skeleton variant="text" width={j === 1 ? 150 : 80} />
                        </TableCell>
                      ))}
                    </TableRow>
                  ))
                : systems.map((sys) => (
                    <TableRow key={sys.id} hover sx={{ '& td': { fontSize: '0.8rem' } }}>
                      <TableCell>
                        <Typography
                          variant="body2"
                          sx={{ fontFamily: 'monospace', fontWeight: 600, fontSize: '0.78rem', color: 'primary.main' }}
                        >
                          {sys.system_code}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" sx={{ fontWeight: 500 }}>
                          {sys.system_name}
                        </Typography>
                      </TableCell>
                      <TableCell>{sys.vendor}</TableCell>
                      <TableCell>
                        <Typography variant="caption" color="text.secondary">
                          {sys.version ?? '—'}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                          {sys.supports_fbdi && (
                            <Chip label="FBDI" size="small" color="primary" variant="outlined"
                              sx={{ height: 20, fontSize: '0.6rem', fontWeight: 600 }} />
                          )}
                          {sys.supports_rest_api && (
                            <Chip label="REST" size="small" color="success" variant="outlined"
                              sx={{ height: 20, fontSize: '0.6rem', fontWeight: 600 }} />
                          )}
                          {sys.supports_soap_api && (
                            <Chip label="SOAP" size="small" color="warning" variant="outlined"
                              sx={{ height: 20, fontSize: '0.6rem', fontWeight: 600 }} />
                          )}
                        </Box>
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={sys.is_active ? 'Active' : 'Inactive'}
                          size="small"
                          color={sys.is_active ? 'success' : 'default'}
                          sx={{ height: 20, fontSize: '0.65rem' }}
                        />
                      </TableCell>
                      <TableCell align="center">
                        <Tooltip title="Edit">
                          <IconButton size="small" onClick={() => handleEdit(sys)}>
                            <EditIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                        <Tooltip title="Delete">
                          <IconButton size="small" onClick={() => handleDeleteClick(sys)} color="error">
                            <DeleteIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      </TableCell>
                    </TableRow>
                  ))}

              {!isLoading && systems.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7} align="center" sx={{ py: 4 }}>
                    <Typography variant="body2" color="text.secondary">
                      No ERP systems found. Click "Add ERP System" to create one.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Paper>

      {/* Create/Edit Dialog */}
      <ERPSystemDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        system={editingSystem}
        onSave={handleSave}
        isSaving={createMutation.isPending || updateMutation.isPending}
      />

      {/* Delete Confirmation */}
      <Dialog open={!!deleteConfirmId} onClose={() => setDeleteConfirmId(null)} maxWidth="xs" fullWidth>
        <DialogTitle>Delete ERP System</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will permanently remove <strong>{deleteConfirmName}</strong>.
            If this system has modules or entity types, the delete will be blocked by the backend.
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

interface DialogProps {
  open: boolean;
  onClose: () => void;
  system: ERPSystemResponse | null;
  onSave: (data: Partial<ERPSystemResponse>) => void;
  isSaving: boolean;
}

interface ERPSystemForm {
  system_code: string;
  system_name: string;
  vendor: string;
  version: string;
  description: string;
  supports_fbdi: boolean;
  supports_rest_api: boolean;
  supports_soap_api: boolean;
  is_active: boolean;
  documentation_url: string;
}

const EMPTY_FORM: ERPSystemForm = {
  system_code: '',
  system_name: '',
  vendor: '',
  version: '',
  description: '',
  supports_fbdi: false,
  supports_rest_api: false,
  supports_soap_api: false,
  is_active: true,
  documentation_url: '',
};

function ERPSystemDialog({ open, onClose, system, onSave, isSaving }: DialogProps) {
  const isEdit = !!system;
  const [form, setForm] = useState<ERPSystemForm>(EMPTY_FORM);

  React.useEffect(() => {
    if (open) {
      if (system) {
        setForm({
          system_code: system.system_code,
          system_name: system.system_name,
          vendor: system.vendor,
          version: system.version ?? '',
          description: system.description ?? '',
          supports_fbdi: system.supports_fbdi,
          supports_rest_api: system.supports_rest_api,
          supports_soap_api: system.supports_soap_api,
          is_active: system.is_active,
          documentation_url: system.documentation_url ?? '',
        });
      } else {
        setForm(EMPTY_FORM);
      }
    }
  }, [open, system]);

  const updateField = <K extends keyof ERPSystemForm>(field: K, value: ERPSystemForm[K]) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave({
      system_code: form.system_code,
      system_name: form.system_name,
      vendor: form.vendor,
      version: form.version || undefined,
      description: form.description || undefined,
      supports_fbdi: form.supports_fbdi,
      supports_rest_api: form.supports_rest_api,
      supports_soap_api: form.supports_soap_api,
      is_active: form.is_active,
      documentation_url: form.documentation_url || undefined,
    } as Partial<ERPSystemResponse>);
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <form onSubmit={handleSubmit}>
        <DialogTitle>{isEdit ? `Edit: ${system.system_name}` : 'Add ERP System'}</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 1 }}>
          {/* Row 1: Code + Name */}
          <Box sx={{ display: 'flex', gap: 2, mt: 1 }}>
            <TextField
              label="System Code"
              value={form.system_code}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('system_code', e.target.value.toUpperCase())}
              required
              size="small"
              sx={{ flex: 1 }}
              inputProps={{ maxLength: 50 }}
              placeholder="e.g. ORACLE_FUSION"
              helperText="Unique identifier (uppercase)"
            />
            <TextField
              label="System Name"
              value={form.system_name}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('system_name', e.target.value)}
              required
              size="small"
              sx={{ flex: 1.5 }}
              inputProps={{ maxLength: 255 }}
              placeholder="e.g. Oracle Fusion Cloud"
            />
          </Box>

          {/* Row 2: Vendor + Version */}
          <Box sx={{ display: 'flex', gap: 2 }}>
            <TextField
              label="Vendor"
              value={form.vendor}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('vendor', e.target.value)}
              required
              size="small"
              sx={{ flex: 1 }}
              placeholder="e.g. Oracle"
            />
            <TextField
              label="Version"
              value={form.version}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('version', e.target.value)}
              size="small"
              sx={{ flex: 1 }}
              placeholder="e.g. 24A"
            />
          </Box>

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

          {/* Capabilities */}
          <Box>
            <Typography variant="caption" color="text.secondary" sx={{ mb: 0.5, display: 'block' }}>
              Integration Capabilities
            </Typography>
            <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
              <FormControlLabel
                control={
                  <Switch
                    checked={form.supports_fbdi}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('supports_fbdi', e.target.checked)}
                    size="small"
                  />
                }
                label="FBDI"
                sx={{ '& .MuiFormControlLabel-label': { fontSize: '0.82rem' } }}
              />
              <FormControlLabel
                control={
                  <Switch
                    checked={form.supports_rest_api}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('supports_rest_api', e.target.checked)}
                    size="small"
                  />
                }
                label="REST API"
                sx={{ '& .MuiFormControlLabel-label': { fontSize: '0.82rem' } }}
              />
              <FormControlLabel
                control={
                  <Switch
                    checked={form.supports_soap_api}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('supports_soap_api', e.target.checked)}
                    size="small"
                  />
                }
                label="SOAP"
                sx={{ '& .MuiFormControlLabel-label': { fontSize: '0.82rem' } }}
              />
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
            </Box>
          </Box>

          {/* Documentation URL */}
          <TextField
            label="Documentation URL"
            value={form.documentation_url}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateField('documentation_url', e.target.value)}
            size="small"
            placeholder="https://docs.oracle.com/..."
          />
        </DialogContent>

        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={onClose} size="small">Cancel</Button>
          <Button
            type="submit"
            variant="contained"
            size="small"
            disabled={isSaving || !form.system_code || !form.system_name || !form.vendor}
            sx={{ textTransform: 'none' }}
          >
            {isSaving ? 'Saving…' : isEdit ? 'Update ERP System' : 'Create ERP System'}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}
