import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Button } from '../components/common/Button'
import { ErrorState } from '../components/common/ErrorState'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Panel } from '../components/common/Panel'
import { StatusBadge } from '../components/common/StatusBadge'
import { EvidencePhotoCard } from '../features/storyboard/EvidencePhotoCard'
import { ProtectedSourceImage } from '../features/storyboard/ProtectedSourceImage'
import { buildEvidenceCards, describeRelationship, formatConfidence, registrationLabel } from '../features/storyboard/storyboardUtils'
import { InvestigatorPanel } from '../features/investigator/InvestigatorPanel'
import { getCase } from '../services/api/cases'
import { getEvidenceGraph } from '../services/api/intelligence'
import { ROUTES } from '../constants/routes'

const PointCloudViewer = lazy(() => import('../features/workspace/PointCloudViewer').then((module) => ({ default: module.PointCloudViewer })))

const STAGES = ['Scene', 'Detected Evidence', 'Evidence Details', '3D Registration', 'Evidence Relationships', 'AI Summary']

const statusTone = { COMPLETED: 'success', COMPLETED_WITH_WARNINGS: 'evidence', FAILED: 'evidence', PROCESSING: 'evidence' }

export function EvidenceStoryboardPage() {
  const { caseId } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const [stage, setStage] = useState(0)
  const [selectedNodeId, setSelectedNodeId] = useState(null)
  const [presentationMode, setPresentationMode] = useState(false)

  useEffect(() => {
    let ignore = false
    setLoading(true)
    setError(null)
    setData(null)

    Promise.all([getCase(caseId), getEvidenceGraph(caseId)])
      .then(([caseDetails, graph]) => {
        if (ignore) return
        setData({ caseDetails, graph })
      })
      .catch((requestError) => {
        if (!ignore) setError(requestError.response?.data?.detail ?? 'The evidence storyboard could not load this case.')
      })
      .finally(() => {
        if (!ignore) setLoading(false)
      })

    return () => { ignore = true }
  }, [caseId])

  const evidenceCards = useMemo(() => buildEvidenceCards(data?.caseDetails?.detections, data?.graph?.nodes, data?.caseDetails?.images), [data])
  const selectedCard = useMemo(() => evidenceCards.find((card) => card.node?.id === selectedNodeId) ?? evidenceCards[0] ?? null, [evidenceCards, selectedNodeId])
  const registeredCount = evidenceCards.filter((card) => card.node?.coordinate_source === 'reconstructed_3d').length
  const rootClassName = presentationMode ? 'fixed inset-0 z-50 overflow-y-auto bg-[#14181c]' : ''

  const viewIn3D = (node) => {
    setSelectedNodeId(node.id)
    setStage(3)
  }

  if (loading) return <div className="mx-auto max-w-[1760px] px-6 py-12 lg:px-10"><LoadingSpinner label="Preparing evidence storyboard" /></div>
  if (error) return <div className="mx-auto max-w-[1200px] px-6 py-12 lg:px-10"><ErrorState message={error} onRetry={() => window.location.reload()} /></div>
  if (!data?.caseDetails?.case) return <div className="mx-auto max-w-[1200px] px-6 py-12 text-sm text-muted">No case data is available for this storyboard.</div>

  const { case: caseRecord, images = [], reconstruction } = data.caseDetails

  return <div className={rootClassName}>
    <main className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10">
      <header className="flex flex-col gap-5 border-b border-line pb-7 xl:flex-row xl:items-end xl:justify-between">
        <div><p className="technical-label text-evidence">Case presentation / evidence-grounded</p><h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">Evidence Storyboard</h1><p className="mt-2 max-w-3xl text-base leading-7 text-muted">A presentation path from the original evidence photographs to persisted detections, registered scene coordinates, graph relationships, and grounded observations.</p></div>
        <div className="flex flex-wrap gap-2"><Button variant="secondary" onClick={() => navigate(ROUTES.workspace.replace(':caseId?', encodeURIComponent(caseId)))}>Back to Workspace</Button><Button variant="secondary" onClick={() => setPresentationMode((current) => !current)}>{presentationMode ? 'Exit Presentation Mode' : 'Presentation Mode'}</Button></div>
      </header>

      {data.caseDetails.case.description && <p className="mt-5 border border-line bg-[#181d21] p-4 text-sm leading-6 text-muted">{data.caseDetails.case.description}</p>}

      <nav aria-label="Storyboard stages" className="mt-6 grid gap-2 border-b border-line pb-5 sm:grid-cols-2 lg:grid-cols-6">{STAGES.map((label, index) => <button className={`border px-3 py-3 text-left transition-colors ${stage === index ? 'border-system bg-[#202b33] text-ink' : 'border-line bg-[#181d21] text-muted hover:border-system hover:text-ink'}`} key={label} onClick={() => setStage(index)} type="button"><span className="technical-label text-system">{String(index + 1).padStart(2, '0')}</span><span className="mt-1 block text-sm font-medium">{label}</span></button>)}</nav>

      <p className="mt-5 technical-label text-system">Step {stage + 1} of {STAGES.length} / {STAGES[stage]}</p>
      <div className="mt-4 flex flex-wrap items-center gap-4 border border-system bg-panel p-4"><Button onClick={()=>navigate(`/cases/${encodeURIComponent(caseId)}/scene`)}>Explore room in 3D</Button><p className="text-sm text-muted">Walk through the scene, inspect camera viewpoints, zoom and compare source photographs. Evidence registration describes an object's location support; it does not determine whether room geometry is available.</p></div>

      <section className="mt-4 min-h-[620px]">{stage === 0 && <SceneStage caseRecord={caseRecord} images={images} evidenceCards={evidenceCards} reconstruction={reconstruction} registeredCount={registeredCount} caseId={caseId} />}{stage === 1 && <DetectedEvidenceStage cards={evidenceCards} caseId={caseId} onViewIn3D={viewIn3D} />}{stage === 2 && <EvidenceDetailsStage card={selectedCard} caseId={caseId} onViewIn3D={viewIn3D} />}{stage === 3 && <RegistrationStage card={selectedCard} caseId={caseId} pointCloudPath={reconstruction?.point_cloud_path} />}{stage === 4 && <RelationshipsStage cards={evidenceCards} relationships={data.graph?.relationships ?? []} />}{stage === 5 && <AiSummaryStage caseId={caseId} caseStatus={caseRecord.status} />}</section>

      <footer className="mt-7 flex items-center justify-between border-t border-line pt-5"><Button variant="secondary" disabled={stage === 0} onClick={() => setStage((current) => Math.max(current - 1, 0))}>Previous</Button><span className="technical-label text-muted">{STAGES[stage]}</span><Button disabled={stage === STAGES.length - 1} onClick={() => setStage((current) => Math.min(current + 1, STAGES.length - 1))}>Next</Button></footer>
    </main>
  </div>
}

function SceneStage({ caseRecord, images, evidenceCards, reconstruction, registeredCount, caseId }) {
  return <div className="space-y-5"><Panel className="p-6"><div className="flex flex-col justify-between gap-5 lg:flex-row lg:items-start"><div><p className="technical-label text-system">Scene overview</p><h2 className="mt-3 text-2xl font-semibold text-ink">{caseRecord.title}</h2><p className="mt-2 break-all font-mono text-sm text-muted">{caseRecord.id}</p></div><StatusBadge tone={statusTone[reconstruction?.status ?? caseRecord.status] ?? 'system'}>{reconstruction?.status ?? caseRecord.status}</StatusBadge></div><div className="mt-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-4"><StoryMetric label="Source photographs" value={images.length} /><StoryMetric label="Detected evidence" value={evidenceCards.length} /><StoryMetric label="3D registered" value={`${registeredCount} / ${evidenceCards.length}`} /><StoryMetric label="Reconstruction" value={reconstruction?.point_cloud_path ? 'Dense PLY available' : 'No dense PLY'} /></div></Panel>
    <Panel className="p-5"><div className="flex items-baseline justify-between gap-5"><div><p className="technical-label text-system">Real source photographs</p><h2 className="mt-2 text-xl font-semibold text-ink">Evidence scene gallery</h2></div><span className="technical-label text-muted">Authenticated case assets</span></div>{images.length ? <div className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{images.slice(0, 6).map((image) => <SourcePhoto key={image.id} caseId={caseId} image={image} />)}</div> : <p className="mt-5 text-sm text-muted">No source photographs were stored for this case.</p>}</Panel></div>
}

function SourcePhoto({ caseId, image }) {
  return <figure className="overflow-hidden border border-line bg-[#101417]"><ProtectedSourceImage alt={`Source photograph ${image.file_name}`} caseId={caseId} className="block aspect-video w-full object-cover" imageId={image.id} /><figcaption className="border-t border-line bg-[#181d21] px-4 py-3"><p className="truncate text-sm font-medium text-ink" title={image.file_name}>{image.file_name}</p><p className="mt-1 font-mono text-xs text-muted">{image.file_type} · {image.file_size} bytes</p></figcaption></figure>
}

function DetectedEvidenceStage({ cards, caseId, onViewIn3D }) {
  return <Panel className="p-5"><p className="technical-label text-evidence">Real photo + detection</p><h2 className="mt-2 text-2xl font-semibold text-ink">Detected evidence in the source photographs</h2><p className="mt-2 max-w-3xl text-sm leading-6 text-muted">Each persisted bounding box uses [x1, y1, x2, y2] and is scaled against its original protected source photograph.</p>{cards.length ? <div className="mt-6 grid gap-5 xl:grid-cols-2">{cards.map((card) => <EvidencePhotoCard card={card} caseId={caseId} key={card.detection.id} onViewIn3D={onViewIn3D} />)}</div> : <EmptyStoryState message="No detections are available for this case." />}</Panel>
}

function EvidenceDetailsStage({ card, caseId, onViewIn3D }) {
  if (!card) return <Panel className="p-5"><EmptyStoryState message="No detection is available to present." /></Panel>
  return <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_360px]"><EvidencePhotoCard card={card} caseId={caseId} onViewIn3D={onViewIn3D} selected /><Panel className="p-6"><p className="technical-label text-system">Evidence flow</p><h2 className="mt-3 text-xl font-semibold text-ink">From photograph to graph</h2><ol className="mt-7 space-y-5">{[['Real photo', card.image?.file_name ?? 'Unavailable'], ['Detection', `${card.node?.evidence_class ?? card.detection.object_name} · ${formatConfidence(card.node?.confidence ?? card.detection.confidence)}`], ['3D registration', registrationLabel(card.node)], ['Evidence graph node', card.node?.id ?? 'No persisted graph node']].map(([label, detail], index) => <li className="relative border-l border-system pl-5" key={label}><span className="absolute -left-[9px] top-0 flex h-4 w-4 items-center justify-center border border-system bg-[#14181c] font-mono text-[9px] text-system">{index + 1}</span><p className="technical-label text-system">{label}</p><p className="mt-1 break-all text-sm leading-6 text-ink">{detail}</p></li>)}</ol></Panel></div>
}

function RegistrationStage({ card, caseId, pointCloudPath }) {
  if (!card) return <Panel className="p-5"><EmptyStoryState message="No evidence item is selected for 3D registration." /></Panel>
  const registered = card.node?.coordinate_source === 'reconstructed_3d'
  return <div className="space-y-5"><Panel className="p-6"><p className="technical-label text-system">Evidence → 3D</p><div className="mt-3 flex flex-col justify-between gap-4 lg:flex-row lg:items-end"><div><h2 className="text-2xl font-semibold text-ink">{card.node?.evidence_class ?? card.detection.object_name}</h2><p className="mt-2 text-sm leading-6 text-muted">{registered ? `3D Registered · ${formatConfidence(card.node.coordinate_confidence)} geometry support. The marker and camera focus use the persisted reconstructed coordinates.` : '3D position unavailable — image-plane fallback. No physical coordinate is claimed.'}</p></div><StatusBadge tone={registered ? 'success' : 'evidence'}>{registrationLabel(card.node)}</StatusBadge></div></Panel>{pointCloudPath ? <Panel className="p-5"><Suspense fallback={<LoadingSpinner label="Loading existing point-cloud viewer" />}><PointCloudViewer caseId={caseId} focusEvidenceId={card.node?.id} pointCloudPath={pointCloudPath} /></Suspense></Panel> : <Panel className="p-5"><EmptyStoryState message="No dense point cloud is available for this case yet." /></Panel>}</div>
}

function RelationshipsStage({ cards, relationships }) {
  const nodesById = new Map(cards.filter((card) => card.node).map((card) => [card.node.id, card.node]))
  return <Panel className="p-5"><p className="technical-label text-system">Persisted evidence graph</p><h2 className="mt-2 text-2xl font-semibold text-ink">Evidence relationships</h2><p className="mt-2 max-w-3xl text-sm leading-6 text-muted">These are existing graph links. Same-image relationship distances describe image-plane bounding-box centers only and do not establish physical proximity.</p>{relationships.length ? <div className="mt-6 space-y-3">{relationships.map((relationship) => { const source = nodesById.get(relationship.source_node_id); const target = nodesById.get(relationship.target_node_id); return <article className="grid gap-3 border border-line bg-[#181d21] p-4 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] md:items-center" key={relationship.id}><div><p className="technical-label text-muted">Evidence A</p><p className="mt-1 text-sm font-medium text-ink">{source?.evidence_class ?? relationship.source_node_id}</p></div><div className="border border-system px-3 py-2 text-center"><p className="technical-label text-system">{relationship.relationship}</p>{relationship.distance != null && relationship.same_image && <p className="mt-1 font-mono text-[10px] text-muted">Image-plane: {Number(relationship.distance).toFixed(1)}</p>}</div><div><p className="technical-label text-muted">Evidence B</p><p className="mt-1 text-sm font-medium text-ink">{target?.evidence_class ?? relationship.target_node_id}</p></div><p className="md:col-span-3 text-xs leading-5 text-muted">{describeRelationship(relationship)}</p></article> })}</div> : <EmptyStoryState message="No persisted evidence relationships are available for this case." />}</Panel>
}

function AiSummaryStage({ caseId, caseStatus }) {
  return <Panel className="p-5"><p className="technical-label text-evidence">Grounded AI summary</p><h2 className="mt-2 text-2xl font-semibold text-ink">Investigation briefing</h2><p className="mt-2 max-w-3xl text-sm leading-6 text-muted">This reuses the existing deterministic evidence-grounded investigator output. It cites persisted evidence and relationships and does not assert chronology, causality, identity, guilt, or legal conclusions.</p><div className="mt-5 border border-line"><InvestigatorPanel caseId={caseId} caseStatus={caseStatus} /></div></Panel>
}

function StoryMetric({ label, value }) { return <div className="border border-line bg-[#181d21] p-4"><p className="technical-label text-muted">{label}</p><p className="mt-3 break-all font-mono text-lg text-ink">{value}</p></div> }
function EmptyStoryState({ message }) { return <p className="mt-6 border border-dashed border-line bg-[#13181c] p-6 text-sm text-muted">{message}</p> }
