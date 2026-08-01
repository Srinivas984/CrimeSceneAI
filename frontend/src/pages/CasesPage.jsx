import { useEffect, useMemo, useState } from 'react'
import { ErrorState } from '../components/common/ErrorState'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { CasesTable } from '../features/cases/CasesTable'
import { FilterBar } from '../features/cases/FilterBar'
import { NewCaseModal } from '../features/cases/NewCaseModal'
import { PageActions } from '../features/cases/PageActions'
import { SearchBar } from '../features/cases/SearchBar'
import { caseTableColumns, casesPageData, newCaseFields, sortOptions, statusFilterOptions } from '../features/cases/config'
import { createCaseRows } from '../features/cases/dataAdapter'
import { getCases } from '../services/api/cases'

const sortCases = (items, sortValue) => {
  if (sortValue === 'Case ID') return [...items].sort((first, second) => first.id.localeCompare(second.id))
  if (sortValue === 'Evidence Count') return [...items].sort((first, second) => second.evidence - first.evidence)
  if (sortValue === 'Oldest') return [...items].reverse()
  return items
}

export function CasesPage() {
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [searchValue, setSearchValue] = useState('')
  const [statusValue, setStatusValue] = useState('All')
  const [sortValue, setSortValue] = useState(sortOptions[0])
  const [cases, setCases] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)
  const loadCases = async () => {
    setIsLoading(true)
    setError(null)
    try {
      setCases(createCaseRows(await getCases()))
    } catch (requestError) {
      setError(requestError.response?.data?.detail ?? 'The case registry could not be loaded from the backend.')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadCases()
  }, [])

  const filteredCases = useMemo(() => {
    const searchTerm = searchValue.toLowerCase().trim()
    const matchingCases = cases.filter((caseItem) => (statusValue === 'All' || caseItem.status === statusValue) && [caseItem.id, caseItem.title, caseItem.investigator, caseItem.location].some((value) => value.toLowerCase().includes(searchTerm)))
    return sortCases(matchingCases, sortValue)
  }, [cases, searchValue, sortValue, statusValue])

  return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10"><header className="flex flex-col justify-between gap-5 border-b border-line pb-7 md:flex-row md:items-end"><div><p className="technical-label text-system">Case management / registry</p><h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">{casesPageData.title}</h1><p className="mt-2 text-base text-muted">{casesPageData.subtitle}</p></div><PageActions onNewCase={() => setIsModalOpen(true)} /></header><section className="flex flex-col gap-4 py-7 xl:flex-row xl:items-center xl:justify-between"><div className="w-full xl:max-w-2xl"><SearchBar value={searchValue} onChange={setSearchValue} placeholder={casesPageData.searchPlaceholder} /></div><FilterBar statusOptions={statusFilterOptions} sortOptions={sortOptions} statusValue={statusValue} sortValue={sortValue} onStatusChange={setStatusValue} onSortChange={setSortValue} /></section>{isLoading ? <div className="py-12"><LoadingSpinner label="Loading case registry" /></div> : error ? <ErrorState message={error} onRetry={loadCases} /> : <CasesTable cases={filteredCases} columns={caseTableColumns} />}<NewCaseModal fields={newCaseFields} isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} /></div>
}
