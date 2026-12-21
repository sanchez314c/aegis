import { useEffect, useState } from 'react'
import { Layout } from './components/shell/Layout'
import OnboardingWizard from './components/onboarding/OnboardingWizard'
import { useEngine } from './stores/engine'

import './styles/global.css'
import './styles/tokens.css'

export function App(): React.JSX.Element {
  const { status, fetchStatus } = useEngine()
  const [onboarded, setOnboarded] = useState<boolean | null>(null)

  useEffect(() => {
    fetchStatus().then(() => {
      const s = useEngine.getState().status
      setOnboarded(s ? s.atoms_count > 0 : null)
    })
  }, [fetchStatus])

  if (onboarded === null) {
    return (
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        height: '100%',
        color: 'var(--text-muted)',
        fontSize: '14px',
      }}>
        Connecting to engine...
      </div>
    )
  }

  if (!onboarded) {
    return <OnboardingWizard onFinish={() => setOnboarded(true)} />
  }

  return <Layout />
}
