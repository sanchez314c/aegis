import { create } from 'zustand'
import { api } from '../lib/api-client'
import type { EngineStatus, CollectionResponse, DraftResponse, TreemapResponse, AtomResponse } from '../lib/api-client'

interface EngineState {
  connected: boolean
  status: EngineStatus | null
  collections: CollectionResponse[]
  drafts: DraftResponse[]
  treemap: TreemapResponse | null
  selectedCollectionId: string | null
  selectedAtoms: AtomResponse[]
  error: string | null

  fetchStatus: () => Promise<void>
  fetchCollections: () => Promise<void>
  fetchDrafts: () => Promise<void>
  fetchTreemap: () => Promise<void>
  fetchAll: () => Promise<void>
  selectCollection: (id: string | null) => void
  fetchCollectionAtoms: (id: string) => Promise<void>
  approveDraft: (id: string) => Promise<void>
  killDraft: (id: string) => Promise<void>
  injectDraft: (id: string, notes: string) => Promise<void>
}

export const useEngine = create<EngineState>((set, get) => ({
  connected: false,
  status: null,
  collections: [],
  drafts: [],
  treemap: null,
  selectedCollectionId: null,
  selectedAtoms: [],
  error: null,

  fetchStatus: async () => {
    try {
      const status = await api.status()
      set({ status, connected: true, error: null })
    } catch {
      set({ connected: false, error: 'Engine offline' })
    }
  },

  fetchCollections: async () => {
    try {
      const res = await api.collections()
      set({ collections: res.items })
    } catch { /* swallow if disconnected */ }
  },

  fetchDrafts: async () => {
    try {
      const res = await api.drafts()
      set({ drafts: res.items })
    } catch { /* swallow */ }
  },

  fetchTreemap: async () => {
    try {
      const treemap = await api.treemap()
      set({ treemap })
    } catch { /* swallow */ }
  },

  fetchAll: async () => {
    const s = get()
    await Promise.all([s.fetchStatus(), s.fetchCollections(), s.fetchDrafts(), s.fetchTreemap()])
  },

  selectCollection: (id) => {
    set({ selectedCollectionId: id, selectedAtoms: [] })
    if (id) get().fetchCollectionAtoms(id)
  },

  fetchCollectionAtoms: async (id) => {
    try {
      const atoms = await api.collectionAtoms(id)
      if (get().selectedCollectionId === id) {
        set({ selectedAtoms: atoms })
      }
    } catch { /* swallow */ }
  },

  approveDraft: async (id) => {
    await api.approveDraft(id)
    get().fetchDrafts()
  },

  killDraft: async (id) => {
    await api.killDraft(id)
    get().fetchDrafts()
  },

  injectDraft: async (id, notes) => {
    await api.injectDraft(id, notes)
    get().fetchDrafts()
  },
}))
