import { useUI } from '../../stores/ui'
import { useEffect, useCallback } from 'react'

const styles = {
  overlay: {
    position: 'fixed' as const,
    inset: 0,
    background: 'var(--bg-modal)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 100,
    backdropFilter: 'blur(8px)',
  },
  card: {
    background: 'var(--gradient-card)',
    border: '1px solid var(--glass-border)',
    borderRadius: 'var(--radius-card)',
    padding: 'var(--space-xl)',
    width: '380px',
    maxWidth: '90vw',
    position: 'relative' as const,
    boxShadow: 'var(--shadow-xl)',
  },
  highlight: {
    position: 'absolute' as const,
    top: 0,
    left: 0,
    right: 0,
    height: '1px',
    background: 'linear-gradient(90deg, transparent, var(--glass-highlight), transparent)',
    pointerEvents: 'none' as const,
    borderRadius: 'var(--radius-card) var(--radius-card) 0 0',
  },
  title: {
    color: 'var(--accent-teal)',
    fontSize: 'var(--fs-xl)',
    fontWeight: 'var(--fw-heading)',
    marginBottom: 'var(--space-xs)',
  },
  version: {
    color: 'var(--text-muted)',
    fontSize: 'var(--fs-sm)',
    marginBottom: 'var(--space-lg)',
  },
  description: {
    color: 'var(--text-secondary)',
    fontSize: 'var(--fs-base)',
    lineHeight: 'var(--lh-base)',
    marginBottom: 'var(--space-lg)',
  },
  author: {
    color: 'var(--text-dim)',
    fontSize: 'var(--fs-xs)',
    marginBottom: 'var(--space-lg)',
  },
  closeBtn: {
    width: '100%',
    padding: '10px',
    background: 'var(--bg-tertiary)',
    border: '1px solid var(--border-subtle)',
    borderRadius: 'var(--radius-button)',
    color: 'var(--text-secondary)',
    fontSize: 'var(--fs-sm)',
    fontWeight: 'var(--fw-meta)',
    cursor: 'pointer',
    transition: 'all var(--transition-fast)',
  },
} as const

export function AboutModal(): React.JSX.Element | null {
  const { aboutOpen, setAboutOpen } = useUI()

  const handleClose = useCallback(() => setAboutOpen(false), [setAboutOpen])

  useEffect(() => {
    if (!aboutOpen) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') handleClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [aboutOpen, handleClose])

  if (!aboutOpen) return null

  return (
    <div
      style={styles.overlay}
      onClick={(e) => {
        if (e.target === e.currentTarget) handleClose()
      }}
      role="dialog"
      aria-modal="true"
      aria-label="About Social Cove"
    >
      <div style={styles.card}>
        <div style={styles.highlight} />
        <div style={styles.title}>Social Cove</div>
        <div style={styles.version}>v0.1.0</div>
        <p style={styles.description}>
          Local-first semantic analysis engine for builders. Browse your content mirror,
          review AI-generated drafts, and manage your publishing pipeline from a single
          glass panel.
        </p>
        <div style={styles.author}>Jason Paul Michaels</div>
        <button
          style={styles.closeBtn}
          onClick={handleClose}
          onMouseEnter={(e) => {
            e.currentTarget.style.borderColor = 'var(--border-light)'
            e.currentTarget.style.color = 'var(--text-primary)'
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.borderColor = 'var(--border-subtle)'
            e.currentTarget.style.color = 'var(--text-secondary)'
          }}
        >
          Close
        </button>
      </div>
    </div>
  )
}
