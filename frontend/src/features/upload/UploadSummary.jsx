import { Panel } from '../../components/common/Panel'

export function UploadSummary({ eligibilityNotice, imageCount, minimumImageCount, totalSize }) {
  const isEligible = imageCount >= minimumImageCount
  return <Panel className="p-5"><div className="flex flex-col gap-5 md:flex-row md:items-center md:justify-between"><div><p className="technical-label text-system">Upload summary</p><p className="mt-2 text-sm text-muted">Review local selection before evidence ingestion.</p></div><div className="grid grid-cols-2 gap-x-10 gap-y-4 sm:grid-cols-3"><div><p className="technical-label text-muted">Images selected</p><p className="mt-1 font-mono text-lg text-ink">{imageCount}</p></div><div><p className="technical-label text-muted">Estimated size</p><p className="mt-1 font-mono text-lg text-ink">{totalSize}</p></div><div><p className="technical-label text-muted">Eligibility</p><p className={`mt-1 text-sm font-medium ${isEligible ? 'text-[#66866f]' : 'text-evidence'}`}>{isEligible ? 'Eligible' : 'Needs images'}</p></div></div></div><p className="mt-5 border-t border-line pt-4 text-sm text-muted">{eligibilityNotice}</p></Panel>
}
