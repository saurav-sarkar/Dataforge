// ═══════════════════════════════════════════════════════════
// MappingLinesCanvas — SVG overlay with Bezier connection lines
// Tracks field positions via ResizeObserver and draws lines
// between source (left) and target (right) fields
// ═══════════════════════════════════════════════════════════

import { useRef, useEffect, useState, useMemo, useCallback } from 'react'
import type { FieldMappingBulkItem, MappingType } from '@/lib/schema-mapping-types'
import { MAPPING_LINE_STYLES } from '@/lib/schema-mapping-types'

interface MappingLinesCanvasProps {
  localFields: FieldMappingBulkItem[] | null
  sourceTableId: string | null
  selectedFieldId: string | null
  hoveredFieldId: string | null
  onLineClick: (targetFieldName: string) => void
  containerRef: React.RefObject<HTMLDivElement | null>
}

interface LineData {
  id: string
  sourceId: string
  targetId: string
  mappingType: MappingType
  targetFieldName: string
}

export default function MappingLinesCanvas({
  localFields, sourceTableId, selectedFieldId, hoveredFieldId,
  onLineClick, containerRef,
}: MappingLinesCanvasProps) {
  const svgRef = useRef<SVGSVGElement>(null)
  const [positions, setPositions] = useState<Map<string, DOMRect>>(new Map())
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 })

  // ── Scan field positions ────────────────────────────────
  const scanPositions = useCallback(() => {
    const container = containerRef.current
    if (!container) return

    const rect = container.getBoundingClientRect()
    setDimensions({ width: rect.width, height: rect.height })

    const map = new Map<string, DOMRect>()
    const fields = container.querySelectorAll('[data-field-id]')
    fields.forEach((el) => {
      const id = el.getAttribute('data-field-id')
      if (id) {
        const fieldRect = el.getBoundingClientRect()
        map.set(id, fieldRect)
      }
    })
    setPositions(map)
  }, [containerRef])

  // ── ResizeObserver + MutationObserver for position tracking ──
  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    scanPositions()

    const resizeObs = new ResizeObserver(() => scanPositions())
    resizeObs.observe(container)

    const mutationObs = new MutationObserver(() => {
      // Debounce rescan after DOM changes
      requestAnimationFrame(scanPositions)
    })
    mutationObs.observe(container, { childList: true, subtree: true, attributes: true })

    // Also rescan on scroll
    const handleScroll = () => requestAnimationFrame(scanPositions)
    container.addEventListener('scroll', handleScroll, true)

    return () => {
      resizeObs.disconnect()
      mutationObs.disconnect()
      container.removeEventListener('scroll', handleScroll, true)
    }
  }, [containerRef, scanPositions])

  // Rescan when localFields change
  useEffect(() => {
    requestAnimationFrame(scanPositions)
  }, [localFields, scanPositions])

  // ── Build line data from field mappings ──────────────────
  const lines = useMemo<LineData[]>(() => {
    if (!localFields || !sourceTableId) return []

    return localFields
      .filter((f) => f.mapping_type !== 'unmapped' && f.source_field_name)
      .map((f) => ({
        id: `line-${f.target_field_name}`,
        sourceId: `${sourceTableId}::${f.source_field_name}`,
        targetId: `target::${f.target_field_name}`,
        mappingType: f.mapping_type as MappingType,
        targetFieldName: f.target_field_name,
      }))
  }, [localFields, sourceTableId])

  // Don't render anything if no lines to draw
  if (lines.length === 0) {
    return null
  }

  // ── Render SVG lines ────────────────────────────────────
  const containerRect = containerRef.current?.getBoundingClientRect()

  return (
    <svg
      ref={svgRef}
      className="absolute inset-0 pointer-events-none"
      style={{ zIndex: 10 }}
      width={dimensions.width}
      height={dimensions.height}
    >
      {lines.map((line) => {
        const sourceRect = positions.get(line.sourceId)
        const targetRect = positions.get(line.targetId)
        if (!sourceRect || !targetRect || !containerRect) return null

        // Calculate positions relative to container
        const sx = sourceRect.right - containerRect.left
        const sy = sourceRect.top + sourceRect.height / 2 - containerRect.top
        const tx = targetRect.left - containerRect.left
        const ty = targetRect.top + targetRect.height / 2 - containerRect.top

        // Skip lines that would be outside visible bounds or have zero-size rects
        if (
          sourceRect.width < 2 || targetRect.width < 2 ||
          sy < 0 || sy > dimensions.height ||
          ty < 0 || ty > dimensions.height
        ) {
          return null
        }

        // Cubic Bezier control points
        const dx = Math.abs(tx - sx)
        const cpOffset = Math.max(dx * 0.4, 40)
        const cp1x = sx + cpOffset
        const cp1y = sy
        const cp2x = tx - cpOffset
        const cp2y = ty

        const path = `M ${sx} ${sy} C ${cp1x} ${cp1y}, ${cp2x} ${cp2y}, ${tx} ${ty}`

        const style = MAPPING_LINE_STYLES[line.mappingType] || MAPPING_LINE_STYLES.direct
        const isHighlighted =
          selectedFieldId === line.targetFieldName ||
          hoveredFieldId === line.sourceId ||
          hoveredFieldId === line.targetId

        return (
          <g key={line.id}>
            {/* Invisible wider path for click target */}
            <path
              d={path}
              fill="none"
              stroke="transparent"
              strokeWidth={12}
              className="pointer-events-auto cursor-pointer"
              onClick={() => onLineClick(line.targetFieldName)}
            />
            {/* Visible line */}
            <path
              d={path}
              fill="none"
              stroke={style.stroke}
              strokeWidth={isHighlighted ? 2.5 : 1.5}
              strokeDasharray={style.dashArray}
              strokeLinecap="round"
              opacity={isHighlighted ? 1 : 0.6}
              className="transition-all duration-150"
            />
            {/* Source dot */}
            <circle
              cx={sx}
              cy={sy}
              r={isHighlighted ? 4 : 3}
              fill={style.stroke}
              opacity={isHighlighted ? 1 : 0.6}
            />
            {/* Target dot */}
            <circle
              cx={tx}
              cy={ty}
              r={isHighlighted ? 4 : 3}
              fill={style.stroke}
              opacity={isHighlighted ? 1 : 0.6}
            />
          </g>
        )
      })}
    </svg>
  )
}
