/**
 * CollectionCard — individual collection card used by CollectionList.
 *
 * Glass card with arc-type badge, ripeness bar, atom count, and source
 * boundary indicator. Teal left border when selected, hover glow.
 */
import React, { useState } from 'react'
import type { CollectionResponse } from '../../lib/api-client'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface CollectionCardProps {
  collection: CollectionResponse
  selected: boolean
  onClick: () => void
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const ARC_COLORS: Record<string, string> = {
  FLASH: 'var(--cove-arc-flash, #06b6d4)',
  STANDARD: 'var(--cove-arc-standard, #8b5cf6)',
  SAGA: 'var(--cove-arc-saga, #f59e0b)',
}

function ripenessColor(score: number): string {
  if (score >= 0.7) return 'var(--cove-ripeness-high, #14b8a6)'
  if (score >= 0.3) return 'var(--cove-ripeness-mid, #f59e0b)'
  return 'var(--cove-ripeness-low, #4a5568)'
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function CollectionCard({ collection, selected, onClick }: CollectionCardProps): React.JSX.Element {
  const [hovered, setHovered] = useState(false)

  const arcColor = ARC_COLORS[collection.arc_type] ?? ARC_COLORS.STANDARD
  const ripColor = ripenessColor(collection.ripeness_score)
  const isInternal = collection.source_boundary === 'internal'

  return (
    <button
      type="button"
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 'var(--space-xs)',
        width: '100%',
        padding: 'var(--space-sm) var(--space-md)',
        background: hovered ? 'var(--bg-card-hover)' : 'var(--glass-bg)',
        border: '1px solid',
        borderColor: hovered ? 'var(--border-glow)' : 'var(--glass-border)',
        borderLeft: selected ? '3px solid var(--accent-teal)' : '1px solid',
        borderLeftColor: selected ? 'var(--accent-teal)' : hovered ? 'var(--border-glow)' : 'var(--glass-border)',
        borderRadius: 'var(--radius-md)',
        cursor: 'pointer',
        textAlign: 'left',
        transition: 'var(--transition-fast)',
        outline: 'none',
        fontFamily: 'inherit',
        boxShadow: selected ? '0 0 12px rgba(20,184,166,0.08)' : 'none',
      }}
    >
      {/* Row 1: title + arc badge */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-sm)', minWidth: 0 }}>
        <span
          style={{
            flex: 1,
            fontSize: '13px',
            fontWeight: 500,
            color: collection.title ? 'var(--text-primary)' : 'var(--text-muted)',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}
        >
          {collection.title || 'Untitled'}
        </span>

        {/* Arc type badge */}
        <span
          style={{
            flexShrink: 0,
            fontSize: '10px',
            fontWeight: 600,
            textTransform: 'uppercase',
            letterSpacing: '0.04em',
            padding: '1px 6px',
            borderRadius: 'var(--radius-sm)',
            color: arcColor,
            background: `color-mix(in srgb, ${arcColor} 12%, transparent)`,
          }}
        >
          {collection.arc_type}
        </span>
      </div>

      {/* Row 2: atom count + source boundary */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-sm)', fontSize: '11px', color: 'var(--text-secondary)' }}>
        <span>{collection.atom_count} atom{collection.atom_count !== 1 ? 's' : ''}</span>
        <span style={{ opacity: 0.4 }}>|</span>
        <span title={isInternal ? 'Internal only' : 'Exportable'} style={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          {isInternal ? (
            <LockIcon />
          ) : (
            <GlobeIcon />
          )}
          {isInternal ? 'Internal' : 'Exportable'}
        </span>
      </div>

      {/* Row 3: ripeness bar */}
      <div
        style={{
          width: '100%',
          height: 3,
          borderRadius: 2,
          background: 'var(--bg-void)',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            width: `${Math.max(0, Math.min(100, collection.ripeness_score * 100))}%`,
            height: '100%',
            borderRadius: 2,
            background: ripColor,
            transition: 'width var(--transition-normal)',
          }}
        />
      </div>
    </button>
  )
}

// ---------------------------------------------------------------------------
// Inline SVG icons (14x14, no external deps)
// ---------------------------------------------------------------------------

function LockIcon(): React.JSX.Element {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
      <path d="M7 11V7a5 5 0 0110 0v4" />
    </svg>
  )
}

function GlobeIcon(): React.JSX.Element {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" />
      <ellipse cx="12" cy="12" rx="4" ry="10" />
      <path d="M2 12h20" />
    </svg>
  )
}
