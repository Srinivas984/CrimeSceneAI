import { Link } from 'react-router-dom'

const variants = {
  primary: 'border-system bg-system text-ink hover:bg-[#4072a2]',
  secondary: 'border-line bg-transparent text-ink hover:border-system hover:text-white',
}

export function Button({ children, className = '', to, variant = 'primary', ...props }) {
  const styles = `inline-flex items-center justify-center gap-3 rounded-sm border px-4 py-3 text-sm font-semibold transition-colors ${variants[variant]} ${className}`

  return to ? <Link className={styles} to={to}>{children}</Link> : <button className={styles} {...props}>{children}</button>
}
