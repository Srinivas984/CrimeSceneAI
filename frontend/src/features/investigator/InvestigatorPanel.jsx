import { useCallback, useEffect, useState } from 'react'
import { Button } from '../../components/common/Button'
import { ErrorState } from '../../components/common/ErrorState'
import { LoadingSpinner } from '../../components/common/LoadingSpinner'
import { Panel } from '../../components/common/Panel'
import { generateEvidenceNarrative, getEvidenceNarrative, investigateCase } from '../../services/api/investigator'
import { isCompletedCase } from '../../constants/caseStatus'

export function InvestigatorPanel({ caseId, caseStatus }) {
  const [report, setReport] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)
  const [narrative, setNarrative] = useState({ status: 'NOT_GENERATED' })
  const [narrativeLoading, setNarrativeLoading] = useState(false)
  const [narrativeLanguage, setNarrativeLanguage] = useState('en')

  const requestNarrative = useCallback(async (regenerate = false) => {
    if (!caseId) return
    setNarrativeLoading(true)
    try {
      setNarrative(await generateEvidenceNarrative(caseId, { language: narrativeLanguage, regenerate }))
    } catch (requestError) {
      setNarrative({ status: 'ERROR', message: requestError.response?.data?.detail ?? 'Evidence Narrative could not be generated.' })
    } finally {
      setNarrativeLoading(false)
    }
  }, [caseId, narrativeLanguage])

  const generate = useCallback(async () => {
    if (!caseId || !isCompletedCase(caseStatus)) return
    setLoading(true)
    setError(null)
    try {
      setReport(await investigateCase(caseId))
      await requestNarrative(false)
    } catch (requestError) {
      setError(requestError.response?.data?.detail ?? 'The grounded investigator briefing could not be generated.')
    } finally {
      setLoading(false)
    }
  }, [caseId, caseStatus, requestNarrative])

  useEffect(() => {
    setReport(null)
    setError(null)
    setNarrative({ status: 'NOT_GENERATED' })
    setNarrativeLanguage('en')
  }, [caseId, caseStatus])

  useEffect(() => {
    if (!caseId || !isCompletedCase(caseStatus)) return undefined
    let active = true
    getEvidenceNarrative(caseId, narrativeLanguage)
      .then((result) => { if (active) setNarrative(result) })
      .catch(() => { if (active) setNarrative({ status: 'NOT_GENERATED' }) })
    return () => { active = false }
  }, [caseId, caseStatus, narrativeLanguage])

  if (!isCompletedCase(caseStatus)) return <div className="p-5 text-sm text-muted">AI Investigator becomes available after reconstruction is completed.</div>
  if (loading) return <div className="p-5"><LoadingSpinner label="Generating grounded investigator briefing" /></div>
  if (error) return <div className="p-5"><ErrorState message={error} onRetry={generate} retryLabel="Retry briefing" title="Evidence briefing unavailable" /></div>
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
    <div className="flex flex-col justify-between gap-4 border-b border-line pb-5 lg:flex-row lg:items-center"><div><p className="technical-label text-evidence">Rule-based (template-grounded)</p><p className="mt-2 text-sm text-muted">The briefing uses persisted evidence graph facts only. The separate Evidence Narrative is labelled with its own provider.</p></div><div className="flex flex-wrap gap-2"><Button variant="secondary" onClick={generate}>Regenerate briefing</Button><Button variant="secondary" onClick={copyReport}>{copied ? 'Copied' : 'Copy'}</Button><Button variant="secondary" onClick={exportReport}>Export JSON</Button></div></div>
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"><Metric label="Overall confidence" value={`${(report.confidence * 100).toFixed(1)}%`} /><Metric label="Provider" value={formatBriefingProvider(report.provider)} /><Metric label="Evidence cited" value={report.supporting_evidence.evidence_ids.length} /><Metric label="Relationships cited" value={report.supporting_evidence.relationship_ids.length} /></div>
    <EvidenceNarrative narrative={narrative} loading={narrativeLoading} language={narrativeLanguage} onLanguageChange={setNarrativeLanguage} onGenerate={requestNarrative} />
    <StatementPanel title="Scene summary" statements={[report.scene_summary]} />
    <div className="grid gap-5 xl:grid-cols-2"><ObservationsPanel injuryFindings={report.injury_findings ?? []} statements={report.observations} /><StatementPanel title="Possible sequence" statements={report.possible_sequence} /><StatementPanel title="Alternative hypotheses" statements={report.alternative_sequence} /><StatementPanel title="Evidence gaps" statements={report.evidence_gaps} /></div>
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

function formatBriefingProvider(provider) {
  return provider === 'deterministic-grounded' ? 'Rule-based (template-grounded)' : provider
}

function EvidenceNarrative({ narrative, loading, language, onLanguageChange, onGenerate }) {
  const languages = narrative.supported_languages ?? [
    { code: 'en', name: 'English', display_name: 'English' },
    { code: 'hi', name: 'Hindi', display_name: 'हिन्दी (Hindi)' },
    { code: 'kn', name: 'Kannada', display_name: 'ಕನ್ನಡ (Kannada)' },
  ]
  const selectedLanguage = languages.find((item) => item.code === language) ?? languages[0]
  const actionLabel = narrative.status === 'NOT_GENERATED' || narrative.status === 'ERROR' ? 'Generate Summary' : 'Regenerate'
  return <Panel className="border-system p-5"><div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start"><div><p className="technical-label text-system">Evidence Narrative</p><h2 className="mt-2 text-lg font-semibold text-ink">Structured evidence synthesis</h2></div><Button variant="secondary" onClick={() => onGenerate(actionLabel === 'Regenerate')} disabled={loading}>{loading ? 'Generating...' : actionLabel}</Button></div><div className="mt-5 max-w-xs"><label className="technical-label text-muted" htmlFor="narrative-language">Summary Language</label><select id="narrative-language" className="mt-2 w-full border border-line bg-[#181d21] px-3 py-2 text-sm text-ink" value={language} onChange={(event) => onLanguageChange(event.target.value)} disabled={loading}>{languages.map((item) => <option key={item.code} value={item.code}>{item.display_name}</option>)}</select><p className="mt-2 text-xs text-muted">Language: {selectedLanguage?.name}</p></div>{loading ? <div className="mt-5"><LoadingSpinner label="Generating structured evidence narrative" /></div> : narrative.status === 'COMPLETED' ? <><p className="mt-5 text-sm leading-7 text-ink">{narrative.narrative}</p><NarrativeReferences citationMap={narrative.citation_map} /><p className="mt-4 technical-label text-muted">Provider: {narrative.provider}{narrative.model ? ` / ${narrative.model}` : ''}</p></> : narrative.status === 'BLOCKED' ? <div className="mt-5 border border-evidence bg-[#271c1c] p-4"><p className="text-sm font-medium text-evidence">Narrative generation was blocked by safety validation.</p><p className="mt-2 text-xs leading-5 text-muted">No generated narrative was stored or displayed. Review the protected server logs for the rejected provider output.</p></div> : narrative.status === 'ERROR' ? <div className="mt-5 border border-evidence bg-[#271c1c] p-4 text-sm text-evidence">Evidence Narrative unavailable: {narrative.message}</div> : <p className="mt-5 text-sm text-muted">No evidence narrative has been generated for this language yet.</p>}</Panel>
}

function NarrativeReferences({ citationMap = {} }) {
  const references = Object.entries(citationMap)
  if (!references.length) return null
  return <details className="mt-4 border-t border-line pt-3 text-xs text-muted"><summary className="cursor-pointer technical-label text-system">Traceability references</summary><ul className="mt-3 space-y-2">{references.map(([reference, item]) => <li key={reference}><span className="font-mono text-ink">{reference}</span> — {item.display_label}<span className="ml-2 font-mono text-muted" title={item.id}>{String(item.id).slice(0, 8)}…</span></li>)}</ul></details>
}

function ObservationsPanel({ injuryFindings, statements }) {
  return <Panel className="p-5"><h2 className="text-base font-semibold text-ink">Observations</h2>{statements.length ? <div className="mt-4 space-y-4">{statements.map((statement, index) => <Statement key={`${statement.text}-${index}`} statement={statement} />)}</div> : <p className="mt-4 text-sm text-muted">No grounded statements were generated for this section.</p>}<InjuryWeaponFindings findings={injuryFindings} /></Panel>
}

function InjuryWeaponFindings({ findings }) {
  return <section className="mt-5 border-t border-line pt-5"><p className="technical-label text-evidence">Injury &amp; Weapon-Class Findings</p>{findings.length ? <div className="mt-4 space-y-4">{findings.map((finding) => <article className="border-b border-line pb-4 last:border-0 last:pb-0" key={finding.id}><p className="text-sm font-medium text-ink">{finding.injury_type}{finding.weapon_class_hint ? ` — ${finding.weapon_class_hint}` : ''}</p><p className="mt-2 text-xs leading-5 text-muted">{finding.description}</p><div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 technical-label text-muted"><span>Confidence {(finding.confidence * 100).toFixed(1)}%</span><span>Evidence {finding.evidence_ids?.join(', ') || 'No confirmed graph node'}</span><span>Detection {finding.detection_id}</span>{finding.relationship_ids?.length > 0 && <span>Relationships {finding.relationship_ids.join(', ')}</span>}</div><p className="mt-3 border-l border-evidence pl-3 text-xs leading-5 text-muted">{finding.disclaimer}</p></article>)}</div> : <p className="mt-3 text-sm text-muted">No injury analysis has been run for this case.</p>}</section>
}

function StatementPanel({ title, statements = [] }) {
  return <Panel className="p-5"><h2 className="text-base font-semibold text-ink">{title}</h2>{statements.length ? <div className="mt-4 space-y-4">{statements.map((statement, index) => <Statement key={`${statement.text}-${index}`} statement={statement} />)}</div> : <p className="mt-4 text-sm text-muted">No grounded statements were generated for this section.</p>}</Panel>
}

function Statement({ statement }) {
  return <article className="border-b border-line pb-4 last:border-0 last:pb-0"><p className="text-sm leading-6 text-ink">{statement.text}</p><div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 technical-label text-muted"><span>Confidence {(statement.confidence * 100).toFixed(1)}%</span><span>Evidence {statement.evidence_ids.join(', ') || 'None'}</span>{statement.relationship_ids.length > 0 && <span>Relationships {statement.relationship_ids.join(', ')}</span>}</div></article>
}
