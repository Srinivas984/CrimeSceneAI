import { Panel } from '../../components/common/Panel'

export function EvidenceClassList({ classes }) {
  return <Panel className="p-5"><div className="border-b border-line pb-4"><h2 className="text-base font-semibold text-ink">Evidence class registry</h2><p className="mt-2 text-sm text-muted">Configurable from the backend JSON registry.</p></div><ul className="mt-4 grid gap-3 sm:grid-cols-2">{classes.map((evidenceClass) => <li key={evidenceClass.id} className="border border-line bg-[#181d21] p-3"><p className="text-sm font-medium text-ink">{evidenceClass.name}</p><p className="mt-1 font-mono text-xs text-muted">{evidenceClass.aliases.length ? evidenceClass.aliases.join(' · ') : 'Fallback class'}</p></li>)}</ul></Panel>
}
