import { lazy, Suspense } from 'react'
import { LoadingSpinner } from '../components/common/LoadingSpinner'

const WorkspacePage = lazy(() => import('../pages/WorkspacePage').then((module) => ({ default: module.WorkspacePage })))

export function WorkspaceRoute() {
  return <Suspense fallback={<div className="p-8"><LoadingSpinner label="Loading workspace" /></div>}><WorkspacePage /></Suspense>
}
