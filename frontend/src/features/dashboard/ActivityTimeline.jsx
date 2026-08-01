import { Panel } from '../../components/common/Panel'

export function ActivityTimeline({ items }) {
  return <Panel className="p-5"><h2 className="border-b border-line pb-4 text-base font-semibold text-ink">Recent activity</h2><ol className="mt-5">{items.map((item, index) => <li key={item.id ?? `${item.time}-${item.event}-${index}`} className="relative border-l border-line pb-6 pl-5 last:pb-0"><span className={`absolute -left-[4px] top-1 h-2 w-2 border ${index === 0 ? 'border-evidence bg-evidence' : 'border-system bg-panel'}`} /><p className="technical-label text-evidence">{item.time}</p><h3 className="mt-2 text-sm font-medium text-ink">{item.event}</h3><p className="mt-1 text-sm leading-5 text-muted">{item.detail}</p></li>)}</ol></Panel>
}
