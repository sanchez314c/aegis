/**
 * BuilderProfile -- expertise sparklines, growth trends, and timeline.
 *
 * Fetches data from /api/profile/* endpoints. Renders expertise areas as
 * inline SVG sparklines, growth trends as stacked bars, and a chronological
 * timeline of collection/draft events. Neo-Noir Glass tokens throughout.
 */
import React, { useEffect, useState } from 'react'
import { api, type ExpertiseArea, type GrowthTrend, type TimelineEvent } from '../../lib/api-client'

// ---------------------------------------------------------------------------
// Sparkline (inline SVG polyline)
// ---------------------------------------------------------------------------

function Sparkline({ data, width = 80, height = 24 }: { data: number[]; width?: number; height?: number }): React.JSX.Element {
  if (data.length === 0) return <svg width={width} height={height} />

  const max = Math.max(...data, 1)
  const step = width / Math.max(data.length - 1, 1)

  const points = data
    .map((v, i) => `${i * step},${height - (v / max) * (height - 4) - 2}`)
    .join(' ')

  return (
    <svg width={width} height={height} style={{ display: 'block' }}>
      <polyline
        points={points}
        fill="none"
        stroke="var(--accent-teal, #14b8a6)"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

// ---------------------------------------------------------------------------
// Growth bar
// ---------------------------------------------------------------------------

const TYPE_COLORS: Record<string, string> = {
  TECHNIQUE: 'var(--accent-teal, #14b8a6)',
  DECISION: 'var(--cove-arc-standard, #8b5cf6)',
  METRIC: 'var(--cove-arc-flash, #06b6d4)',
  OPINION: 'var(--cove-arc-saga, #f59e0b)',
  FRUSTRATION: '#ef4444',
  BREAKTHROUGH: '#22c55e',
  COMBINATION: '#a78bfa',
}

function GrowthBars({ trends }: { trends: GrowthTrend[] }): React.JSX.Element {
  if (trends.length === 0) {
    return <div style={{ color: 'var(--text-muted)', fontSize: '12px' }}>No growth data yet.</div>
  }

  // Compute max across all months for scaling
  const allCounts = trends.flatMap(t => t.monthly_counts)
  const maxCount = Math.max(...allCounts, 1)
  const months = trends[0]?.monthly_counts.length ?? 0

  return (
    <div style={{ display: 'flex', gap: 'var(--space-xs)', alignItems: 'flex-end', height: 64 }}>
      {Array.from({ length: months }, (_, mi) => {
        const total = trends.reduce((sum, t) => sum + (t.monthly_counts[mi] ?? 0), 0)
        const barHeight = Math.max(2, (total / maxCount) * 56)
        return (
          <div
            key={mi}
            style={{
              display: 'flex',
              flexDirection: 'column-reverse',
              width: 18,
              height: barHeight,
              borderRadius: 'var(--radius-sm, 4px)',
              overflow: 'hidden',
            }}
          >
            {trends.map(t => {
              const val = t.monthly_counts[mi] ?? 0
              if (val === 0) return null
              const segHeight = (val / total) * barHeight
              return (
                <div
                  key={t.atom_type}
                  title={`${t.atom_type}: ${val}`}
                  style={{
                    height: segHeight,
                    background: TYPE_COLORS[t.atom_type] ?? 'var(--text-muted)',
                    minHeight: val > 0 ? 2 : 0,
                  }}
                />
              )
            })}
          </div>
        )
      })}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Timeline entry
// ---------------------------------------------------------------------------

function TimelineEntry({ event }: { event: TimelineEvent }): React.JSX.Element {
  const isCollection = event.event_type === 'collection_formed'
  const dotColor = isCollection ? 'var(--accent-teal, #14b8a6)' : 'var(--cove-arc-saga, #f59e0b)'

  let dateStr = ''
  try {
    const d = new Date(event.timestamp)
    dateStr = d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
  } catch {
    dateStr = event.timestamp.slice(0, 10)
  }

  return (
    <div style={{ display: 'flex', gap: 'var(--space-sm)', alignItems: 'flex-start', padding: '4px 0' }}>
      <div style={{
        width: 8,
        height: 8,
        borderRadius: '50%',
        background: dotColor,
        marginTop: 4,
        flexShrink: 0,
      }} />
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ fontSize: '12px', color: 'var(--text-primary)', lineHeight: 1.4 }}>
          {event.description}
        </div>
        <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: 1 }}>
          {dateStr}
        </div>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Main component
// ---------------------------------------------------------------------------

export default function BuilderProfile(): React.JSX.Element {
  const [expertise, setExpertise] = useState<ExpertiseArea[]>([])
  const [growth, setGrowth] = useState<GrowthTrend[]>([])
  const [timeline, setTimeline] = useState<TimelineEvent[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const [exp, grw, tl] = await Promise.all([
          api.profileExpertise(),
          api.profileGrowth(),
          api.profileTimeline(),
        ])
        if (!cancelled) {
          setExpertise(exp)
          setGrowth(grw)
          setTimeline(tl)
        }
      } catch (err) {
        console.error('Failed to load profile data:', err)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    load()
    return () => { cancelled = true }
  }, [])

  if (loading) {
    return (
      <div style={{
        padding: 'var(--space-lg)',
        color: 'var(--text-muted)',
        fontSize: '13px',
      }}>
        Loading profile...
      </div>
    )
  }

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      gap: 'var(--space-lg)',
      padding: 'var(--space-lg)',
      maxWidth: 720,
    }}>
      {/* Header */}
      <h2 style={{
        margin: 0,
        fontSize: '16px',
        fontWeight: 600,
        color: 'var(--text-primary)',
        letterSpacing: '0.02em',
      }}>
        Builder Profile
      </h2>

      {/* Expertise sparklines */}
      <section>
        <h3 style={{
          margin: '0 0 var(--space-sm)',
          fontSize: '12px',
          fontWeight: 600,
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
          color: 'var(--text-secondary)',
        }}>
          Expertise
        </h3>

        {expertise.length === 0 ? (
          <div style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
            No expertise data yet. Ingest some content first.
          </div>
        ) : (
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
            gap: 'var(--space-sm)',
          }}>
            {expertise.map(area => (
              <div
                key={area.topic}
                style={{
                  padding: 'var(--space-sm) var(--space-md)',
                  background: 'var(--glass-bg)',
                  border: '1px solid var(--glass-border)',
                  borderRadius: 'var(--radius-md)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 'var(--space-xs)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{
                    fontSize: '12px',
                    fontWeight: 500,
                    color: 'var(--text-primary)',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}>
                    {area.topic}
                  </span>
                  <span style={{
                    fontSize: '11px',
                    color: 'var(--text-muted)',
                    flexShrink: 0,
                    marginLeft: 'var(--space-xs)',
                  }}>
                    {area.atom_count}
                  </span>
                </div>
                <Sparkline data={area.weeks.map(w => w.count)} />
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Growth trends */}
      <section>
        <h3 style={{
          margin: '0 0 var(--space-sm)',
          fontSize: '12px',
          fontWeight: 600,
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
          color: 'var(--text-secondary)',
        }}>
          Growth
        </h3>

        <div style={{
          padding: 'var(--space-sm) var(--space-md)',
          background: 'var(--glass-bg)',
          border: '1px solid var(--glass-border)',
          borderRadius: 'var(--radius-md)',
        }}>
          <GrowthBars trends={growth} />
          {growth.length > 0 && (
            <div style={{
              display: 'flex',
              gap: 'var(--space-sm)',
              marginTop: 'var(--space-xs)',
              flexWrap: 'wrap',
            }}>
              {growth.map(t => (
                <div key={t.atom_type} style={{ display: 'flex', alignItems: 'center', gap: 3 }}>
                  <div style={{
                    width: 8,
                    height: 8,
                    borderRadius: 2,
                    background: TYPE_COLORS[t.atom_type] ?? 'var(--text-muted)',
                  }} />
                  <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
                    {t.atom_type}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Timeline */}
      <section>
        <h3 style={{
          margin: '0 0 var(--space-sm)',
          fontSize: '12px',
          fontWeight: 600,
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
          color: 'var(--text-secondary)',
        }}>
          Timeline
        </h3>

        <div style={{
          padding: 'var(--space-sm) var(--space-md)',
          background: 'var(--glass-bg)',
          border: '1px solid var(--glass-border)',
          borderRadius: 'var(--radius-md)',
          maxHeight: 300,
          overflowY: 'auto',
        }}>
          {timeline.length === 0 ? (
            <div style={{ color: 'var(--text-muted)', fontSize: '12px' }}>No events yet.</div>
          ) : (
            timeline.map((event, i) => <TimelineEntry key={`${event.timestamp}-${i}`} event={event} />)
          )}
        </div>
      </section>
    </div>
  )
}
