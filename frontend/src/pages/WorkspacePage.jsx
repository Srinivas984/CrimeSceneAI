import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Button } from '../components/common/Button'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Panel } from '../components/common/Panel'
import { StatusBadge } from '../components/common/StatusBadge'
import { downloadCaseReport, getCase, getCases } from '../services/api/cases'
import { IntelligencePanel } from '../features/intelligence/IntelligencePanel'
import { InvestigatorPanel } from '../features/investigator/InvestigatorPanel'
import { ReconstructionIntelligencePanel } from '../features/reconstruction/ReconstructionIntelligencePanel'
import { WorkspaceEmptyState, WorkspaceErrorState, WorkspaceSectionHeader } from '../features/workspace/WorkspacePrimitives'

const PointCloudViewer = lazy(() => import('../features/workspace/PointCloudViewer').then((module) => ({ default: module.PointCloudViewer })))

const statusTone = {
  COMPLETED: 'success',
  COMPLETED_WITH_WARNINGS: 'evidence',
  FAILED: 'evidence',
  PROCESSING: 'evidence',
  UPLOADED: 'system',
}

const formatDateTime = (value) => {
  if (!value) return '—'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return value

  return new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

const formatConfidence = (value) => `${(value * 100).toFixed(1)}%`

export function WorkspacePage() {
  const { caseId: routeCaseId } = useParams()
  const navigate = useNavigate()
  const [cases, setCases] = useState([])
  const [selectedCaseId, setSelectedCaseId] = useState(null)
  const [selectedCaseDetails, setSelectedCaseDetails] = useState(null)
  const [casesLoading, setCasesLoading] = useState(true)
  const [detailLoading, setDetailLoading] = useState(false)
  const [casesError, setCasesError] = useState(null)
  const [detailError, setDetailError] = useState(null)
  const [reportLoading, setReportLoading] = useState(false)
  const [reportError, setReportError] = useState(null)
  const [activeTab, setActiveTab] = useState('workspace')

  const selectedCaseSummary = useMemo(() => cases.find((caseItem) => caseItem.id === selectedCaseId) ?? null, [cases, selectedCaseId])

  useEffect(() => {
    let ignore = false

    const loadCases = async () => {
      setCasesLoading(true)
      setCasesError(null)

      try {
        const response = await getCases()

        if (ignore) return

        setCases(response)

        if (response.length > 0) {
          setSelectedCaseId((currentSelectedCaseId) => {
            if (routeCaseId && response.some((caseItem) => caseItem.id === routeCaseId)) return routeCaseId
            return currentSelectedCaseId ?? response[0].id
          })
        } else {
          setSelectedCaseId(null)
          setSelectedCaseDetails(null)
        }
      } catch (error) {
        if (ignore) return

        setCasesError(error.response?.data?.detail ?? 'The workspace cases could not be loaded from the backend.')
      } finally {
        if (!ignore) setCasesLoading(false)
      }
    }

    loadCases()

    return () => {
      ignore = true
    }
  }, [routeCaseId])

  useEffect(() => {
    if (!selectedCaseId) return undefined

    let ignore = false

    const loadCase = async () => {
      setDetailLoading(true)
      setDetailError(null)

      try {
        const response = await getCase(selectedCaseId)

        if (ignore) return

        setSelectedCaseDetails(response)
      } catch (error) {
        if (ignore) return

        setDetailError(error.response?.data?.detail ?? 'The selected case could not be loaded from the backend.')
        setSelectedCaseDetails(null)
      } finally {
        if (!ignore) setDetailLoading(false)
      }
    }

    loadCase()

    return () => {
      ignore = true
    }
  }, [selectedCaseId])

  const retryCases = () => {
    setCases([])
    setSelectedCaseId(null)
    setSelectedCaseDetails(null)
    setCasesLoading(true)

    getCases()
      .then((response) => {
        setCases(response)

        if (response.length > 0) {
          setSelectedCaseId(response[0].id)
        }
      })
      .catch((error) => {
        setCasesError(error.response?.data?.detail ?? 'The workspace cases could not be loaded from the backend.')
      })
      .finally(() => {
        setCasesLoading(false)
      })
  }

  const retryCaseDetails = () => {
    if (!selectedCaseId) return

    setDetailLoading(true)
    setDetailError(null)

    getCase(selectedCaseId)
      .then((response) => {
        setSelectedCaseDetails(response)
      })
      .catch((error) => {
        setDetailError(error.response?.data?.detail ?? 'The selected case could not be loaded from the backend.')
      })
      .finally(() => {
        setDetailLoading(false)
      })
  }

  const downloadReport = async () => {
    if (!selectedCaseId) return

    setReportLoading(true)
    setReportError(null)

    try {
      const response = await downloadCaseReport(selectedCaseId)
      const reportBlob = new Blob([response.data], { type: 'application/pdf' })
      const reportUrl = window.URL.createObjectURL(reportBlob)
      const anchor = document.createElement('a')

      anchor.href = reportUrl
      anchor.download = `case_${selectedCaseId}_report.pdf`
      document.body.appendChild(anchor)
      anchor.click()
      anchor.remove()
      window.URL.revokeObjectURL(reportUrl)
    } catch (error) {
      setReportError(error.response?.data?.detail ?? 'The PDF report could not be downloaded.')
    } finally {
      setReportLoading(false)
    }
  }

  return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10">
    <header className="flex flex-col justify-between gap-5 border-b border-line pb-7 md:flex-row md:items-end">
      <div>
        <p className="technical-label text-system">Workspace / live backend</p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">Case workspace</h1>
        <p className="mt-2 text-base text-muted">Browse live case records, images, detections, and reconstruction data from the backend.</p>
      </div>
      <div className="flex flex-col items-start gap-3 md:items-end">
        <div className="flex items-center gap-4">
          <span className="technical-label text-muted">{casesLoading ? 'Syncing cases' : `${cases.length} cases loaded`}</span>
          <StatusBadge tone={casesError ? 'evidence' : 'success'}>{casesError ? 'Backend error' : 'Live data'}</StatusBadge>
        </div>
        <Button variant="secondary" onClick={downloadReport} disabled={!selectedCaseId || casesLoading || detailLoading || reportLoading}>
          {reportLoading ? 'Preparing PDF...' : 'Download Report'}
        </Button>
        {reportError && <p className="max-w-sm text-right text-xs leading-5 text-evidence">{reportError}</p>}
      </div>
    </header>

    <div className="mt-6 flex flex-wrap gap-2 border-b border-line"><button type="button" onClick={() => setActiveTab('workspace')} className={`border-b px-4 py-3 text-sm font-medium ${activeTab === 'workspace' ? 'border-system text-ink' : 'border-transparent text-muted hover:text-ink'}`}>Workspace</button><button type="button" onClick={() => setActiveTab('intelligence')} className={`border-b px-4 py-3 text-sm font-medium ${activeTab === 'intelligence' ? 'border-system text-ink' : 'border-transparent text-muted hover:text-ink'}`}>Intelligence</button><button type="button" onClick={() => setActiveTab('investigator')} className={`border-b px-4 py-3 text-sm font-medium ${activeTab === 'investigator' ? 'border-system text-ink' : 'border-transparent text-muted hover:text-ink'}`}>AI Investigator</button><button type="button" onClick={() => setActiveTab('reconstruction')} className={`border-b px-4 py-3 text-sm font-medium ${activeTab === 'reconstruction' ? 'border-system text-ink' : 'border-transparent text-muted hover:text-ink'}`}>Reconstruction Intelligence</button></div>

    <section className="mt-7 grid gap-5 xl:grid-cols-[360px_minmax(0,1fr)]">
      <Panel className="overflow-hidden">
        <WorkspaceSectionHeader title="Cases" label={casesLoading ? 'Loading' : `${cases.length} records`} />

        {casesLoading ? <div className="p-5"><LoadingSpinner label="Loading cases" /></div> : casesError ? <div className="p-5"><WorkspaceErrorState message={casesError} onRetry={retryCases} /></div> : cases.length === 0 ? <div className="p-5"><WorkspaceEmptyState message="No cases are available yet." /></div> : <div className="max-h-[760px] overflow-y-auto">
          {cases.map((caseItem) => {
            const isSelected = caseItem.id === selectedCaseId

            return <button key={caseItem.id} type="button" onClick={() => { setSelectedCaseId(caseItem.id); navigate(`/workspace/${caseItem.id}`) }} className={`flex w-full flex-col gap-2 border-b border-line px-5 py-4 text-left transition-colors last:border-0 ${isSelected ? 'bg-[#20272d]' : 'hover:bg-[#20272d]'}`}>
              <div className="flex items-center justify-between gap-4">
                <span className="font-mono text-xs text-system">{caseItem.id}</span>
                <StatusBadge tone={statusTone[caseItem.status] ?? 'system'}>{caseItem.status}</StatusBadge>
              </div>
              <div>
                <p className="text-sm font-medium text-ink">{caseItem.title}</p>
                <p className="mt-1 text-xs text-muted">{caseItem.description || 'No description provided'}</p>
              </div>
              <div className="flex items-center justify-between gap-4 text-xs text-muted">
                <span>{formatDateTime(caseItem.created_at)}</span>
                <span>{caseItem.image_count} images</span>
              </div>
            </button>
          })}
        </div>}
      </Panel>

      <Panel className="p-5">
        {activeTab === 'workspace' ? <><WorkspaceSectionHeader title="Case details" label={selectedCaseSummary?.id ?? 'Select a case'} />

        {detailLoading ? <div className="py-8"><LoadingSpinner label="Loading case details" /></div> : detailError ? <div className="mt-5"><WorkspaceErrorState message={detailError} onRetry={retryCaseDetails} /></div> : selectedCaseDetails ? <div className="mt-5 space-y-5">
          <div className="grid gap-4 xl:grid-cols-4">
            <div>
              <p className="technical-label text-muted">Case ID</p>
              <p className="mt-2 break-all font-mono text-sm text-system">{selectedCaseDetails.case.id}</p>
            </div>
            <div>
              <p className="technical-label text-muted">Case title</p>
              <p className="mt-2 text-sm font-medium text-ink">{selectedCaseDetails.case.title}</p>
            </div>
            <div>
              <p className="technical-label text-muted">Status</p>
              <div className="mt-2"><StatusBadge tone={statusTone[selectedCaseDetails.case.status] ?? 'system'}>{selectedCaseDetails.case.status}</StatusBadge></div>
            </div>
            <div>
              <p className="technical-label text-muted">Images</p>
              <p className="mt-2 font-mono text-sm text-ink">{selectedCaseDetails.case.image_count}</p>
            </div>
          </div>

          <div className="grid gap-5 xl:grid-cols-2">
            <Panel className="p-5">
              <WorkspaceSectionHeader title="Images" label={selectedCaseDetails.images.length} />
              {selectedCaseDetails.images.length === 0 ? <WorkspaceEmptyState message="No images have been uploaded for this case." /> : <div className="space-y-3 pt-4">
                {selectedCaseDetails.images.map((image) => <div key={image.id} className="flex items-center justify-between gap-4 border-b border-line pb-3 last:border-0 last:pb-0">
                  <div>
                    <p className="text-sm font-medium text-ink">{image.file_name}</p>
                    <p className="mt-1 text-xs text-muted">{image.file_type} · {image.file_size} bytes</p>
                  </div>
                  <span className="font-mono text-xs text-muted">{formatDateTime(image.uploaded_at)}</span>
                </div>)}
              </div>}
            </Panel>

            <Panel className="p-5">
              <WorkspaceSectionHeader title="Reconstruction" label={selectedCaseDetails.reconstruction ? selectedCaseDetails.reconstruction.status : 'Pending'} />
              {selectedCaseDetails.reconstruction ? <div className="space-y-4 pt-4 text-sm text-ink">
                <div className="flex items-center justify-between gap-4">
                  <span className="technical-label text-muted">Model path</span>
                  <span className="break-all font-mono text-xs text-system">{selectedCaseDetails.reconstruction.model_path ?? '—'}</span>
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="technical-label text-muted">Point cloud</span>
                  <span className="break-all font-mono text-xs text-muted">{selectedCaseDetails.reconstruction.point_cloud_path ?? '—'}</span>
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="technical-label text-muted">Mesh</span>
                  <span className="break-all font-mono text-xs text-muted">{selectedCaseDetails.reconstruction.mesh_path ?? '—'}</span>
                </div>
                {selectedCaseDetails.reconstruction.error && <p className="rounded-sm border border-evidence bg-[#271c1c] p-3 text-xs leading-6 text-evidence">{selectedCaseDetails.reconstruction.error}</p>}
              </div> : <WorkspaceEmptyState message="Reconstruction is not available for this case yet." />}
            </Panel>
          </div>

          <Panel className="p-5">
            <WorkspaceSectionHeader title="Dense point cloud" label={selectedCaseDetails.reconstruction?.point_cloud_path ? 'Live backend file' : 'Pending'} />
            <div className="mt-4">
              <Suspense fallback={<div className="py-8"><LoadingSpinner label="Loading point cloud viewer" /></div>}><PointCloudViewer pointCloudPath={selectedCaseDetails.reconstruction?.point_cloud_path} /></Suspense>
            </div>
          </Panel>

          <Panel className="p-5">
            <WorkspaceSectionHeader title="Detections" label={selectedCaseDetails.detections.length} />
            {selectedCaseDetails.detections.length === 0 ? <WorkspaceEmptyState message="No detections were stored for this case." /> : <div className="overflow-x-auto pt-4">
              <table className="min-w-[860px] w-full text-left text-sm">
                <thead className="border-b border-line text-muted">
                  <tr>
                    <th className="px-0 py-3 font-normal">Object</th>
                    <th className="px-0 py-3 font-normal">Confidence</th>
                    <th className="px-0 py-3 font-normal">Image</th>
                    <th className="px-0 py-3 font-normal">Processed image</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedCaseDetails.detections.map((detection) => <tr key={detection.id} className="border-b border-line last:border-0">
                    <td className="px-0 py-4 text-ink">{detection.object_name}</td>
                    <td className="px-0 py-4 font-mono text-xs text-system">{formatConfidence(detection.confidence)}</td>
                    <td className="px-0 py-4 font-mono text-xs text-muted">{detection.image_id}</td>
                    <td className="px-0 py-4 font-mono text-xs text-muted">{detection.processed_image ?? '—'}</td>
                  </tr>)}
                </tbody>
              </table>
            </div>}
          </Panel>
        </div> : <div className="mt-5 rounded-sm border border-line bg-panel p-5 text-sm text-muted">{selectedCaseSummary ? 'Loading case details from the backend.' : 'Select a case to load its live backend data.'}</div>}</> : activeTab === 'intelligence' ? <><WorkspaceSectionHeader title="Evidence intelligence" label={selectedCaseSummary?.id ?? 'Select a case'} />{detailLoading ? <div className="py-8"><LoadingSpinner label="Loading case details" /></div> : detailError ? <div className="mt-5"><WorkspaceErrorState message={detailError} onRetry={retryCaseDetails} /></div> : selectedCaseDetails ? <IntelligencePanel caseId={selectedCaseDetails.case.id} caseStatus={selectedCaseDetails.case.status} /> : <div className="mt-5 rounded-sm border border-line bg-panel p-5 text-sm text-muted">Select a case to load persisted evidence intelligence.</div>}</> : activeTab === 'investigator' ? <><WorkspaceSectionHeader title="AI Investigator" label={selectedCaseSummary?.id ?? 'Select a case'} />{detailLoading ? <div className="py-8"><LoadingSpinner label="Loading case details" /></div> : detailError ? <div className="mt-5"><WorkspaceErrorState message={detailError} onRetry={retryCaseDetails} /></div> : selectedCaseDetails ? <InvestigatorPanel caseId={selectedCaseDetails.case.id} caseStatus={selectedCaseDetails.case.status} /> : <div className="mt-5 rounded-sm border border-line bg-panel p-5 text-sm text-muted">Select a case to generate an evidence-grounded briefing.</div>}</> : <><WorkspaceSectionHeader title="Reconstruction Intelligence" label={selectedCaseSummary?.id ?? 'Select a case'} />{detailLoading ? <div className="py-8"><LoadingSpinner label="Loading case details" /></div> : detailError ? <div className="mt-5"><WorkspaceErrorState message={detailError} onRetry={retryCaseDetails} /></div> : selectedCaseDetails ? <ReconstructionIntelligencePanel caseId={selectedCaseDetails.case.id} caseStatus={selectedCaseDetails.case.status} /> : <div className="mt-5 rounded-sm border border-line bg-panel p-5 text-sm text-muted">Select a completed case to inspect existing reconstruction artifacts.</div>}</>}
      </Panel>
    </section>
  </div>
}
