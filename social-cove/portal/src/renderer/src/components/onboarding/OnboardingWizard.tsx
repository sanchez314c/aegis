import { useState, useCallback } from 'react'
import SourceSelect from './SourceSelect'
import ExtractionProgress from './ExtractionProgress'

type Step = 'source' | 'progress' | 'preview'

interface OnboardingWizardProps {
  onFinish: () => void
}

const styles = {
  wrapper: {
    display: 'flex',
    flexDirection: 'column' as const,
    height: '100%',
    background: 'var(--glass-bg)',
    borderRadius: 'var(--radius-lg)',
    border: '1px solid var(--glass-border)',
    overflow: 'hidden',
  },
  stepBar: {
    display: 'flex',
    gap: 'var(--space-md)',
    padding: 'var(--space-md) var(--space-lg)',
    borderBottom: '1px solid var(--border-subtle)',
    justifyContent: 'center' as const,
  },
  stepDot: (active: boolean, done: boolean) => ({
    display: 'flex',
    alignItems: 'center' as const,
    gap: 'var(--space-xs)',
    fontSize: 'var(--fs-xs)',
    fontWeight: 'var(--fw-label)',
    letterSpacing: 'var(--ls-label)',
    textTransform: 'uppercase' as const,
    color: active
      ? 'var(--accent-teal)'
      : done
        ? 'var(--text-primary)'
        : 'var(--text-muted)',
    opacity: active || done ? 1 : 0.5,
    transition: 'all var(--transition-base)',
  }),
  indicator: (active: boolean, done: boolean) => ({
    width: '8px',
    height: '8px',
    borderRadius: '50%',
    background: active
      ? 'var(--accent-teal)'
      : done
        ? 'var(--text-primary)'
        : 'var(--border-subtle)',
    transition: 'background var(--transition-base)',
  }),
  body: {
    flex: 1,
    overflow: 'auto',
    display: 'flex',
    flexDirection: 'column' as const,
    justifyContent: 'center' as const,
    padding: 'var(--space-lg)',
  },
  previewWrapper: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: 'var(--space-lg)',
    padding: 'var(--space-lg)',
    maxWidth: '520px',
    margin: '0 auto',
    textAlign: 'center' as const,
  },
  previewHeading: {
    fontSize: 'var(--fs-lg)',
    fontWeight: 'var(--fw-heading)',
    color: 'var(--text-primary)',
  },
  previewText: {
    fontSize: 'var(--fs-sm)',
    color: 'var(--text-muted)',
    lineHeight: 1.6,
  },
  finishButton: {
    padding: 'var(--space-sm) var(--space-xl)',
    background: 'var(--accent-teal)',
    border: 'none',
    borderRadius: 'var(--radius-sm)',
    color: 'var(--bg-base)',
    fontSize: 'var(--fs-sm)',
    fontWeight: 'var(--fw-heading)',
    cursor: 'pointer',
    transition: 'opacity var(--transition-fast)',
    alignSelf: 'center' as const,
    marginTop: 'var(--space-md)',
  },
}

const STEPS: { key: Step; label: string }[] = [
  { key: 'source', label: 'Source' },
  { key: 'progress', label: 'Extract' },
  { key: 'preview', label: 'Preview' },
]

export default function OnboardingWizard({ onFinish }: OnboardingWizardProps): React.JSX.Element {
  const [step, setStep] = useState<Step>('source')

  const startGitHub = useCallback(async (username: string, repos?: string[]) => {
    try {
      await fetch('http://127.0.0.1:8420/api/onboard/github', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, repos: repos ?? null }),
      })
      setStep('progress')
    } catch {
      // Engine offline -- stay on source step
    }
  }, [])

  const startSessions = useCallback(async (source: 'knowledge_db' | 'jsonl_dir') => {
    try {
      await fetch('http://127.0.0.1:8420/api/onboard/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source }),
      })
      setStep('progress')
    } catch {
      // Engine offline
    }
  }, [])

  const handleExtractionComplete = useCallback(() => {
    setStep('preview')
  }, [])

  const stepIndex = STEPS.findIndex((s) => s.key === step)

  return (
    <div style={styles.wrapper}>
      <div style={styles.stepBar}>
        {STEPS.map((s, i) => (
          <div key={s.key} style={styles.stepDot(i === stepIndex, i < stepIndex)}>
            <div style={styles.indicator(i === stepIndex, i < stepIndex)} />
            {s.label}
          </div>
        ))}
      </div>

      <div style={styles.body}>
        {step === 'source' && (
          <SourceSelect onGitHub={startGitHub} onSessions={startSessions} />
        )}

        {step === 'progress' && (
          <ExtractionProgress onComplete={handleExtractionComplete} />
        )}

        {step === 'preview' && (
          <div style={styles.previewWrapper}>
            <h2 style={styles.previewHeading}>Profile Seeded</h2>
            <p style={styles.previewText}>
              Your content profile has been initialized. The engine will now
              start forming collections and drafting posts based on your
              patterns and expertise.
            </p>
            <button
              style={styles.finishButton}
              onClick={onFinish}
              onMouseEnter={(e) => { e.currentTarget.style.opacity = '0.85' }}
              onMouseLeave={(e) => { e.currentTarget.style.opacity = '1' }}
            >
              Open Dashboard
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
