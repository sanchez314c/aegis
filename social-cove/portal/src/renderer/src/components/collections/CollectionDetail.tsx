import React from 'react'
import type { AtomResponse, CollectionResponse } from '../../lib/api-client'

interface CollectionDetailProps {
  collection: CollectionResponse | null
  atoms: AtomResponse[]
}

const ATOM_TYPE_COLORS: Record<string, string> = {
  TECHNIQUE: '#06b6d4',
  DECISION: '#8b5cf6',
  METRIC: '#f59e0b',
  OPINION: '#ec4899',
  FRUSTRATION: '#ef4444',
  BREAKTHROUGH: '#22c55e',
  COMBINATION: '#64748b',
}

export default function CollectionDetail({ collection, atoms }: CollectionDetailProps): React.JSX.Element {
  if (!collection) {
    return (
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        height: '100%',
        color: 'var(--text-muted)',
        fontSize: '13px',
      }}>
        Click a collection to see its atoms
      </div>
    )
  }

  return (
    <div style={{ padding: 'var(--space-md)', overflow: 'auto', height: '100%' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: 'var(--space-sm)',
        marginBottom: 'var(--space-md)',
      }}>
        <h3 style={{
          margin: 0,
          fontSize: '14px',
          fontWeight: 600,
          color: 'var(--text-primary)',
          flex: 1,
        }}>
          {collection.title || 'Untitled'}
        </h3>
        <span style={{
          fontSize: '11px',
          color: 'var(--text-secondary)',
        }}>
          {atoms.length} atom{atoms.length !== 1 ? 's' : ''}
        </span>
      </div>

      {atoms.length === 0 ? (
        <div style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
          Loading atoms...
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-sm)' }}>
          {atoms.map((atom) => (
            <div
              key={atom.id}
              style={{
                padding: 'var(--space-sm) var(--space-md)',
                background: 'var(--glass-bg)',
                border: '1px solid var(--glass-border)',
                borderRadius: 'var(--radius-md)',
                fontSize: '12px',
                lineHeight: 1.5,
              }}
            >
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-xs)',
                marginBottom: 'var(--space-xs)',
              }}>
                <span style={{
                  fontSize: '10px',
                  fontWeight: 600,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                  padding: '1px 5px',
                  borderRadius: 'var(--radius-sm)',
                  color: ATOM_TYPE_COLORS[atom.atom_type] ?? '#64748b',
                  background: `color-mix(in srgb, ${ATOM_TYPE_COLORS[atom.atom_type] ?? '#64748b'} 12%, transparent)`,
                }}>
                  {atom.atom_type}
                </span>
                <span style={{
                  fontSize: '10px',
                  color: 'var(--text-muted)',
                }}>
                  {atom.sensitivity === 'BLOCKED' ? 'BLOCKED' : atom.sensitivity === 'CAUTION' ? 'CAUTION' : ''}
                </span>
                {atom.recurrence_count > 1 && (
                  <span style={{
                    fontSize: '10px',
                    color: 'var(--accent-teal)',
                  }}>
                    {atom.recurrence_count}x recurring
                  </span>
                )}
              </div>
              <div style={{ color: 'var(--text-primary)' }}>
                {atom.content}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
