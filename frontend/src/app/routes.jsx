import { createBrowserRouter } from 'react-router-dom'
import { LandingLayout } from '../layouts/LandingLayout'
import { DashboardLayout } from '../layouts/DashboardLayout'
import { DashboardPage } from '../pages/DashboardPage'
import { CasesPage } from '../pages/CasesPage'
import { WorkspacePage } from '../pages/WorkspacePage'
import { UploadPage } from '../pages/UploadPage'
import { ROUTES } from '../constants/routes'
import { LandingPage } from '../pages/LandingPage'

export const router = createBrowserRouter([
  { element: <LandingLayout />, children: [{ path: ROUTES.landing, element: <LandingPage /> }] },
  { element: <DashboardLayout />, children: [{ path: ROUTES.dashboard, element: <DashboardPage /> }] },
  { element: <DashboardLayout />, children: [{ path: ROUTES.cases, element: <CasesPage /> }] },
  { element: <DashboardLayout />, children: [{ path: ROUTES.workspace, element: <WorkspacePage /> }] },
  { element: <DashboardLayout />, children: [{ path: ROUTES.upload, element: <UploadPage /> }] },
])
