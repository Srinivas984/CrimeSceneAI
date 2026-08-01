import { Panel } from '../../components/common/Panel'

const indicatorClasses = { healthy: 'bg-[#66866f]', processing: 'bg-evidence' }

export function SystemStatusPanel({ services }) {
  return <Panel className="p-5"><div className="flex items-center justify-between border-b border-line pb-4"><h2 className="text-base font-semibold text-ink">System status</h2><span className="technical-label text-[#66866f]">{services.length} online</span></div><ul>{services.map((service) => <li className="flex items-center justify-between border-b border-line py-4 last:border-0" key={service.name}><div className="flex items-center gap-3"><span className={`h-2 w-2 rounded-full ${indicatorClasses[service.state]}`} /><span className="text-sm font-medium text-ink">{service.name}</span></div><span className="technical-label text-muted">{service.health}</span></li>)}</ul></Panel>
}
