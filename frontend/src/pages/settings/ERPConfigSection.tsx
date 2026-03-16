// ─── ERP Configuration Section ─────────────────────────────────────────
// frontend/src/pages/settings/ERPConfigSection.tsx
//
// Container for the 3 sub-tabs under Global Settings → ERP Configuration:
//   1. ERP Systems   → erp_systems table
//   2. ERP Modules   → erp_modules table
//   3. Entity Types  → entity_types + entity_relationships tables
//
// Design doc ref: Section 7.1 (Entity Hierarchy Refactoring)
// ────────────────────────────────────────────────────────────────────────

import React, { useState } from 'react';
import { Tabs, Tab, Box, Typography, Chip } from '@mui/material';
import {
  Storage as StorageIcon,
  ViewModule as ModuleIcon,
  AccountTree as EntityIcon,
} from '@mui/icons-material';
import ERPSystemsTab from './ERPSystemsTab';
import ERPModulesTab from './ERPModulesTab';
import EntityTypesTab from './EntityTypesTab';

// ─── Sub-Tab Definitions ───────────────────────────────────────────────

interface SubTabDef {
  id: string;
  label: string;
  icon: React.ReactElement;
  table: string;
  description: string;
}

const SUB_TABS: SubTabDef[] = [
  {
    id: 'erp-systems',
    label: 'ERP Systems',
    icon: <StorageIcon fontSize="small" />,
    table: 'erp_systems',
    description: 'Oracle Fusion, SAP, Workday, NetSuite system definitions.',
  },
  {
    id: 'erp-modules',
    label: 'ERP Modules',
    icon: <ModuleIcon fontSize="small" />,
    table: 'erp_modules',
    description: 'Modules per ERP system (Procurement, HCM, Financials, etc.).',
  },
  {
    id: 'entity-types',
    label: 'Entity Types',
    icon: <EntityIcon fontSize="small" />,
    table: 'entity_types',
    description: 'Entities, sub-entities, and parent-child relationships.',
  },
];

// ─── Component ─────────────────────────────────────────────────────────

export default function ERPConfigSection() {
  const [activeTab, setActiveTab] = useState(0);

  const handleTabChange = (_: React.SyntheticEvent, newValue: number) => {
    setActiveTab(newValue);
  };

  const currentTab = SUB_TABS[activeTab];

  return (
    <Box>
      {/* Sub-tab navigation */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 3 }}>
        <Tabs
          value={activeTab}
          onChange={handleTabChange}
          variant="standard"
          sx={{
            minHeight: 40,
            '& .MuiTab-root': {
              minHeight: 40,
              textTransform: 'none',
              fontWeight: 500,
              fontSize: '0.85rem',
              gap: 0.75,
            },
          }}
        >
          {SUB_TABS.map((tab) => (
            <Tab
              key={tab.id}
              icon={tab.icon}
              iconPosition="start"
              label={
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  {tab.label}
                  <Chip
                    label={tab.table}
                    size="small"
                    variant="outlined"
                    sx={{
                      height: 18,
                      fontSize: '0.65rem',
                      fontFamily: 'monospace',
                      '& .MuiChip-label': { px: 0.75 },
                    }}
                  />
                </Box>
              }
            />
          ))}
        </Tabs>
      </Box>

      {/* Tab description */}
      <Typography
        variant="body2"
        color="text.secondary"
        sx={{ mb: 2, fontSize: '0.8rem' }}
      >
        {currentTab.description}
      </Typography>

      {/* Tab content */}
      <Box>
        {activeTab === 0 && <ERPSystemsTab />}
        {activeTab === 1 && <ERPModulesTab />}
        {activeTab === 2 && <EntityTypesTab />}
      </Box>
    </Box>
  );
}

