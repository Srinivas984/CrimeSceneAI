import { Navigate, useLocation } from 'react-router-dom'
import { ROUTES } from '../constants/routes'

export function RequireAuth({ children }) {
  const location = useLocation()
  return window.localStorage.getItem('forensic_access_token')
    ? children
    : <Navigate to={ROUTES.login} replace state={{ from: location.pathname }} />
}
