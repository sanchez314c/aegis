import { useEffect } from 'react'
import { useEngine } from '../../stores/engine'

const styles = {
  bar: {
    height: 'var(--statusbar-h)',
    background: 'var(--bg-sidebar)',
    borderTop: '1px solid var(--border-subtle)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: '0 var(--space-md)',
    fontSize: 'var(--fs-xs)',
    color: 'var(--text-muted)',
    flexShrink: 0,
    fontVariantNumeric: 'tabular-nums',
  },
  left: {
    display: 'flex',
    alignItems: 'center',
    gap: 'var(--space-sm)',
  },
  separator: {
    color: 'var(--text-dim)',
  },
  right: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
  },
  dot: (connected: boolean) => ({
    width: '7px',
    height: '7px',
    borderRadius: 'var(--radius-full)',
    background: connected ? 'var(--success)' : 'var(--error)',
    boxShadow: connected
      ? '0 0 6px rgba(16, 185, 129, 0.5)'
      : '0 0 6px rgba(239, 68, 68, 0.5)',
    transition: 'all var(--transition-normal)',
  }),
  label: {
    fontSize: 'var(--fs-xs)',
    color: 'var(--text-muted)',
  },
} as const

function formatLastProcessed(lastCycleAt: string | null): string {
  if (!lastCycleAt) return 'Never'
  const diff = Date.now() - new Date(lastCycleAt).getTime()
  const minutes = Math.floor(diff / 60000)
  if (minutes < 1) return 'Just now'
  if (minutes === 1) return '1m ago'
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours === 1) return '1h ago'
  return `${hours}h ago`
}

export function StatusBar(): React.JSX.Element {
  const { connected, status, fetchStatus } = useEngine()

  useEffect(() => {
    fetchStatus()
    const interval = setInterval(fetchStatus, 30000)
    return () => clearInterval(interval)
  }, [fetchStatus])

  return (
    <footer style={styles.bar}>
      <div style={styles.left}>
        {status ? (
          <>
            <span>Last processed: {formatLastProcessed(status.last_cycle_at)}</span>
            <span style={styles.separator}>|</span>
            <span>{status.atoms_count} atoms</span>
            <span style={styles.separator}>|</span>
            <span>{status.collections_count} collections</span>
            <span style={styles.separator}>|</span>
            <span>{status.drafts_count} drafts</span>
          </>
        ) : (
          <span>Waiting for engine connection...</span>
        )}
      </div>

      <div style={styles.right}>
        <div style={styles.dot(connected)} />
        <span style={styles.label}>
          {connected ? 'Engine connected' : 'Engine offline'}
        </span>
      </div>
    </footer>
  )
}
