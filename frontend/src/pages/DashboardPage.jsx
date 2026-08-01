import { useEffect, useState } from 'react'
import { ErrorState } from '../components/common/ErrorState'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { StatusBadge } from '../components/common/StatusBadge'
import { DashboardGrid } from '../features/dashboard/DashboardGrid'
import { StatCard } from '../features/dashboard/StatCard'
import { createDashboardData } from '../features/dashboard/dataAdapter'
import { getCases } from '../services/api/cases'
import { getSystemHealth } from '../services/api/system'

export function DashboardPage() {
  const [dashboardData, setDashboardData] = useState(null)
  const [error, setError] = useState(null)

  const loadDashboard = async () => {
    setError(null)
    try {
      const [cases, health] = await Promise.all([getCases(), getSystemHealth()])
      setDashboardData(createDashboardData(cases, health))
    } catch (requestError) {
      setError(requestError.response?.data?.detail ?? 'The operational dashboard could not be loaded from the backend.')
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  if (error) return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10"><ErrorState message={error} onRetry={loadDashboard} /></div>
  if (!dashboardData) return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10"><LoadingSpinner label="Loading operational data" /></div>

  const { activityItems, header, recentCases, reconstructionProgress, statistics, systemServices } = dashboardData
  return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10"><header className="flex flex-col justify-between gap-5 border-b border-line pb-7 md:flex-row md:items-end"><div><p className="technical-label text-system">Operations / home</p><h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">{header.title}</h1><p className="mt-2 text-base text-muted">{header.subtitle}</p></div><div className="flex items-center gap-6"><span className="technical-label text-muted">{header.date}</span><StatusBadge tone="success">{header.status}</StatusBadge></div></header><section className="grid gap-4 py-7 sm:grid-cols-2 xl:grid-cols-4">{statistics.map((statistic) => <StatCard key={statistic.label} {...statistic} />)}</section><DashboardGrid activityItems={activityItems} recentCases={recentCases} reconstructionProgress={reconstructionProgress} systemServices={systemServices} /></div>
}
