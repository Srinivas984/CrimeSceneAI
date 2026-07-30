import { Button } from '../../components/common/Button'

export function PageActions({ onNewCase }) {
  return <div className="flex flex-wrap gap-3"><Button onClick={onNewCase}>New case <span aria-hidden>+</span></Button><Button disabled variant="secondary" className="cursor-not-allowed opacity-45">Import case</Button><Button disabled variant="secondary" className="cursor-not-allowed opacity-45">Export list</Button></div>
}
