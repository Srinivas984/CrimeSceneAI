import { Panel } from '../../components/common/Panel'
import { ProcessingDashboard } from './ProcessingDashboard'

export function UploadResult({ result }) {
  const objectsDetected = result.detections.reduce((total, detection) => total + detection.objects.length, 0)
  const reconstructionAvailable = result.reconstruction?.status?.toUpperCase() === 'COMPLETED'

  return <><Panel className="p-5"><p className="technical-label text-[#66866f]">Upload complete</p><h2 className="mt-2 text-lg font-semibold text-ink">Evidence intake recorded</h2><div className="mt-5 grid gap-4 border-t border-line pt-5 sm:grid-cols-3"><div><p className="technical-label text-muted">Case ID</p><p className="mt-2 break-all font-mono text-xs text-system">{result.case_id}</p></div><div><p className="technical-label text-muted">Objects detected</p><p className="mt-2 font-mono text-lg text-ink">{objectsDetected}</p></div><div><p className="technical-label text-muted">Reconstruction</p><p className={`mt-2 text-sm font-medium ${reconstructionAvailable ? 'text-[#66866f]' : 'text-evidence'}`}>{reconstructionAvailable ? 'Available' : 'Waiting for reconstruction.'}</p></div></div></Panel>{result.job_id && <div className="mt-5"><ProcessingDashboard jobId={result.job_id} /></div>}</>
}
