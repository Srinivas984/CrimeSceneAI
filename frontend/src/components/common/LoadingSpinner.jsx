export function LoadingSpinner({ label = 'Loading' }) {
  return <span className="inline-flex items-center gap-3 text-sm text-ink" role="status"><span className="h-4 w-4 animate-spin rounded-full border-2 border-system border-t-transparent" /><span>{label}</span></span>
}
