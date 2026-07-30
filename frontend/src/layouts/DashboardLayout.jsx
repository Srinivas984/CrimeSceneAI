import { Link, NavLink, Outlet } from 'react-router-dom'
import { StatusBadge } from '../components/common/StatusBadge'
import { dashboardNavigation } from '../constants/navigation'
import { ROUTES } from '../constants/routes'

export function DashboardLayout() {
  return <div className="min-h-screen bg-canvas"><header className="border-b border-line"><nav className="mx-auto flex h-[68px] max-w-[1760px] items-center justify-between px-6 lg:px-10"><div className="flex items-center gap-10"><Link to={ROUTES.dashboard} className="flex items-center gap-3 text-lg font-semibold tracking-tight text-ink"><span className="grid h-6 w-6 grid-cols-3 gap-[2px] border border-system p-1"><i className="bg-system" /><i className="bg-system" /><i className="bg-system" /></span>SceneTrace</Link><div className="hidden gap-7 md:flex">{dashboardNavigation.map((item) => item.active ? <NavLink key={item.label} to={item.path} className="text-sm text-ink">{item.label}</NavLink> : <span key={item.label} className="text-sm text-muted">{item.label}</span>)}</div></div><StatusBadge tone="success">Secure session</StatusBadge></nav></header><main><Outlet /></main></div>
}
