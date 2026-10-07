import { StatusBadge } from '../../components/common/StatusBadge'
import { CASE_STATUS } from '../../constants/status'
import { ActionMenu } from './ActionMenu'

const statusTones = {
  [CASE_STATUS.open]: 'system',
  [CASE_STATUS.processing]: 'evidence',
  [CASE_STATUS.completed]: 'success',
  [CASE_STATUS.archived]: 'system',
  UPLOADED: 'system',
  DETECTING: 'evidence',
  RECONSTRUCTING: 'evidence',
  RECONSTRUCTION_FAILED: 'evidence',
  COMPLETED: 'success',
  COMPLETED_WITH_WARNINGS: 'evidence',
}

export function CaseRow({ caseItem }) {
  return <tr className="border-b border-line last:border-0 hover:bg-[#20272d]"><td className="px-5 py-4 font-mono text-xs text-system">{caseItem.id}</td><td className="px-5 py-4"><p className="text-sm font-medium text-ink">{caseItem.title}</p><p className="mt-1 text-xs text-muted">{caseItem.location}</p></td><td className="px-5 py-4 text-sm text-ink">{caseItem.investigator}</td><td className="px-5 py-4 font-mono text-xs text-muted">{caseItem.created}</td><td className="px-5 py-4"><StatusBadge tone={statusTones[caseItem.status] ?? 'system'}>{caseItem.status}</StatusBadge></td><td className="px-5 py-4 font-mono text-xs text-ink">{caseItem.evidence}</td><td className="px-5 py-4 font-mono text-xs text-muted">{caseItem.updated}</td><td className="px-5 py-4"><ActionMenu caseId={caseItem.id} /></td></tr>
}
