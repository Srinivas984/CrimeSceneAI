import { StatusBadge } from '../components/common/StatusBadge'
import { DashboardGrid } from '../features/dashboard/DashboardGrid'
import { StatCard } from '../features/dashboard/StatCard'
import { activityItems, dashboardHeader, recentCases, reconstructionProgress, statistics, systemServices } from '../features/dashboard/mockData'

export function DashboardPage() {
  return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10"><header className="flex flex-col justify-between gap-5 border-b border-line pb-7 md:flex-row md:items-end"><div><p className="technical-label text-system">Operations / home</p><h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">{dashboardHeader.title}</h1><p className="mt-2 text-base text-muted">{dashboardHeader.subtitle}</p></div><div className="flex items-center gap-6"><span className="technical-label text-muted">{dashboardHeader.date}</span><StatusBadge tone="success">{dashboardHeader.status}</StatusBadge></div></header><section className="grid gap-4 py-7 sm:grid-cols-2 xl:grid-cols-4">{statistics.map((statistic) => <StatCard key={statistic.label} {...statistic} />)}</section><DashboardGrid activityItems={activityItems} recentCases={recentCases} reconstructionProgress={reconstructionProgress} systemServices={systemServices} /></div>
}
