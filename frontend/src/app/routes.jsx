import { createBrowserRouter } from 'react-router-dom'
import { LandingLayout } from '../layouts/LandingLayout'
import { DashboardLayout } from '../layouts/DashboardLayout'
import { DashboardPage } from '../pages/DashboardPage'
import { DatasetsPage } from '../pages/DatasetsPage'
import { CasesPage } from '../pages/CasesPage'
import { UploadPage } from '../pages/UploadPage'
import { ReportsPage } from '../pages/ReportsPage'
import { ROUTES } from '../constants/routes'
import { LandingPage } from '../pages/LandingPage'
import { WorkspaceRoute } from './WorkspaceRoute'
import { RequireAuth } from './RequireAuth'
import { LoginPage } from '../pages/LoginPage'
import { AnalyticsPage } from '../pages/AnalyticsPage'
import { SignupPage } from '../pages/SignupPage'

export const router = createBrowserRouter([
  { element: <LandingLayout />, children: [{ path: ROUTES.landing, element: <LandingPage /> }] },
  { path: ROUTES.login, element: <LoginPage /> },
  { path: ROUTES.signup, element: <SignupPage /> },
  { element: <RequireAuth><DashboardLayout /></RequireAuth>, children: [{ path: ROUTES.dashboard, element: <DashboardPage /> }, { path: ROUTES.analytics, element: <AnalyticsPage /> }, { path: ROUTES.datasets, element: <DatasetsPage /> }, { path: ROUTES.cases, element: <CasesPage /> }, { path: ROUTES.workspace, element: <WorkspaceRoute /> }, { path: ROUTES.upload, element: <UploadPage /> }, { path: ROUTES.reports, element: <ReportsPage /> }] },
])
