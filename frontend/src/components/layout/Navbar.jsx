import { Link } from 'react-router-dom'
import { StatusBadge } from '../common/StatusBadge'
import { ROUTES } from '../../constants/routes'

const links = [
  { label: 'Overview', target: '#overview' },
  { label: 'Workspace', target: '#workspace' },
  { label: 'Method', target: '#method' },
]

export function Navbar() {
  return <header className="border-b border-line">
    <nav className="mx-auto flex h-[86px] max-w-[1760px] items-center justify-between px-6 lg:px-10" aria-label="Primary navigation">
      <div className="flex items-center gap-12">
        <Link to={ROUTES.landing} className="flex items-center gap-3 text-xl font-semibold tracking-tight text-ink">
          <span className="grid h-7 w-7 grid-cols-3 gap-[2px] border border-system p-1"><i className="bg-system" /><i className="bg-system" /><i className="bg-system" /></span>
          SceneTrace
        </Link>
        <div className="hidden items-center gap-9 md:flex">
          {links.map((link, index) => <a key={link.label} href={link.target} className={`text-sm ${index === 0 ? 'text-ink' : 'text-muted'} hover:text-ink`}>{link.label}</a>)}
        </div>
      </div>
      <div className="hidden items-center gap-8 md:flex"><StatusBadge tone="success">System operational</StatusBadge><span className="technical-label text-muted">IN / FSL-07</span></div>
    </nav>
  </header>
}
