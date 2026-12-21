/**
 * CollectionList — three-section list of collections bucketed by ripeness.
 *
 * Sections: Ready to Post (>= 0.7), Developing (0.3-0.7), Aging Out (< 0.3).
 * Each section has a count header. Empty states per section and overall.
 */
import React from 'react'
import type { CollectionResponse } from '../../lib/api-client'
import CollectionCard from './CollectionCard'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface CollectionListProps {
  collections: CollectionResponse[]
  selectedId: string | null
  onSelect: (id: string) => void
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

interface Section {
  label: string
  dotColor: string
  items: CollectionResponse[]
  emptyText: string
}

function bucketCollections(collections: CollectionResponse[]): Section[] {
  const ready: CollectionResponse[] = []
  const developing: CollectionResponse[] = []
  const aging: CollectionResponse[] = []

  for (const c of collections) {
    if (c.ripeness_score >= 0.7) ready.push(c)
    else if (c.ripeness_score >= 0.3) developing.push(c)
    else aging.push(c)
  }

  // Sort ready by created_at desc
  ready.sort((a, b) => {
    if (!a.created_at || !b.created_at) return 0
    return b.created_at.localeCompare(a.created_at)
  })

  // Sort developing by ripeness desc
  developing.sort((a, b) => b.ripeness_score - a.ripeness_score)

  // Sort aging by ripeness asc (lowest first)
  aging.sort((a, b) => a.ripeness_score - b.ripeness_score)

  return [
    { label: 'Ready to Post', dotColor: 'var(--cove-ripeness-high, #14b8a6)', items: ready, emptyText: 'None yet' },
    { label: 'Developing', dotColor: 'var(--cove-ripeness-mid, #f59e0b)', items: developing, emptyText: 'None yet' },
    { label: 'Aging Out', dotColor: 'var(--cove-ripeness-low, #4a5568)', items: aging, emptyText: 'None yet' },
  ]
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function SectionHeader({ label, dotColor, count }: { label: string; dotColor: string; count: number }): React.JSX.Element {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 'var(--space-sm)',
        padding: 'var(--space-xs) 0',
        marginBottom: 'var(--space-xs)',
      }}
    >
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: '50%',
          background: dotColor,
          flexShrink: 0,
        }}
      />
      <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
        {label}
      </span>
      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>({count})</span>
    </div>
  )
}

function EmptySection({ text }: { text: string }): React.JSX.Element {
  return (
    <div style={{ padding: 'var(--space-sm) var(--space-md)', fontSize: '12px', fontStyle: 'italic', color: 'var(--text-muted)' }}>
      {text}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function CollectionList({ collections, selectedId, onSelect }: CollectionListProps): React.JSX.Element {
  // Overall empty state
  if (!collections || collections.length === 0) {
    return (
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          height: '100%',
          minHeight: 200,
          padding: 'var(--space-lg)',
          color: 'var(--text-muted)',
          fontSize: '13px',
          textAlign: 'center',
          lineHeight: 1.5,
        }}
      >
        Ingest some sessions to see collections appear here
      </div>
    )
  }

  const sections = bucketCollections(collections)

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 'var(--space-md)',
        padding: 'var(--space-sm)',
        overflowY: 'auto',
        height: '100%',
      }}
    >
      {sections.map((section) => (
        <div key={section.label}>
          <SectionHeader label={section.label} dotColor={section.dotColor} count={section.items.length} />

          {section.items.length === 0 ? (
            <EmptySection text={section.emptyText} />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-xs)' }}>
              {section.items.map((coll) => (
                <CollectionCard
                  key={coll.id}
                  collection={coll}
                  selected={coll.id === selectedId}
                  onClick={() => onSelect(coll.id)}
                />
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
