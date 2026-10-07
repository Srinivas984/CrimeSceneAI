import { Link } from 'react-router-dom'

export function ActionMenu({ caseId }) {
  const workspacePath = `/workspace/${caseId}`

  return <div className="flex items-center gap-4 whitespace-nowrap"><Link to={`/cases/${caseId}/scene`} className="text-sm font-medium text-system hover:text-ink">Enter scene</Link><Link to={workspacePath} className="text-sm font-medium text-system hover:text-ink">Open workspace</Link><button className="text-sm text-muted hover:text-evidence">Archive</button></div>
}
