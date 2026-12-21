import { useState } from 'react'

interface SourceSelectProps {
  onGitHub: (username: string, repos?: string[]) => void
  onSessions: (source: 'knowledge_db' | 'jsonl_dir') => void
}

const styles = {
  wrapper: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: 'var(--space-lg)',
    padding: 'var(--space-lg)',
    maxWidth: '640px',
    margin: '0 auto',
  },
  heading: {
    fontSize: 'var(--fs-lg)',
    fontWeight: 'var(--fw-heading)',
    color: 'var(--text-primary)',
    textAlign: 'center' as const,
    marginBottom: 'var(--space-xs)',
  },
  subtitle: {
    fontSize: 'var(--fs-sm)',
    color: 'var(--text-muted)',
    textAlign: 'center' as const,
    marginBottom: 'var(--space-md)',
  },
  cards: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: 'var(--space-md)',
  },
  card: (active: boolean) => ({
    display: 'flex',
    flexDirection: 'column' as const,
    gap: 'var(--space-sm)',
    padding: 'var(--space-lg)',
    background: active ? 'var(--glass-bg-active)' : 'var(--glass-bg)',
    border: `1px solid ${active ? 'var(--accent-teal)' : 'var(--glass-border)'}`,
    borderRadius: 'var(--radius-lg)',
    cursor: 'pointer',
    transition: 'all var(--transition-base)',
  }),
  cardTitle: {
    fontSize: 'var(--fs-md)',
    fontWeight: 'var(--fw-heading)',
    color: 'var(--text-primary)',
  },
  cardDesc: {
    fontSize: 'var(--fs-xs)',
    color: 'var(--text-muted)',
    lineHeight: 1.5,
  },
  inputGroup: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: 'var(--space-xs)',
    marginTop: 'var(--space-sm)',
  },
  label: {
    fontSize: 'var(--fs-xs)',
    fontWeight: 'var(--fw-label)',
    letterSpacing: 'var(--ls-label)',
    textTransform: 'uppercase' as const,
    color: 'var(--text-muted)',
  },
  input: {
    padding: 'var(--space-sm) var(--space-md)',
    background: 'var(--glass-bg)',
    border: '1px solid var(--border-subtle)',
    borderRadius: 'var(--radius-sm)',
    color: 'var(--text-primary)',
    fontSize: 'var(--fs-sm)',
    outline: 'none',
    transition: 'border-color var(--transition-fast)',
  },
  button: {
    padding: 'var(--space-sm) var(--space-lg)',
    background: 'var(--accent-teal)',
    border: 'none',
    borderRadius: 'var(--radius-sm)',
    color: 'var(--bg-base)',
    fontSize: 'var(--fs-sm)',
    fontWeight: 'var(--fw-heading)',
    cursor: 'pointer',
    transition: 'opacity var(--transition-fast)',
    alignSelf: 'flex-start' as const,
    marginTop: 'var(--space-sm)',
  },
  disabledButton: {
    opacity: 0.4,
    cursor: 'not-allowed',
  },
}

export default function SourceSelect({ onGitHub, onSessions }: SourceSelectProps): React.JSX.Element {
  const [selected, setSelected] = useState<'github' | 'sessions' | null>(null)
  const [username, setUsername] = useState('')
  const [repoInput, setRepoInput] = useState('')

  const handleGitHubStart = (): void => {
    if (!username.trim()) return
    const repos = repoInput.trim()
      ? repoInput.split(',').map((r) => r.trim()).filter(Boolean)
      : undefined
    onGitHub(username.trim(), repos)
  }

  return (
    <div style={styles.wrapper}>
      <h2 style={styles.heading}>Welcome to Social Cove</h2>
      <p style={styles.subtitle}>
        Choose a source to seed your content profile. This helps the engine learn your voice.
      </p>

      <div style={styles.cards}>
        {/* GitHub card */}
        <div
          style={styles.card(selected === 'github')}
          onClick={() => setSelected('github')}
          onMouseEnter={(e) => {
            if (selected !== 'github') {
              e.currentTarget.style.borderColor = 'var(--border-light)'
            }
          }}
          onMouseLeave={(e) => {
            if (selected !== 'github') {
              e.currentTarget.style.borderColor = 'var(--glass-border)'
            }
          }}
        >
          <span style={styles.cardTitle}>Import from GitHub</span>
          <span style={styles.cardDesc}>
            Pull commit messages, PR descriptions, READMEs, and issue comments from your public repos.
          </span>
        </div>

        {/* Sessions card */}
        <div
          style={styles.card(selected === 'sessions')}
          onClick={() => setSelected('sessions')}
          onMouseEnter={(e) => {
            if (selected !== 'sessions') {
              e.currentTarget.style.borderColor = 'var(--border-light)'
            }
          }}
          onMouseLeave={(e) => {
            if (selected !== 'sessions') {
              e.currentTarget.style.borderColor = 'var(--glass-border)'
            }
          }}
        >
          <span style={styles.cardTitle}>Import Sessions</span>
          <span style={styles.cardDesc}>
            Analyze your Claude Code session history to extract patterns, decisions, and insights.
          </span>
        </div>
      </div>

      {/* GitHub form */}
      {selected === 'github' && (
        <div style={styles.inputGroup}>
          <span style={styles.label}>GitHub Username</span>
          <input
            style={styles.input}
            type="text"
            placeholder="e.g. octocat"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--accent-teal)' }}
            onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border-subtle)' }}
          />
          <span style={styles.label}>Repos (optional, comma-separated)</span>
          <input
            style={styles.input}
            type="text"
            placeholder="e.g. project-a, project-b"
            value={repoInput}
            onChange={(e) => setRepoInput(e.target.value)}
            onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--accent-teal)' }}
            onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border-subtle)' }}
          />
          <button
            style={{
              ...styles.button,
              ...(username.trim() ? {} : styles.disabledButton),
            }}
            onClick={handleGitHubStart}
            disabled={!username.trim()}
          >
            Start Import
          </button>
        </div>
      )}

      {/* Sessions action */}
      {selected === 'sessions' && (
        <div style={styles.inputGroup}>
          <span style={styles.cardDesc}>
            This will scan your local Claude session history for content signals.
          </span>
          <button
            style={styles.button}
            onClick={() => onSessions('knowledge_db')}
          >
            Import from Knowledge DB
          </button>
        </div>
      )}
    </div>
  )
}
