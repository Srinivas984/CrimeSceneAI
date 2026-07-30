import { Panel } from '../../components/common/Panel'

export function StatCard({ detail, icon, label, value }) {
  return <Panel className="min-h-[156px] p-5">
    <div className="flex items-start justify-between"><p className="technical-label text-muted">{label}</p><span className="flex h-7 w-7 items-center justify-center border border-line font-mono text-sm text-system">{icon}</span></div>
    <p className="mt-5 text-4xl font-semibold tracking-tight text-ink">{value}</p>
    <p className="mt-2 text-sm text-muted">{detail}</p>
  </Panel>
}
