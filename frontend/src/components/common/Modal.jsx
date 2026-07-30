import { useEffect } from 'react'

export function Modal({ children, isOpen, onClose, title }) {
  useEffect(() => {
    if (!isOpen) return undefined

    const closeOnEscape = (event) => {
      if (event.key === 'Escape') onClose()
    }

    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [isOpen, onClose])

  if (!isOpen) return null

  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0d1012]/80 p-4" role="presentation" onMouseDown={onClose}><section className="w-full max-w-xl border border-line bg-panel shadow-2xl" role="dialog" aria-modal="true" aria-labelledby="modal-title" onMouseDown={(event) => event.stopPropagation()}><header className="flex items-center justify-between border-b border-line px-6 py-5"><h2 id="modal-title" className="text-lg font-semibold text-ink">{title}</h2><button className="technical-label text-muted hover:text-ink" onClick={onClose}>Close</button></header>{children}</section></div>
}
