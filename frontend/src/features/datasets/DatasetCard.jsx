import { Button } from '../../components/common/Button'
import { StatusBadge } from '../../components/common/StatusBadge'

const statusTone = { VALID: 'success', ISSUES_FOUND: 'evidence', PENDING: 'system' }

export function DatasetCard({ dataset, isSelected, onDelete, onSelect }) {
  return <article className={`border p-5 transition-colors ${isSelected ? 'border-system bg-[#20272d]' : 'border-line bg-panel hover:border-system'}`}>
    <button type="button" className="w-full text-left" onClick={onSelect}>
      <div className="flex items-start justify-between gap-4"><div><p className="technical-label text-system">{dataset.format}</p><h2 className="mt-2 text-lg font-semibold text-ink">{dataset.name}</h2><p className="mt-2 line-clamp-2 text-sm leading-6 text-muted">{dataset.description || 'No description provided.'}</p></div><StatusBadge tone={statusTone[dataset.validation_status] ?? 'system'}>{dataset.validation_status.replaceAll('_', ' ')}</StatusBadge></div>
      <dl className="mt-5 grid grid-cols-3 gap-3 border-t border-line pt-4"><div><dt className="technical-label text-muted">Images</dt><dd className="mt-1 font-mono text-sm text-ink">{dataset.total_images}</dd></div><div><dt className="technical-label text-muted">Labels</dt><dd className="mt-1 font-mono text-sm text-ink">{dataset.total_annotations}</dd></div><div><dt className="technical-label text-muted">Classes</dt><dd className="mt-1 font-mono text-sm text-ink">{Object.keys(dataset.class_distribution).length}</dd></div></dl>
    </button>
    <div className="mt-5 flex justify-between border-t border-line pt-4"><Button variant="secondary" className="px-3 py-1.5 text-xs" onClick={onSelect}>View</Button><button type="button" className="text-xs font-medium text-muted hover:text-evidence" onClick={onDelete}>Delete</button></div>
  </article>
}
