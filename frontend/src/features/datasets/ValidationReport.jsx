import { Button } from '../../components/common/Button'
import { Panel } from '../../components/common/Panel'

const reportSections = [
  ['Missing images', 'missing_images'],
  ['Missing labels', 'missing_labels'],
  ['Duplicate files', 'duplicate_files'],
  ['Unsupported files', 'unsupported_files'],
  ['Incorrect references', 'incorrect_annotation_references'],
]

export function ValidationReport({ dataset, isValidating, onValidate }) {
  const report = dataset.validation_report ?? {}
  const hasIssues = reportSections.some(([, key]) => report[key]?.length)

  return <Panel className="p-5"><div className="flex items-start justify-between gap-4"><div><h2 className="text-base font-semibold text-ink">Validation report</h2><p className="mt-2 text-sm text-muted">{report.is_valid ? 'Dataset references and annotations are valid.' : hasIssues ? 'Review the reported files before using this dataset for training.' : 'Run validation after importing annotations.'}</p></div><Button variant="secondary" className="shrink-0 px-3 py-1.5 text-xs" disabled={isValidating} onClick={onValidate}>{isValidating ? 'Validating...' : 'Run validation'}</Button></div><div className="mt-5 space-y-4">{reportSections.map(([label, key]) => <ReportRow key={key} label={label} items={report[key] ?? []} />)}</div></Panel>
}

function ReportRow({ label, items }) {
  return <div className="border-t border-line pt-4"><div className="flex justify-between gap-4"><h3 className="text-sm font-medium text-ink">{label}</h3><span className={`font-mono text-xs ${items.length ? 'text-evidence' : 'text-[#66866f]'}`}>{items.length}</span></div>{items.length > 0 && <ul className="mt-2 max-h-28 space-y-1 overflow-y-auto font-mono text-xs text-muted">{items.map((item, index) => <li key={`${JSON.stringify(item)}-${index}`}>{Array.isArray(item) ? item.join(', ') : item}</li>)}</ul>}</div>
}
