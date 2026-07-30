import { ActivityTimeline } from './ActivityTimeline'
import { ProgressPanel } from './ProgressPanel'
import { RecentCasesTable } from './RecentCasesTable'
import { SystemStatusPanel } from './SystemStatusPanel'

export function DashboardGrid({ activityItems, recentCases, reconstructionProgress, systemServices }) {
  return <div className="grid gap-5 xl:grid-cols-3"><div className="space-y-5 xl:col-span-2"><RecentCasesTable cases={recentCases} /><ProgressPanel items={reconstructionProgress} /></div><aside className="space-y-5"><ActivityTimeline items={activityItems} /><SystemStatusPanel services={systemServices} /></aside></div>
}
