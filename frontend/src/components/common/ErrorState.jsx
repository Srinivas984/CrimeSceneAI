import { Button } from './Button'

export function ErrorState({ message, onRetry, retryLabel = 'Retry request', title = 'Request unavailable' }) {
  return <section className="border border-evidence bg-panel p-5" role="alert"><p className="technical-label text-evidence">{title}</p><p className="mt-2 text-sm leading-6 text-ink">{message}</p><Button className="mt-4" variant="secondary" onClick={onRetry}>{retryLabel}</Button></section>
}
