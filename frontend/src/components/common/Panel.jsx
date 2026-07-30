export function Panel({ children, className = '' }) {
  return <section className={`border border-line bg-panel ${className}`}>{children}</section>
}
