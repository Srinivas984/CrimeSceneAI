const statusClasses = {
  Queued: 'border-system text-system',
  Ready: 'border-[#66866f] text-[#66866f]',
  Uploading: 'border-evidence text-evidence',
  Complete: 'border-[#66866f] text-[#66866f]',
  Failed: 'border-evidence text-evidence',
}

export function QueueRow({ item }) {
  return <div className="flex items-center justify-between gap-4 border-b border-line px-5 py-4 last:border-0"><div className="min-w-0"><p className="technical-label text-system">{item.id}</p><p className="mt-1 truncate text-sm text-ink">{item.name}</p></div><span className={`shrink-0 border px-2 py-1 technical-label ${statusClasses[item.status]}`}>{item.status}</span></div>
}
