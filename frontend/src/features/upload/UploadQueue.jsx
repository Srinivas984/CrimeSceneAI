import { Panel } from '../../components/common/Panel'
import { QueueRow } from './QueueRow'

export function UploadQueue({ items }) {
  return <Panel className="overflow-hidden"><header className="flex items-center justify-between border-b border-line px-5 py-4"><div><p className="technical-label text-system">Processing queue</p><h2 className="mt-1 text-base font-semibold text-ink">Evidence ingestion status</h2></div><span className="technical-label text-muted">Mock queue</span></header><div>{items.map((item) => <QueueRow key={item.id} item={item} />)}</div></Panel>
}
