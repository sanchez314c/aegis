import { useUI } from '../../stores/ui'

const styles = {
  bar: {
    height: 'var(--titlebar-h)',
    background: 'var(--bg-sidebar)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: '0 var(--space-md)',
    borderBottom: '1px solid var(--border-subtle)',
    WebkitAppRegion: 'drag' as const,
    userSelect: 'none' as const,
    flexShrink: 0,
  },
  left: {
    display: 'flex',
    alignItems: 'center',
    gap: 'var(--space-sm)',
  },
  title: {
    color: 'var(--accent-teal)',
    fontSize: 'var(--fs-md)',
    fontWeight: 'var(--fw-heading)',
    letterSpacing: '0.02em',
  },
  tagline: {
    color: 'var(--text-muted)',
    fontSize: 'var(--fs-xs)',
    marginLeft: 'var(--space-xs)',
  },
  right: {
    display: 'flex',
    alignItems: 'center',
    gap: 'var(--space-sm)',
    WebkitAppRegion: 'no-drag' as const,
  },
  modeToggle: {
    display: 'flex',
    background: 'var(--bg-tertiary)',
    borderRadius: 'var(--radius-button)',
    border: '1px solid var(--border-subtle)',
    overflow: 'hidden',
  },
  modeBtn: (active: boolean) => ({
    padding: '4px 12px',
    fontSize: 'var(--fs-xs)',
    fontWeight: 'var(--fw-meta)',
    letterSpacing: 'var(--ls-label)',
    textTransform: 'uppercase' as const,
    border: 'none',
    cursor: 'pointer',
    transition: 'all var(--transition-fast)',
    background: active ? 'var(--accent-teal-dim)' : 'transparent',
    color: active ? 'var(--accent-teal)' : 'var(--text-muted)',
  }),
  aboutBtn: {
    padding: '4px 10px',
    fontSize: 'var(--fs-xs)',
    fontWeight: 'var(--fw-meta)',
    background: 'transparent',
    border: '1px solid var(--border-subtle)',
    borderRadius: 'var(--radius-sm)',
    color: 'var(--text-muted)',
    cursor: 'pointer',
    transition: 'all var(--transition-fast)',
  },
  windowControls: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    marginLeft: 'var(--space-sm)',
  },
  windowBtn: (variant: 'default' | 'close') => ({
    width: '14px',
    height: '14px',
    borderRadius: 'var(--radius-full)',
    border: '1px solid var(--border-light)',
    background: variant === 'close' ? 'transparent' : 'transparent',
    cursor: 'pointer',
    transition: 'all var(--transition-fast)',
    padding: 0,
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  }),
} as const

export function TitleBar(): React.JSX.Element {
  const { viewMode, setViewMode, setAboutOpen } = useUI()

  return (
    <header style={styles.bar}>
      <div style={styles.left}>
        <span style={styles.title}>Social Cove</span>
        <span style={styles.tagline}>Your builder mirror</span>
      </div>

      <div style={styles.right}>
        <div style={styles.modeToggle}>
          <button
            style={styles.modeBtn(viewMode === 'daily')}
            onClick={() => setViewMode('daily')}
            onMouseEnter={(e) => {
              if (viewMode !== 'daily') e.currentTarget.style.color = 'var(--text-secondary)'
            }}
            onMouseLeave={(e) => {
              if (viewMode !== 'daily') e.currentTarget.style.color = 'var(--text-muted)'
            }}
          >
            Daily
          </button>
          <button
            style={styles.modeBtn(viewMode === 'explore')}
            onClick={() => setViewMode('explore')}
            onMouseEnter={(e) => {
              if (viewMode !== 'explore') e.currentTarget.style.color = 'var(--text-secondary)'
            }}
            onMouseLeave={(e) => {
              if (viewMode !== 'explore') e.currentTarget.style.color = 'var(--text-muted)'
            }}
          >
            Explore
          </button>
        </div>

        <button
          style={styles.aboutBtn}
          onClick={() => setAboutOpen(true)}
          onMouseEnter={(e) => {
            e.currentTarget.style.borderColor = 'var(--border-light)'
            e.currentTarget.style.color = 'var(--text-primary)'
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.borderColor = 'var(--border-subtle)'
            e.currentTarget.style.color = 'var(--text-muted)'
          }}
        >
          About
        </button>

        <div style={styles.windowControls}>
          <button
            style={styles.windowBtn('default')}
            onClick={() => window.cove.invoke('window:minimize')}
            aria-label="Minimize"
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'var(--warning)'
              e.currentTarget.style.borderColor = 'var(--warning)'
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent'
              e.currentTarget.style.borderColor = 'var(--border-light)'
            }}
          />
          <button
            style={styles.windowBtn('default')}
            onClick={() => window.cove.invoke('window:maximize')}
            aria-label="Maximize"
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'var(--success)'
              e.currentTarget.style.borderColor = 'var(--success)'
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent'
              e.currentTarget.style.borderColor = 'var(--border-light)'
            }}
          />
          <button
            style={styles.windowBtn('close')}
            onClick={() => window.cove.invoke('window:close')}
            aria-label="Close"
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'var(--error)'
              e.currentTarget.style.borderColor = 'var(--error)'
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent'
              e.currentTarget.style.borderColor = 'var(--border-light)'
            }}
          />
        </div>
      </div>
    </header>
  )
}
