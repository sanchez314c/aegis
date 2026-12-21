/**
 * InjectionFlow — split view panel for draft injection feedback.
 *
 * Slides up from the bottom of the DraftReview area. Textarea for notes,
 * submit and cancel buttons. Parent handles the rewrite display after submit.
 */
import React, { useState, useRef, useEffect } from 'react'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface InjectionFlowProps {
  currentContent: string
  onSubmit: (notes: string) => void
  onCancel: () => void
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function InjectionFlow({ currentContent, onSubmit, onCancel }: InjectionFlowProps): React.JSX.Element {
  const [notes, setNotes] = useState('')
  const [submitHover, setSubmitHover] = useState(false)
  const [cancelHover, setCancelHover] = useState(false)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  // Auto-focus the textarea on mount
  useEffect(() => {
    textareaRef.current?.focus()
  }, [])

  function handleSubmit(): void {
    const trimmed = notes.trim()
    if (!trimmed) return
    onSubmit(trimmed)
  }

  function handleKeyDown(e: React.KeyboardEvent): void {
    // Ctrl/Cmd + Enter submits
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      e.preventDefault()
      handleSubmit()
    }
    // Escape cancels
    if (e.key === 'Escape') {
      e.preventDefault()
      onCancel()
    }
  }

  return (
    <div
      style={{
        background: 'var(--glass-bg)',
        borderTop: '1px solid var(--border-subtle)',
        borderRadius: '0 0 var(--radius-card) var(--radius-card)',
        padding: 'var(--space-md)',
        display: 'flex',
        flexDirection: 'column',
        gap: 'var(--space-sm)',
        animation: 'slideUp 200ms ease-out',
      }}
    >
      {/* Current draft preview (collapsed) */}
      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: 'var(--space-xs)' }}>
        Current draft ({currentContent.length} chars)
      </div>

      <textarea
        ref={textareaRef}
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="What should change? Add context, adjust tone, sharpen the angle..."
        rows={4}
        style={{
          width: '100%',
          minHeight: 96,
          padding: 'var(--space-sm)',
          background: 'var(--bg-surface)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-sm)',
          color: 'var(--text-primary)',
          fontSize: '13px',
          lineHeight: 1.6,
          resize: 'vertical',
          fontFamily: 'inherit',
          outline: 'none',
          transition: 'border-color var(--transition-fast)',
        }}
        onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--border-glow)' }}
        onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border-subtle)' }}
      />

      {/* Actions */}
      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 'var(--space-sm)' }}>
        <button
          type="button"
          onClick={onCancel}
          onMouseEnter={() => setCancelHover(true)}
          onMouseLeave={() => setCancelHover(false)}
          style={{
            padding: 'var(--space-xs) var(--space-md)',
            background: 'transparent',
            border: '1px solid transparent',
            borderRadius: 'var(--radius-sm)',
            color: cancelHover ? 'var(--text-primary)' : 'var(--text-secondary)',
            fontSize: '12px',
            fontWeight: 500,
            cursor: 'pointer',
            transition: 'var(--transition-fast)',
            fontFamily: 'inherit',
          }}
        >
          Cancel
        </button>

        <button
          type="button"
          onClick={handleSubmit}
          disabled={!notes.trim()}
          onMouseEnter={() => setSubmitHover(true)}
          onMouseLeave={() => setSubmitHover(false)}
          style={{
            padding: 'var(--space-xs) var(--space-md)',
            background: notes.trim()
              ? submitHover ? 'color-mix(in srgb, var(--accent-teal) 90%, white)' : 'var(--accent-teal)'
              : 'var(--bg-card)',
            border: 'none',
            borderRadius: 'var(--radius-sm)',
            color: notes.trim() ? 'var(--bg-void)' : 'var(--text-muted)',
            fontSize: '12px',
            fontWeight: 600,
            cursor: notes.trim() ? 'pointer' : 'not-allowed',
            transition: 'var(--transition-fast)',
            fontFamily: 'inherit',
          }}
        >
          Submit Feedback
        </button>
      </div>

      {/* Hint */}
      <div style={{ fontSize: '10px', color: 'var(--text-muted)', textAlign: 'right' }}>
        Ctrl+Enter to submit, Esc to cancel
      </div>

      {/* Slide-up animation keyframe injected once */}
      <style>{`
        @keyframes slideUp {
          from { transform: translateY(12px); opacity: 0; }
          to { transform: translateY(0); opacity: 1; }
        }
      `}</style>
    </div>
  )
}
