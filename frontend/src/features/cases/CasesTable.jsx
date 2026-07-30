import { Panel } from '../../components/common/Panel'
import { CaseRow } from './CaseRow'

export function CasesTable({ cases, columns }) {
  return <Panel className="overflow-hidden"><div className="overflow-x-auto"><table className="min-w-[1120px] w-full text-left"><thead className="border-b border-line bg-[#181d21]"><tr>{columns.map((column) => <th key={column} className="px-5 py-3 technical-label font-normal text-muted">{column}</th>)}</tr></thead><tbody>{cases.map((caseItem) => <CaseRow key={caseItem.id} caseItem={caseItem} />)}</tbody></table></div>{cases.length === 0 && <p className="px-5 py-12 text-center text-sm text-muted">No cases match the current criteria.</p>}</Panel>
}
