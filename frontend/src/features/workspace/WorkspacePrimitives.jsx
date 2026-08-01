import { Button } from '../../components/common/Button'

export function WorkspaceSectionHeader({ title, label }) {
  return <div className="flex items-center justify-between border-b border-line pb-4"><h2 className="text-base font-semibold text-ink">{title}</h2><span className="technical-label text-muted">{label}</span></div>
}

export function WorkspaceErrorState({ message, onRetry }) {
  return <div className="rounded-sm border border-evidence bg-panel p-5 text-sm text-ink"><p className="technical-label text-evidence">Workspace unavailable</p><p className="mt-2 leading-6">{message}</p><Button className="mt-4" variant="secondary" onClick={onRetry}>Retry</Button></div>
}

export function WorkspaceEmptyState({ message }) {
  return <div className="rounded-sm border border-line bg-panel p-5 text-sm text-muted">{message}</div>
}
