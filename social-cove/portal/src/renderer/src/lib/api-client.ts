const BASE_URL = 'http://127.0.0.1:8420'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, init)
  if (!res.ok) throw new Error(`API ${res.status}: ${res.statusText}`)
  return res.json() as Promise<T>
}

export const api = {
  status: () => request<EngineStatus>('/api/status'),
  atoms: (params?: Record<string, string>) =>
    request<PaginatedResponse<AtomResponse>>(`/api/atoms?${new URLSearchParams(params ?? {})}`),
  atom: (id: string) => request<AtomResponse>(`/api/atoms/${id}`),
  collections: (params?: Record<string, string>) =>
    request<PaginatedResponse<CollectionResponse>>(`/api/collections?${new URLSearchParams(params ?? {})}`),
  collection: (id: string) => request<CollectionResponse>(`/api/collections/${id}`),
  collectionAtoms: async (id: string) => {
    const res = await request<PaginatedResponse<AtomResponse>>(`/api/collections/${id}/atoms?per_page=100`)
    return res.items
  },
  drafts: (params?: Record<string, string>) =>
    request<PaginatedResponse<DraftResponse>>(`/api/drafts?${new URLSearchParams(params ?? {})}`),
  draft: (id: string) => request<DraftResponse>(`/api/drafts/${id}`),
  injectDraft: (id: string, notes: string) =>
    request<DraftResponse>(`/api/drafts/${id}/inject`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ draft_id: id, notes }),
    }),
  approveDraft: (id: string) => request<DraftResponse>(`/api/drafts/${id}/approve`, { method: 'POST' }),
  killDraft: (id: string) => request<DraftResponse>(`/api/drafts/${id}/kill`, { method: 'POST' }),
  treemap: () => request<TreemapResponse>('/api/treemap'),
  triggerIngest: (sourceType: string, sourceId: string) =>
    request<void>('/api/ingest', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source_type: sourceType, source_id: sourceId }),
    }),

  // Voice calibration
  voicePairs: () => request<VoicePairsResponse>('/api/voice/pairs'),
  voiceCalibrate: (selections: CalibrationSelection[]) =>
    request<VoiceResponse>('/api/voice/calibrate', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ selections }),
    }),
  voiceCurrent: () => request<VoiceResponse>('/api/voice/current'),

  // Builder profile
  profileExpertise: () => request<ExpertiseArea[]>('/api/profile/expertise'),
  profileGrowth: () => request<GrowthTrend[]>('/api/profile/growth'),
  profileTimeline: () => request<TimelineEvent[]>('/api/profile/timeline'),
}

// Types matching the engine's API schemas
export interface TreemapChild { name: string; value: number; recency: number; collectionId: string }
export interface TreemapResponse { name: string; children: TreemapChild[] }
export interface EngineStatus { atoms_count: number; collections_count: number; drafts_count: number; last_cycle_at: string | null; uptime_seconds: number; engine_version: string }
export interface AtomResponse { id: string; content: string; atom_type: string; specificity: number; sensitivity: string; recurrence_count: number; created_at: string }
export interface CollectionResponse { id: string; title: string | null; arc_type: string; source_boundary: string; ripeness_score: number; atom_count: number; created_at: string }
export interface DraftResponse { id: string; collection_id: string; version: number; content: string; template_id: string | null; platform: string | null; status: string; created_at: string }
export interface PaginatedResponse<T> { items: T[]; total: number; page: number; per_page: number }

// Voice calibration types
export interface ABPair { pair_id: string; dimension: string; a_label: string; b_label: string; a_text: string; b_text: string }
export interface VoicePairsResponse { pairs: ABPair[] }
export interface CalibrationSelection { pair_id: string; choice: 'a' | 'b' }
export interface VoiceResponse { editorial: Record<string, unknown>; surface: Record<string, unknown> }

// Builder profile types
export interface WeekCount { week: string; count: number }
export interface ExpertiseArea { topic: string; atom_count: number; weeks: WeekCount[] }
export interface GrowthTrend { atom_type: string; monthly_counts: number[] }
export interface TimelineEvent { event_type: string; collection_id: string | null; timestamp: string; description: string }
