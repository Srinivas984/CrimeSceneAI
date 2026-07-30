import { Outlet } from 'react-router-dom'
import { Navbar } from '../components/layout/Navbar'

export function LandingLayout() {
  return <div className="min-h-screen bg-canvas"><Navbar /><main><Outlet /></main></div>
}
