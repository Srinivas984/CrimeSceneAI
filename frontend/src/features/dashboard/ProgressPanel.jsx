import { Panel } from '../../components/common/Panel'
import { ProgressBar } from '../../components/common/ProgressBar'

export function ProgressRow({ id, progress, remaining, status }) {
  return <div className="border-b border-line py-5 last:border-0"><div className="flex flex-wrap items-center justify-between gap-3"><span className="technical-label text-system">{id}</span><span className="technical-label text-muted">{remaining}</span></div><div className="mt-3 flex items-center gap-4"><ProgressBar value={progress} /><span className="w-9 font-mono text-xs text-ink">{progress}%</span></div><p className="mt-3 text-sm text-muted">{status}</p></div>
}

export function ProgressPanel({ items }) {
  return <Panel className="p-5"><div className="flex items-center justify-between border-b border-line pb-4"><h2 className="text-base font-semibold text-ink">Reconstruction progress</h2><span className="technical-label text-evidence">{items.length} active</span></div>{items.map((item) => <ProgressRow key={item.id} {...item} />)}</Panel>
}
