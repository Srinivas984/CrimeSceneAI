import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react'
import { Button } from '../../components/common/Button'
import { ErrorState } from '../../components/common/ErrorState'
import { LoadingSpinner } from '../../components/common/LoadingSpinner'
import { Panel } from '../../components/common/Panel'
import { ProtectedSourceImage } from '../storyboard/ProtectedSourceImage'
import { getReconstructionIntelligence } from '../../services/api/reconstructionIntelligence'
import { isCompletedCase } from '../../constants/caseStatus'
import { getScene } from '../../services/api/scene'
import { Link } from 'react-router-dom'

const viewLabels = { images: 'Images', cameras: 'Camera positions', sparse: 'Sparse', dense: 'Dense', final: 'Final' }
const PointCloudViewer = lazy(() => import('../workspace/PointCloudViewer').then((module) => ({ default: module.PointCloudViewer })))
const SparseCloudViewer = lazy(() => import('./SparseCloudViewer').then((module) => ({ default: module.SparseCloudViewer })))

export function ReconstructionIntelligencePanel({ caseDetails, caseId, caseStatus }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [selectedView, setSelectedView] = useState('final')
  const [expandedStage, setExpandedStage] = useState(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [animationIndex, setAnimationIndex] = useState(0)
  const [availableViews, setAvailableViews] = useState([])
  useEffect(() => {
    const controller = new AbortController()
    setAvailableViews([])
    if (caseId && isCompletedCase(caseStatus)) {
      getScene(caseId, controller.signal).then(scene => {
        if (!controller.signal.aborted) setAvailableViews(scene.available_views ?? [])
      }).catch(() => {})
    }
    return () => controller.abort()
  }, [caseId, caseStatus])

  const load = useCallback(async () => {
    if (!caseId || !isCompletedCase(caseStatus)) return
    setData(null)
    setError(null)
    try {
      setData(await getReconstructionIntelligence(caseId))
    } catch (requestError) {
      setError(requestError.response?.data?.detail ?? 'Reconstruction intelligence could not be loaded.')
    }
  }, [caseId, caseStatus])

  useEffect(() => { load() }, [load])
  useEffect(() => {
    if (!isPlaying || !data) return undefined
    const interval = window.setInterval(() => setAnimationIndex((index) => {
      if (index >= data.pipeline.length - 1) {
        setIsPlaying(false)
        return index
      }
      return index + 1
    }), 850)
    return () => window.clearInterval(interval)
  }, [data, isPlaying])

  if (!isCompletedCase(caseStatus)) return <div className="p-5 text-sm text-muted">Reconstruction Intelligence becomes available after reconstruction is completed.</div>
  if (error) return <div className="p-5"><ErrorState message={error} onRetry={load} /></div>
  if (!data) return <div className="p-5"><LoadingSpinner label="Inspecting reconstruction artifacts" /></div>

  const exportSummary = () => {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `case_${caseId}_reconstruction_summary.json`
    link.click()
    URL.revokeObjectURL(url)
  }
  const replay = () => { setAnimationIndex(0); setIsPlaying(true) }
  const activeStage = data.pipeline[animationIndex]

  return <div className="space-y-5 p-5">
    {availableViews.map(view => <Panel key={view.path} className="p-5"><Link className="text-evidence underline" to={view.path}>{view.label}</Link><p className="mt-2 text-sm text-muted">{view.description}</p></Panel>)}
    <div className="flex flex-col justify-between gap-4 border-b border-line pb-5 lg:flex-row lg:items-center"><div><p className="technical-label text-system">Artifact-derived reconstruction intelligence</p><p className="mt-2 text-sm text-muted">Read-only inspection of existing COLMAP files. Stage timing is marked unavailable where the pipeline did not persist it.</p></div><Button variant="secondary" onClick={exportSummary}>Export summary JSON</Button></div>
    <StatisticsDashboard statistics={data.statistics} quality={data.quality_metrics} />
    <Panel className="p-5"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-center"><div><h2 className="text-base font-semibold text-ink">Pipeline animation</h2><p className="mt-1 text-sm text-muted">Replay the available reconstruction stages in artifact order.</p></div><Button variant="secondary" onClick={replay}>{isPlaying ? 'Playing' : 'Replay pipeline'}</Button></div><div className="mt-5 grid gap-2 md:grid-cols-3 xl:grid-cols-5">{data.pipeline.map((stage, index) => <button key={stage.id} type="button" onClick={() => { setAnimationIndex(index); setIsPlaying(false) }} className={`border p-3 text-left transition-colors ${index === animationIndex ? 'border-system bg-[#202b33]' : 'border-line bg-[#181d21] hover:border-system'}`}><p className="technical-label text-system">{String(index + 1).padStart(2, '0')}</p><p className="mt-2 text-sm font-medium text-ink">{stage.name}</p><p className="mt-2 text-xs text-muted">{index === animationIndex ? 'Active stage' : stage.status}</p></button>)}</div><p className="mt-4 text-sm text-ink">{activeStage.name}: <span className="text-muted">{activeStage.description}</span></p></Panel>
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_360px]"><Panel className="overflow-hidden"><div className="flex flex-wrap gap-2 border-b border-line p-4">{Object.entries(viewLabels).map(([view, label]) => <button key={view} type="button" onClick={() => setSelectedView(view)} disabled={!data.views[view].available} className={`border px-3 py-2 text-xs font-medium ${selectedView === view ? 'border-system bg-system text-ink' : 'border-line text-muted hover:border-system hover:text-ink'} disabled:cursor-not-allowed disabled:opacity-40`}>{label}</button>)}</div><StageViewer caseId={caseId} images={caseDetails?.images ?? []} view={selectedView} data={data} /></Panel><CameraSummary cameras={data.views.cameras.cameras} /></div>
    <Panel className="p-5"><h2 className="text-base font-semibold text-ink">Reconstruction pipeline</h2><div className="mt-4 divide-y divide-line">{data.pipeline.map((stage, index) => <PipelineStage key={stage.id} stage={stage} index={index} expanded={expandedStage === stage.id} onToggle={() => setExpandedStage(expandedStage === stage.id ? null : stage.id)} />)}</div></Panel>
  </div>
}

function StatisticsDashboard({ statistics, quality }) {
  const metrics = [['Images processed', statistics.images_processed], ['Registered images', statistics.registered_images], ['Feature count', statistics.feature_count], ['Match count', statistics.match_count], ['Sparse points', statistics.sparse_points], ['Dense points', statistics.dense_points], ['Execution time', statistics.execution_time_seconds == null ? 'Not recorded' : `${statistics.execution_time_seconds.toFixed(1)}s`], ['Registration rate', `${(quality.registration_rate * 100).toFixed(1)}%`]]
  return <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{metrics.map(([label, value]) => <div key={label} className="border border-line bg-[#181d21] p-4"><p className="technical-label text-muted">{label}</p><p className="mt-3 break-all font-mono text-lg text-ink">{typeof value === 'number' ? value.toLocaleString() : value}</p></div>)}</div>
}

function StageViewer({ caseId, images, view, data }) {
  const current = data.views[view]
  if (current.mode === 'point-cloud' && current.point_cloud_path) return <div className="space-y-5 p-5"><Suspense fallback={<div className="py-8"><LoadingSpinner label="Loading reconstruction point cloud" /></div>}><PointCloudViewer caseId={caseId} pointCloudPath={current.point_cloud_path} /></Suspense><SourcePhotoReference caseId={caseId} images={images} /></div>
  if (view === 'cameras') return <CameraPathPreview cameras={current.cameras} />
  if (view === 'sparse') return <div className="p-5"><p className="mb-4 text-sm text-muted">{current.notice}</p><Suspense fallback={<div className="py-8"><LoadingSpinner label="Loading sparse point cloud" /></div>}><SparseCloudViewer points={current.points} /></Suspense><div className="mt-4 grid gap-3 sm:grid-cols-2"><Metric label="Sparse points" value={current.point_count.toLocaleString()} /><Metric label="Bounding box" value={formatBounds(current.bounding_box)} /></div></div>
  if (view === 'images') return <SourcePhotoReference caseId={caseId} images={images} imageCount={current.image_count} />
  return <MetadataPreview title="Reconstruction view unavailable" detail="The selected artifact is not available for this completed case." metrics={[]} />
}

function SourcePhotoReference({ caseId, images, imageCount }) {
  if (!images.length) return <MetadataPreview title="Source image stage" detail="Image metadata exists, but no protected source photographs are available in the current case response." metrics={[["Images uploaded", imageCount ?? 0]]} />

  return <section className="border border-line bg-[#13181c] p-5">
    <div className="flex flex-col justify-between gap-3 border-b border-line pb-4 sm:flex-row sm:items-end"><div><p className="technical-label text-system">Photographic evidence reference</p><h2 className="mt-2 text-lg font-semibold text-ink">Actual captured room and evidence</h2><p className="mt-2 max-w-3xl text-sm leading-6 text-muted">These authenticated source photographs show the room and objects at their original visual detail. They are presented alongside the real point cloud and are not substituted for, or projected as, reconstructed 3D geometry.</p></div><span className="technical-label text-muted">{images.length} source photograph(s)</span></div>
    <div className="mt-5 grid gap-4 lg:grid-cols-2">
      {images.map((image, index) => <figure className="overflow-hidden border border-line bg-[#101417]" key={image.id}><ProtectedSourceImage alt={`Source photograph ${index + 1}: ${image.file_name}`} caseId={caseId} className="block aspect-[4/3] w-full bg-[#101417] object-contain" imageId={image.id} /><figcaption className="border-t border-line bg-[#181d21] px-4 py-3"><p className="technical-label text-system">Source photograph {String(index + 1).padStart(2, '0')}</p><p className="mt-1 truncate text-sm text-ink" title={image.file_name}>{image.file_name}</p></figcaption></figure>)}
    </div>
  </section>
}

function MetadataPreview({ title, detail, metrics }) {
  return <div className="flex min-h-[420px] items-center justify-center bg-[#13181c] p-8"><div className="max-w-xl border border-dashed border-line p-6"><p className="technical-label text-system">Artifact metadata preview</p><h2 className="mt-3 text-lg font-semibold text-ink">{title}</h2><p className="mt-3 text-sm leading-6 text-muted">{detail}</p><dl className="mt-5 grid gap-3 sm:grid-cols-2">{metrics.map(([label, value]) => <div key={label} className="border border-line bg-panel p-3"><dt className="technical-label text-muted">{label}</dt><dd className="mt-2 font-mono text-sm text-ink">{value}</dd></div>)}</dl></div></div>
}

function Metric({ label, value }) {
  return <div className="border border-line bg-panel p-3"><p className="technical-label text-muted">{label}</p><p className="mt-2 break-all font-mono text-xs text-ink">{value}</p></div>
}

function CameraSummary({ cameras }) {
  return <Panel className="p-5"><p className="technical-label text-system">Recovered camera path</p><h2 className="mt-2 text-base font-semibold text-ink">{cameras.length} registered camera(s)</h2><p className="mt-2 text-sm leading-6 text-muted">Frustums and capture order are rendered from sparse-model camera centers.</p><div className="mt-5 max-h-[460px] space-y-3 overflow-y-auto">{cameras.map((camera) => <div key={camera.id} className="border-b border-line pb-3 last:border-0"><p className="font-mono text-xs text-system">{String(camera.order).padStart(2, '0')} / {camera.name}</p><p className="mt-1 text-xs text-muted">[{camera.position.map((value) => value.toFixed(2)).join(', ')}]</p></div>)}</div></Panel>
}

function CameraPathPreview({ cameras }) {
  const points = useMemo(() => normalizeCameraPositions(cameras), [cameras])
  return <div className="min-h-[420px] bg-[#13181c] p-5"><div className="flex items-center justify-between"><div><p className="technical-label text-system">Camera frustums / capture order</p><p className="mt-1 text-sm text-muted">Metadata preview from recovered sparse-model camera centers.</p></div><span className="technical-label text-muted">{cameras.length} cameras</span></div><svg viewBox="0 0 820 390" className="mt-5 h-[350px] w-full border border-line" role="img" aria-label="Recovered camera positions and capture path"><defs><pattern id="camera-grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M 32 0 L 0 0 0 32" fill="none" stroke="#26323a" strokeWidth="1" /></pattern></defs><rect width="820" height="390" fill="url(#camera-grid)" />{points.length > 1 && <polyline points={points.map((point) => `${point.x},${point.y}`).join(' ')} fill="none" stroke="#6d99c2" strokeWidth="2" />}{points.map((point) => <g key={point.id}><path d={`M ${point.x} ${point.y - 13} L ${point.x - 10} ${point.y + 10} L ${point.x + 10} ${point.y + 10} Z`} fill="#35618c" stroke="#d8e6f0" /><text x={point.x} y={point.y + 28} textAnchor="middle" fill="#e5e7eb" fontSize="11">{point.order}</text></g>)}</svg></div>
}

function PipelineStage({ stage, index, expanded, onToggle }) {
  return <div><button type="button" onClick={onToggle} className="flex w-full items-center justify-between gap-4 py-4 text-left"><span className="flex items-center gap-4"><span className="font-mono text-xs text-system">{String(index + 1).padStart(2, '0')}</span><span className="text-sm font-medium text-ink">{stage.name}</span></span><span className={`technical-label ${stage.status === 'COMPLETED' ? 'text-[#66866f]' : 'text-evidence'}`}>{stage.status}</span></button>{expanded && <div className="grid gap-4 border-b border-line pb-4 pl-9 text-sm md:grid-cols-3"><div><p className="technical-label text-muted">Description</p><p className="mt-2 leading-6 text-ink">{stage.description}</p></div><div><p className="technical-label text-muted">Execution time</p><p className="mt-2 text-ink">{stage.execution_time}</p><p className="mt-3 technical-label text-muted">Output files</p><p className="mt-2 font-mono text-xs text-system">{stage.output_files.join(', ') || 'No separate artifact'}</p></div><div><p className="technical-label text-muted">Statistics</p>{Object.entries(stage.statistics).length ? <dl className="mt-2 space-y-2">{Object.entries(stage.statistics).map(([key, value]) => <div key={key} className="flex justify-between gap-4"><dt className="text-muted">{key.replaceAll('_', ' ')}</dt><dd className="font-mono text-xs text-ink">{value}</dd></div>)}</dl> : <p className="mt-2 text-muted">No stage-specific metric recorded.</p>}</div></div>}</div>
}

function normalizeCameraPositions(cameras) {
  if (!cameras.length) return []
  const xValues = cameras.map((camera) => camera.position[0])
  const yValues = cameras.map((camera) => camera.position[1])
  const xMin = Math.min(...xValues); const xRange = Math.max(Math.max(...xValues) - xMin, 1)
  const yMin = Math.min(...yValues); const yRange = Math.max(Math.max(...yValues) - yMin, 1)
  return cameras.map((camera) => ({ ...camera, x: 70 + ((camera.position[0] - xMin) / xRange) * 680, y: 70 + ((camera.position[1] - yMin) / yRange) * 240 }))
}

function formatBounds(bounds) {
  if (!bounds) return 'Unavailable'
  return `${bounds.min.map((value) => value.toFixed(1)).join(', ')} → ${bounds.max.map((value) => value.toFixed(1)).join(', ')}`
}
