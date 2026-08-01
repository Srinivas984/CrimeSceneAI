import { Panel } from '../../components/common/Panel'

const formatSize = (bytes) => {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
  return `${(bytes / (1024 ** index)).toFixed(index ? 1 : 0)} ${units[index]}`
}

export function DatasetStatistics({ dataset }) {
  const statistics = [
    ['Total images', dataset.total_images],
    ['Annotations', dataset.total_annotations],
    ['Evidence classes', Object.keys(dataset.class_distribution).length],
    ['Dataset size', formatSize(dataset.size_bytes)],
  ]

  return <Panel className="p-5"><h2 className="text-base font-semibold text-ink">Dataset statistics</h2><div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{statistics.map(([label, value]) => <div key={label} className="border border-line bg-[#181d21] p-4"><p className="technical-label text-muted">{label}</p><p className="mt-3 font-mono text-xl text-ink">{value}</p></div>)}</div><div className="mt-5 grid gap-5 lg:grid-cols-2"><Distribution title="Class distribution" values={dataset.class_distribution} /><Distribution title="Dataset split" values={dataset.split_distribution} /></div></Panel>
}

function Distribution({ title, values }) {
  const entries = Object.entries(values)

  return <div><h3 className="technical-label text-system">{title}</h3>{entries.length ? <ul className="mt-3 space-y-3">{entries.map(([label, value]) => <li key={label} className="flex justify-between gap-4 border-b border-line pb-2 text-sm last:border-0"><span className="text-ink">{label}</span><span className="font-mono text-muted">{value}</span></li>)}</ul> : <p className="mt-3 text-sm text-muted">No classified annotations yet.</p>}</div>
}
