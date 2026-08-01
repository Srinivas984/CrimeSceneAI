import { useCallback, useEffect, useState } from 'react'
import { Button } from '../../components/common/Button'
import { ErrorState } from '../../components/common/ErrorState'
import { LoadingSpinner } from '../../components/common/LoadingSpinner'
import { Panel } from '../../components/common/Panel'
import { investigateCase } from '../../services/api/investigator'

export function InvestigatorPanel({ caseId, caseStatus }) {
  const [report, setReport] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)

  const generate = useCallback(async () => {
    if (!caseId || caseStatus !== 'COMPLETED') return
    setLoading(true)
    setError(null)
    try {
      setReport(await investigateCase(caseId))
    } catch (requestError) {
      setError(requestError.response?.data?.detail ?? 'The grounded investigator briefing could not be generated.')
    } finally {
      setLoading(false)
    }
  }, [caseId, caseStatus])

  useEffect(() => {
    setReport(null)
    setError(null)
  }, [caseId])

  if (caseStatus !== 'COMPLETED') return <div className="p-5 text-sm text-muted">AI Investigator becomes available after reconstruction is completed.</div>
  if (loading) return <div className="p-5"><LoadingSpinner label="Generating grounded investigator briefing" /></div>
  if (error) return <div className="p-5"><ErrorState message={error} onRetry={generate} /></div>
  if (!report) return <EmptyInvestigator onGenerate={generate} />

  const copyReport = async () => {
    await navigator.clipboard?.writeText(JSON.stringify(report, null, 2))
    setCopied(true)
  }
  const exportReport = () => {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `case_${caseId}_investigator_briefing.json`
    link.click()
    URL.revokeObjectURL(url)
  }

  return <div className="space-y-5 p-5">
    <div className="flex flex-col justify-between gap-4 border-b border-line pb-5 lg:flex-row lg:items-center"><div><p className="technical-label text-evidence">AI-generated / evidence-grounded</p><p className="mt-2 text-sm text-muted">Generated from the persisted evidence graph only. This is not a legal conclusion or suspect identification.</p></div><div className="flex flex-wrap gap-2"><Button variant="secondary" onClick={generate}>Regenerate</Button><Button variant="secondary" onClick={copyReport}>{copied ? 'Copied' : 'Copy'}</Button><Button variant="secondary" onClick={exportReport}>Export JSON</Button></div></div>
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"><Metric label="Overall confidence" value={`${(report.confidence * 100).toFixed(1)}%`} /><Metric label="Provider" value={report.provider} /><Metric label="Evidence cited" value={report.supporting_evidence.evidence_ids.length} /><Metric label="Relationships cited" value={report.supporting_evidence.relationship_ids.length} /></div>
    <StatementPanel title="Scene summary" statements={[report.scene_summary]} />
    <div className="grid gap-5 xl:grid-cols-2"><StatementPanel title="Observations" statements={report.observations} /><StatementPanel title="Possible sequence" statements={report.possible_sequence} /><StatementPanel title="Alternative hypotheses" statements={report.alternative_sequence} /><StatementPanel title="Evidence gaps" statements={report.evidence_gaps} /></div>
    <StatementPanel title="Recommendations" statements={report.recommendations} />
    <Panel className="p-5"><h2 className="text-base font-semibold text-ink">Factual timeline used for grounding</h2><ol className="mt-4 space-y-4">{(report.timeline ?? []).map((item) => <li key={`${item.timestamp}-${item.type}`} className="border-l border-system pl-4"><p className="technical-label text-evidence">{new Date(item.timestamp).toLocaleString()}</p><h3 className="mt-1 text-sm font-medium text-ink">{item.event}</h3><p className="mt-1 text-xs text-muted">{item.detail}</p></li>)}</ol></Panel>
  </div>
}

function EmptyInvestigator({ onGenerate }) {
  return <div className="p-5"><Panel className="border-dashed p-6"><p className="technical-label text-evidence">AI Investigator</p><h3 className="mt-3 text-lg font-semibold text-ink">Generate a grounded evidence briefing</h3><p className="mt-2 max-w-2xl text-sm leading-6 text-muted">The briefing only uses stored evidence nodes, relationships, statistics, timeline records, and detection confidence. Every statement is cited.</p><Button className="mt-5" onClick={onGenerate}>Generate briefing</Button></Panel></div>
}

function Metric({ label, value }) {
  return <div className="border border-line bg-[#181d21] p-4"><p className="technical-label text-muted">{label}</p><p className="mt-3 break-all font-mono text-sm text-ink">{value}</p></div>
}

function StatementPanel({ title, statements = [] }) {
  return <Panel className="p-5"><h2 className="text-base font-semibold text-ink">{title}</h2>{statements.length ? <div className="mt-4 space-y-4">{statements.map((statement, index) => <article key={`${statement.text}-${index}`} className="border-b border-line pb-4 last:border-0 last:pb-0"><p className="text-sm leading-6 text-ink">{statement.text}</p><div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 technical-label text-muted"><span>Confidence {(statement.confidence * 100).toFixed(1)}%</span><span>Evidence {statement.evidence_ids.join(', ') || 'None'}</span>{statement.relationship_ids.length > 0 && <span>Relationships {statement.relationship_ids.join(', ')}</span>}</div></article>)}</div> : <p className="mt-4 text-sm text-muted">No grounded statements were generated for this section.</p>}</Panel>
}
