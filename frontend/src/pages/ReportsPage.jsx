import { useEffect, useState } from 'react'
import { Button } from '../components/common/Button'
import { ErrorState } from '../components/common/ErrorState'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Panel } from '../components/common/Panel'
import { getCases } from '../services/api/cases'

export function ReportsPage() {
  const [cases, setCases] = useState([])
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(true)

  const loadCases = async () => {
    setIsLoading(true)
    setError(null)

    try {
      setCases(await getCases())
    } catch (requestError) {
      setError(requestError.response?.data?.detail ?? 'The report registry could not be loaded from the backend.')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadCases()
  }, [])

  return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10">
    <header className="border-b border-line pb-7">
      <p className="technical-label text-system">Reporting / case records</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">Reports</h1>
      <p className="mt-2 text-base text-muted">Open a case workspace to review and download its existing forensic report.</p>
    </header>

    <section className="py-7">
      {isLoading ? <LoadingSpinner label="Loading report registry" /> : error ? <ErrorState message={error} onRetry={loadCases} /> : <Panel className="overflow-hidden">
        <div className="overflow-x-auto"><table className="min-w-[680px] w-full text-left"><thead className="border-b border-line bg-[#181d21]"><tr>{['Case ID', 'Title', 'Status', 'Evidence', 'Action'].map((label) => <th key={label} className="px-5 py-3 technical-label font-normal text-muted">{label}</th>)}</tr></thead><tbody>{cases.map((caseItem) => <tr key={caseItem.id} className="border-b border-line last:border-0 hover:bg-[#20272d]"><td className="px-5 py-4 font-mono text-xs text-system">{caseItem.id}</td><td className="px-5 py-4 text-sm font-medium text-ink">{caseItem.title}</td><td className="px-5 py-4 technical-label text-muted">{caseItem.status}</td><td className="px-5 py-4 font-mono text-xs text-ink">{caseItem.image_count}</td><td className="px-5 py-4"><Button to={`/workspace/${caseItem.id}`} variant="secondary" className="px-3 py-1.5 text-xs">Open report</Button></td></tr>)}</tbody></table></div>
      </Panel>}
    </section>
  </div>
}
