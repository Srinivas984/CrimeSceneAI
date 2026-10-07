import { createBrowserRouter } from 'react-router-dom'
import { LandingLayout } from '../layouts/LandingLayout'
import { DashboardLayout } from '../layouts/DashboardLayout'
import { DashboardPage } from '../pages/DashboardPage'
import { CasesPage } from '../pages/CasesPage'
import { UploadPage } from '../pages/UploadPage'
import { DatasetsPage } from '../pages/DatasetsPage'
import { ReportsPage } from '../pages/ReportsPage'
import { AnalyticsPage } from '../pages/AnalyticsPage'
import { EvidenceStoryboardPage } from '../pages/EvidenceStoryboardPage'
import { ROUTES } from '../constants/routes'
import { LandingPage } from '../pages/LandingPage'
import { WorkspaceRoute } from './WorkspaceRoute'
import { ScenePage } from '../pages/ScenePage'
import { LoginPage } from '../pages/LoginPage'
import { SignupPage } from '../pages/SignupPage'
import { RequireAuth } from './RequireAuth'

export const router = createBrowserRouter([
  { path: ROUTES.login, element: <LoginPage /> },
  { path: ROUTES.signup, element: <SignupPage /> },
  { element: <RequireAuth><DashboardLayout /></RequireAuth>, children: [
    { path: '/cases/:caseId/scene', element: <ScenePage /> },
    { path: ROUTES.dashboard, element: <DashboardPage /> },
    { path: ROUTES.analytics, element: <AnalyticsPage /> },
    { path: ROUTES.datasets, element: <DatasetsPage /> },
    { path: ROUTES.cases, element: <CasesPage /> },
    { path: ROUTES.workspace, element: <WorkspaceRoute /> },
    { path: ROUTES.upload, element: <UploadPage /> },
    { path: ROUTES.reports, element: <ReportsPage /> },
    { path: ROUTES.storyboard, element: <EvidenceStoryboardPage /> },
  ] },
  { element: <LandingLayout />, children: [{ path: ROUTES.landing, element: <LandingPage /> }] },
])
