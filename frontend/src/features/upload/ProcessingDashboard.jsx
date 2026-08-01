import { useEffect, useState } from 'react'
import { Button } from '../../components/common/Button'
import { Panel } from '../../components/common/Panel'
import { getJob, cancelJob } from '../../services/api/jobs'

export function ProcessingDashboard({ jobId }) {
  const [job, setJob] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => {
    if (!jobId) return undefined
    let active = true
    const load = async () => { try { const next = await getJob(jobId); if (active) setJob(next) } catch (requestError) { if (active) setError(requestError.response?.data?.detail ?? 'Processing status is unavailable.') } }
    load(); const timer = window.setInterval(load, 2000)
    return () => { active = false; window.clearInterval(timer) }
  }, [jobId])
  if (error) return <Panel className="p-5 text-sm text-evidence">{error}</Panel>
  if (!job) return <Panel className="p-5 text-sm text-muted">Loading processing status…</Panel>
  const active = !['COMPLETED', 'FAILED', 'CANCELLED'].includes(job.status)
  return <Panel className="p-5"><div className="flex items-start justify-between gap-4"><div><p className="technical-label text-system">Processing dashboard</p><h2 className="mt-2 text-lg font-semibold text-ink">{job.current_stage ?? job.status}</h2><p className="mt-1 text-sm text-muted">Elapsed {job.elapsed_seconds == null ? 'not started' : `${Math.floor(job.elapsed_seconds)}s`} · Estimated remaining time unavailable.</p></div>{active && <Button variant="secondary" onClick={() => cancelJob(job.id).then(setJob)}>Cancel</Button>}</div><div className="mt-5 h-2 overflow-hidden bg-[#20272d]"><div className="h-full bg-system" style={{ width: `${job.progress}%` }} /></div><p className="mt-2 font-mono text-xs text-system">{job.progress}% · {job.status}</p><div className="mt-5 space-y-3">{job.stages.map((stage) => <div key={stage.name} className="flex items-center justify-between border-b border-line pb-3 text-sm"><span className="text-ink">{stage.name.replaceAll('_', ' ')}</span><span className="font-mono text-xs text-muted">{stage.status} · {stage.percentage}%</span></div>)}</div></Panel>
}
