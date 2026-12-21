/**
 * Renderer entry. Mounts React into #app. Global + token styles imported here
 * so they load once for the whole app.
 */
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles/global.css'
import { App } from './App'

const container = document.getElementById('app')
if (!container) {
  throw new Error('Root #app element not found in index.html')
}

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
