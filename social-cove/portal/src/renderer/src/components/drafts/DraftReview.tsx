/**
 * DraftReview — review panel showing the current draft for a selected collection.
 *
 * Top: template/platform/status badges. Center: draft content. Bottom: action
 * bar (Inject Feedback, Approve to Queue, Kill). If approved/killed, buttons
 * are disabled and status label is shown.
 */
import React, { useState } from 'react'
import type { DraftResponse } from '../../lib/api-client'
import InjectionFlow from './InjectionFlow'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface DraftReviewProps {
  draft: DraftResponse | null
  onInject: (notes: string) => void
  onApprove: () => void
  onKill: () => void
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const STATUS_COLORS: Record<string, { bg: string; fg: string }> = {
  draft: { bg: 'var(--accent-teal-dim)', fg: 'var(--accent-teal)' },
  approved: { bg: 'color-mix(in srgb, var(--success) 12%, transparent)', fg: 'var(--success)' },
  posted: { bg: 'color-mix(in srgb, var(--success) 12%, transparent)', fg: 'var(--success)' },
  killed: { bg: 'color-mix(in srgb, var(--error) 12%, transparent)', fg: 'var(--error)' },
}

function statusStyle(status: string): { bg: string; fg: string } {
  return STATUS_COLORS[status] ?? STATUS_COLORS.draft
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function Badge({ label, bg, fg }: { label: string; bg: string; fg: string }): React.JSX.Element {
  return (
    <span
      style={{
        display: 'inline-block',
        padding: '2px 8px',
        fontSize: '10px',
        fontWeight: 600,
        textTransform: 'uppercase',
        letterSpacing: '0.04em',
        borderRadius: 'var(--radius-sm)',
        background: bg,
        color: fg,
        whiteSpace: 'nowrap',
      }}
    >
      {label}
    </span>
  )
}

function ActionButton({
  label,
  variant,
  disabled,
  onClick,
}: {
  label: string
  variant: 'teal-outline' | 'teal-filled' | 'red-outline'
  disabled: boolean
  onClick: () => void
}): React.JSX.Element {
  const [hovered, setHovered] = useState(false)

  const styles: Record<typeof variant, React.CSSProperties> = {
    'teal-outline': {
      background: hovered && !disabled ? 'var(--accent-teal-dim)' : 'transparent',
      border: '1px solid var(--accent-teal)',
      color: disabled ? 'var(--text-muted)' : 'var(--accent-teal)',
    },
    'teal-filled': {
      background: disabled
        ? 'var(--bg-card)'
        : hovered
          ? 'color-mix(in srgb, var(--accent-teal) 90%, white)'
          : 'var(--accent-teal)',
      border: 'none',
      color: disabled ? 'var(--text-muted)' : 'var(--bg-void)',
    },
    'red-outline': {
      background: hovered && !disabled ? 'color-mix(in srgb, var(--error) 8%, transparent)' : 'transparent',
      border: '1px solid var(--error)',
      color: disabled ? 'var(--text-muted)' : 'var(--error)',
    },
  }

  const s = styles[variant]

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        ...s,
        padding: 'var(--space-xs) var(--space-md)',
        borderRadius: 'var(--radius-sm)',
        fontSize: '12px',
        fontWeight: 600,
        cursor: disabled ? 'not-allowed' : 'pointer',
        transition: 'var(--transition-fast)',
        fontFamily: 'inherit',
        opacity: disabled ? 0.5 : 1,
        borderColor: disabled ? 'var(--border-subtle)' : undefined,
      }}
    >
      {label}
    </button>
  )
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function DraftReview({ draft, onInject, onApprove, onKill }: DraftReviewProps): React.JSX.Element {
  const [showInjection, setShowInjection] = useState(false)

  // No draft selected
  if (!draft) {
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
        }}
      >
        Select a collection with a draft to review
      </div>
    )
  }

  const { status, template_id, platform, content } = draft
  const terminal = status === 'approved' || status === 'killed' || status === 'posted'
  const st = statusStyle(status)

  function handleInjectSubmit(notes: string): void {
    setShowInjection(false)
    onInject(notes)
  }

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: 'var(--glass-bg)',
        border: '1px solid var(--glass-border)',
        borderRadius: 'var(--radius-card)',
        overflow: 'hidden',
      }}
    >
      {/* Top: badges */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 'var(--space-sm)',
          flexWrap: 'wrap',
          padding: 'var(--space-sm) var(--space-md)',
          borderBottom: '1px solid var(--border-subtle)',
        }}
      >
        {template_id && (
          <Badge label={template_id} bg="var(--accent-teal-dim)" fg="var(--accent-teal)" />
        )}
        {platform && (
          <Badge label={platform} bg="color-mix(in srgb, var(--cove-arc-standard) 12%, transparent)" fg="var(--cove-arc-standard, #8b5cf6)" />
        )}
        <Badge label={status} bg={st.bg} fg={st.fg} />

        {/* Version */}
        <span style={{ marginLeft: 'auto', fontSize: '10px', color: 'var(--text-muted)' }}>
          v{draft.version}
        </span>
      </div>

      {/* Center: content */}
      <div
        style={{
          flex: 1,
          padding: 'var(--space-md)',
          overflowY: 'auto',
          fontSize: '14px',
          lineHeight: 1.7,
          color: 'var(--text-primary)',
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-word',
        }}
      >
        {content || (
          <span style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>Empty draft</span>
        )}
      </div>

      {/* Injection panel (slides up) */}
      {showInjection && (
        <InjectionFlow
          currentContent={content}
          onSubmit={handleInjectSubmit}
          onCancel={() => setShowInjection(false)}
        />
      )}

      {/* Bottom: action bar */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 'var(--space-sm)',
          padding: 'var(--space-sm) var(--space-md)',
          borderTop: '1px solid var(--border-subtle)',
          flexWrap: 'wrap',
        }}
      >
        {terminal ? (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-sm)',
              fontSize: '12px',
              fontWeight: 600,
              color: st.fg,
            }}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                background: st.fg,
              }}
            />
            {status === 'approved' ? 'Approved for queue' : status === 'posted' ? 'Posted' : 'Killed'}
          </div>
        ) : (
          <>
            <ActionButton
              label="Inject Feedback"
              variant="teal-outline"
              disabled={showInjection}
              onClick={() => setShowInjection(true)}
            />
            <ActionButton
              label="Approve to Queue"
              variant="teal-filled"
              disabled={false}
              onClick={onApprove}
            />
            <div style={{ flex: 1 }} />
            <ActionButton
              label="Kill"
              variant="red-outline"
              disabled={false}
              onClick={onKill}
            />
          </>
        )}
      </div>
    </div>
  )
}
