/// <reference types="vite/client" />

interface CoveBridge {
  invoke: (channel: string, ...args: unknown[]) => Promise<unknown>
  platform: NodeJS.Platform
}

declare global {
  interface Window {
    cove: CoveBridge
  }
}

export {}
