/**
 * WaveScopeTab
 * ─────────────────────────────────────────────────────────────────────────────
 * The "Scope" tab on the Wave detail page.
 * Composes three panels:
 *   1. Scope Summary Card — counts of OpCos, Entities, Sub-Entities, Batches, Files
 *   2. OpCo Assignment Panel — manage which OpCos are in scope for this wave
 *   3. Entity Assignment Panel — manage which entity types are in scope
 *
 * This tab is added to the Wave detail page tab structure:
 *   Overview | Scope (THIS) | Batches | Files | Progress
 *
 * File: frontend/src/pages/projects/WaveScopeTab.tsx
 */

import WaveScopeSummary from './WaveScopeSummary';
import OpCoAssignmentPanel from './OpCoAssignmentPanel';
import EntityAssignmentPanel from './EntityAssignmentPanel';

interface WaveScopeTabProps {
  waveId: string;
  projectId: string;
}

export default function WaveScopeTab({ waveId, projectId }: WaveScopeTabProps) {
  return (
    <div className="space-y-4">
      {/* Scope Summary — compact metrics bar */}
      <WaveScopeSummary waveId={waveId} />

      {/* Two-column layout on larger screens */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* OpCo Assignment (left) */}
        <OpCoAssignmentPanel waveId={waveId} />

        {/* Entity Assignment (right) */}
        <EntityAssignmentPanel waveId={waveId} projectId={projectId} />
      </div>
    </div>
  );
}
