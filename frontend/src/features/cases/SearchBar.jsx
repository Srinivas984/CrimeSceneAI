export function SearchBar({ onChange, placeholder, value }) {
  return <label className="relative block"><span className="sr-only">Search cases</span><span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 font-mono text-sm text-muted">⌕</span><input className="h-11 w-full border border-line bg-panel pl-10 pr-4 text-sm text-ink outline-none placeholder:text-muted focus:border-system" type="search" value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} /></label>
}
