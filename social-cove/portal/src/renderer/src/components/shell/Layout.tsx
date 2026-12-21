import { useEffect, useMemo } from 'react'
import { TitleBar } from './TitleBar'
import { StatusBar } from './StatusBar'
import { AboutModal } from './AboutModal'
import Treemap from '../treemap/Treemap'
import CollectionList from '../collections/CollectionList'
import CollectionDetail from '../collections/CollectionDetail'
import DraftReview from '../drafts/DraftReview'
import BuilderProfile from '../profile/BuilderProfile'
import { useUI } from '../../stores/ui'
import { useEngine } from '../../stores/engine'

const POLL_MS = 30_000

const styles = {
  container: {
    display: 'flex',
    flexDirection: 'column' as const,
    height: '100%',
    background: 'var(--gradient-bg)',
    borderRadius: 'var(--radius-xl)',
    overflow: 'hidden',
    border: '1px solid var(--glass-border)',
  },
  content: (draftOpen: boolean) => ({
    display: 'grid',
    gridTemplateColumns: '1.5fr 2fr 2.5fr',
    gridTemplateRows: draftOpen ? '1fr auto' : '1fr',
    flex: 1,
    overflow: 'hidden',
    minHeight: 0,
  }),
  exploreContent: {
    flex: 1,
    overflow: 'auto',
    minHeight: 0,
  },
  leftPanel: {
    minWidth: '300px',
    borderRight: '1px solid var(--border-subtle)',
    display: 'flex',
    flexDirection: 'column' as const,
    overflow: 'hidden',
  },
  rightPanel: {
    display: 'flex',
    flexDirection: 'column' as const,
    overflow: 'hidden',
  },
  bottomPanel: {
    gridColumn: '1 / -1',
    borderTop: '1px solid var(--border-subtle)',
    maxHeight: '35vh',
    overflow: 'hidden',
    display: 'flex',
    flexDirection: 'column' as const,
  },
  panelHeader: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 'var(--space-sm) var(--space-md)',
    borderBottom: '1px solid var(--border-subtle)',
    flexShrink: 0,
  },
  panelLabel: {
    fontSize: 'var(--fs-xs)',
    fontWeight: 'var(--fw-label)',
    letterSpacing: 'var(--ls-label)',
    textTransform: 'uppercase' as const,
    color: 'var(--text-muted)',
  },
  panelBody: {
    flex: 1,
    overflow: 'auto',
    minHeight: 0,
  },
  toggleBtn: {
    padding: '2px 8px',
    fontSize: 'var(--fs-xs)',
    fontWeight: 'var(--fw-meta)',
    background: 'transparent',
    border: '1px solid var(--border-subtle)',
    borderRadius: 'var(--radius-sm)',
    color: 'var(--text-muted)',
    cursor: 'pointer',
    transition: 'all var(--transition-fast)',
  },
} as const

export function Layout(): React.JSX.Element {
  const { viewMode, draftPanelOpen, toggleDraftPanel } = useUI()
  const {
    collections,
    drafts,
    treemap,
    selectedCollectionId,
    selectedAtoms,
    selectCollection,
    fetchAll,
    approveDraft,
    killDraft,
    injectDraft,
  } = useEngine()

  useEffect(() => {
    fetchAll()
    const id = setInterval(fetchAll, POLL_MS)
    return () => clearInterval(id)
  }, [fetchAll])

  const selectedCollection = useMemo(() => {
    if (!selectedCollectionId) return null
    return collections.find((c) => c.id === selectedCollectionId) ?? null
  }, [selectedCollectionId, collections])

  const selectedDraft = useMemo(() => {
    if (!selectedCollectionId) return null
    return drafts.find((d) => d.collection_id === selectedCollectionId && d.status === 'draft') ?? null
  }, [selectedCollectionId, drafts])

  return (
    <div className="app-container" style={styles.container}>
      <TitleBar />

      {viewMode === 'explore' ? (
        <div style={styles.exploreContent}>
          <BuilderProfile />
        </div>
      ) : (
        <>
          <div style={styles.content(draftPanelOpen)}>
            {/* LEFT: Treemap */}
            <div style={styles.leftPanel}>
              <div style={styles.panelHeader}>
                <span style={styles.panelLabel}>Treemap</span>
              </div>
              <div style={styles.panelBody}>
                <Treemap
                  data={treemap}
                  selectedId={selectedCollectionId}
                  onSelect={selectCollection}
                />
              </div>
            </div>

            {/* CENTER: Collections */}
            <div style={{ ...styles.rightPanel, borderRight: '1px solid var(--border-subtle)' }}>
              <div style={styles.panelHeader}>
                <span style={styles.panelLabel}>Collections</span>
              </div>
              <div style={styles.panelBody}>
                <CollectionList
                  collections={collections}
                  selectedId={selectedCollectionId}
                  onSelect={selectCollection}
                />
              </div>
            </div>

            {/* RIGHT: Collection Detail */}
            <div style={styles.rightPanel}>
              <div style={styles.panelHeader}>
                <span style={styles.panelLabel}>
                  {selectedCollection ? selectedCollection.title || 'Detail' : 'Detail'}
                </span>
              </div>
              <div style={styles.panelBody}>
                <CollectionDetail
                  collection={selectedCollection}
                  atoms={selectedAtoms}
                />
              </div>
            </div>

            {/* BOTTOM: Draft Review (collapsible) */}
            {draftPanelOpen && (
              <div style={styles.bottomPanel}>
                <div style={styles.panelHeader}>
                  <span style={styles.panelLabel}>Draft Review</span>
                  <button
                    style={styles.toggleBtn}
                    onClick={toggleDraftPanel}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = 'var(--border-light)'
                      e.currentTarget.style.color = 'var(--text-primary)'
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = 'var(--border-subtle)'
                      e.currentTarget.style.color = 'var(--text-muted)'
                    }}
                  >
                    Collapse
                  </button>
                </div>
                <div style={styles.panelBody}>
                  <DraftReview
                    draft={selectedDraft}
                    onInject={(notes) => {
                      if (selectedDraft) injectDraft(selectedDraft.id, notes)
                    }}
                    onApprove={() => {
                      if (selectedDraft) approveDraft(selectedDraft.id)
                    }}
                    onKill={() => {
                      if (selectedDraft) killDraft(selectedDraft.id)
                    }}
                  />
                </div>
              </div>
            )}
          </div>

          {!draftPanelOpen && (
            <div style={{
              display: 'flex',
              justifyContent: 'center',
              padding: 'var(--space-xs)',
              borderTop: '1px solid var(--border-subtle)',
            }}>
              <button
                style={styles.toggleBtn}
                onClick={toggleDraftPanel}
                onMouseEnter={(e) => {
                  e.currentTarget.style.borderColor = 'var(--border-light)'
                  e.currentTarget.style.color = 'var(--text-primary)'
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.borderColor = 'var(--border-subtle)'
                  e.currentTarget.style.color = 'var(--text-muted)'
                }}
              >
                Show Drafts
              </button>
            </div>
          )}
        </>
      )}

      <StatusBar />
      <AboutModal />
    </div>
  )
}
