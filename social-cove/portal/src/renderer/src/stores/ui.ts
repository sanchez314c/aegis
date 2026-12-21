import { create } from 'zustand'

type ViewMode = 'daily' | 'explore'

interface UIState {
  viewMode: ViewMode
  draftPanelOpen: boolean
  aboutOpen: boolean
  setViewMode: (mode: ViewMode) => void
  toggleDraftPanel: () => void
  setAboutOpen: (open: boolean) => void
}

export const useUI = create<UIState>((set) => ({
  viewMode: 'daily',
  draftPanelOpen: true,
  aboutOpen: false,
  setViewMode: (mode) => set({ viewMode: mode }),
  toggleDraftPanel: () => set((s) => ({ draftPanelOpen: !s.draftPanelOpen })),
  setAboutOpen: (open) => set({ aboutOpen: open }),
}))
