import { useEffect, useState, useRef, useCallback } from 'react'

interface OnboardStatus {
  phase: string
  progress_pct: number
  atoms_found: number
  collections_formed: number
}

interface ExtractionProgressProps {
  onComplete: () => void
}

const POLL_INTERVAL_MS = 2000

const styles = {
  wrapper: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: 'var(--space-lg)',
    padding: 'var(--space-lg)',
    maxWidth: '520px',
    margin: '0 auto',
  },
  heading: {
    fontSize: 'var(--fs-lg)',
    fontWeight: 'var(--fw-heading)',
    color: 'var(--text-primary)',
    textAlign: 'center' as const,
  },
  phaseLabel: {
    fontSize: 'var(--fs-sm)',
    fontWeight: 'var(--fw-label)',
    letterSpacing: 'var(--ls-label)',
    textTransform: 'uppercase' as const,
    color: 'var(--accent-teal)',
    textAlign: 'center' as const,
  },
  barOuter: {
    width: '100%',
    height: '8px',
    background: 'var(--glass-bg)',
    borderRadius: 'var(--radius-sm)',
    overflow: 'hidden',
    border: '1px solid var(--border-subtle)',
  },
  barInner: (pct: number) => ({
    width: `${Math.min(pct, 100)}%`,
    height: '100%',
    background: 'var(--accent-teal)',
    borderRadius: 'var(--radius-sm)',
    transition: 'width 0.4s ease',
  }),
  stats: {
    display: 'flex',
    justifyContent: 'center' as const,
    gap: 'var(--space-xl)',
  },
  stat: {
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center' as const,
    gap: 'var(--space-xxs)',
  },
  statValue: {
    fontSize: 'var(--fs-xl)',
    fontWeight: 'var(--fw-heading)',
    color: 'var(--text-primary)',
    fontVariantNumeric: 'tabular-nums' as const,
  },
  statLabel: {
    fontSize: 'var(--fs-xs)',
    color: 'var(--text-muted)',
    textTransform: 'uppercase' as const,
    letterSpacing: 'var(--ls-label)',
    fontWeight: 'var(--fw-label)',
  },
}

export default function ExtractionProgress({ onComplete }: ExtractionProgressProps): React.JSX.Element {
  const [status, setStatus] = useState<OnboardStatus>({
    phase: 'discovering',
    progress_pct: 0,
    atoms_found: 0,
    collections_formed: 0,
  })
  const completeFired = useRef(false)

  const fetchStatus = useCallback(async () => {
    try {
      const res = await fetch('http://127.0.0.1:8420/api/onboard/status')
      if (!res.ok) return
      const data: OnboardStatus = await res.json()
      setStatus(data)

      if (data.phase === 'complete' && !completeFired.current) {
        completeFired.current = true
        // Short delay so the user sees 100% before advancing
        setTimeout(onComplete, 800)
      }
    } catch {
      // Engine unreachable, keep polling
    }
  }, [onComplete])

  useEffect(() => {
    fetchStatus()
    const id = setInterval(fetchStatus, POLL_INTERVAL_MS)
    return () => clearInterval(id)
  }, [fetchStatus])

  const phaseDisplay: Record<string, string> = {
    idle: 'Waiting',
    discovering: 'Discovering sources',
    extracting: 'Extracting content',
    processing: 'Building profile',
    complete: 'Complete',
  }

  return (
    <div style={styles.wrapper}>
      <h2 style={styles.heading}>Analyzing Your Content</h2>

      <span style={styles.phaseLabel}>
        {phaseDisplay[status.phase] ?? status.phase}
      </span>

      <div style={styles.barOuter}>
        <div style={styles.barInner(status.progress_pct)} />
      </div>

      <div style={styles.stats}>
        <div style={styles.stat}>
          <span style={styles.statValue}>{status.atoms_found}</span>
          <span style={styles.statLabel}>Atoms Found</span>
        </div>
        <div style={styles.stat}>
          <span style={styles.statValue}>{status.collections_formed}</span>
          <span style={styles.statLabel}>Collections</span>
        </div>
      </div>
    </div>
  )
}
