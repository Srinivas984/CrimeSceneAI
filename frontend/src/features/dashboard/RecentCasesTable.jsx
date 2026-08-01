import { Button } from '../../components/common/Button'
import { Panel } from '../../components/common/Panel'
import { CASE_STATUS } from '../../constants/status'
import { ROUTES } from '../../constants/routes'

const statusClasses = {
  [CASE_STATUS.processing]: 'border-evidence text-evidence',
  [CASE_STATUS.completed]: 'border-[#66866f] text-[#66866f]',
  [CASE_STATUS.pending]: 'border-system text-system',
  [CASE_STATUS.archived]: 'border-line text-muted',
  UPLOADED: 'border-system text-system',
  DETECTING: 'border-evidence text-evidence',
  RECONSTRUCTING: 'border-evidence text-evidence',
  RECONSTRUCTION_FAILED: 'border-evidence text-evidence',
  COMPLETED: 'border-[#66866f] text-[#66866f]',
}

export function RecentCasesTable({ cases }) {
  return <Panel className="overflow-hidden">
    <div className="flex items-center justify-between border-b border-line px-5 py-4"><h2 className="text-base font-semibold text-ink">Recent cases</h2><Button to={ROUTES.cases} variant="secondary" className="px-3 py-1.5 text-xs">View all</Button></div>
    <div className="overflow-x-auto"><table className="min-w-[760px] w-full text-left"><thead className="border-b border-line bg-[#181d21]"><tr>{['Case ID', 'Case name', 'Created', 'Status', 'Evidence', 'Actions'].map((label) => <th key={label} className="px-5 py-3 technical-label font-normal text-muted">{label}</th>)}</tr></thead><tbody>{cases.map((caseItem) => <tr key={caseItem.id} className="border-b border-line last:border-0 hover:bg-[#20272d]"><td className="px-5 py-4 font-mono text-xs text-system">{caseItem.id}</td><td className="px-5 py-4 text-sm font-medium text-ink">{caseItem.name}</td><td className="px-5 py-4 font-mono text-xs text-muted">{caseItem.created}</td><td className="px-5 py-4"><span className={`inline-flex border px-2 py-1 technical-label ${statusClasses[caseItem.status] ?? 'border-line text-muted'}`}>{caseItem.status}</span></td><td className="px-5 py-4 font-mono text-xs text-ink">{caseItem.evidenceCount}</td><td className="px-5 py-4"><Button to={`/workspace/${caseItem.id}`} variant="secondary" className="border-0 px-0 py-0 text-sm font-medium text-system hover:text-ink">View</Button></td></tr>)}</tbody></table></div>
  </Panel>
}
