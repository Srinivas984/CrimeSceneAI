import { useState } from 'react'
import { Button } from '../../components/common/Button'
import { Modal } from '../../components/common/Modal'

const formats = ['YOLO', 'COCO', 'PASCAL_VOC', 'CUSTOM_JSON']

export function DatasetCreateModal({ isOpen, isSaving, onClose, onCreate }) {
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [format, setFormat] = useState('YOLO')

  const submit = async (event) => {
    event.preventDefault()
    await onCreate({ name, description, format })
    setName('')
    setDescription('')
    setFormat('YOLO')
  }

  return <Modal isOpen={isOpen} onClose={onClose} title="Create dataset"><form onSubmit={submit}><div className="grid gap-5 p-6"><Field label="Dataset name"><input required value={name} onChange={(event) => setName(event.target.value)} className="w-full border border-line bg-[#181d21] px-3 py-2 text-sm text-ink outline-none focus:border-system" /></Field><Field label="Description"><textarea value={description} onChange={(event) => setDescription(event.target.value)} rows="3" className="w-full border border-line bg-[#181d21] px-3 py-2 text-sm text-ink outline-none focus:border-system" /></Field><Field label="Annotation format"><select value={format} onChange={(event) => setFormat(event.target.value)} className="w-full border border-line bg-[#181d21] px-3 py-2 text-sm text-ink outline-none focus:border-system">{formats.map((item) => <option key={item}>{item}</option>)}</select></Field></div><footer className="flex justify-end gap-3 border-t border-line px-6 py-5"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button type="submit" disabled={isSaving}>{isSaving ? 'Creating...' : 'Create dataset'}</Button></footer></form></Modal>
}

function Field({ label, children }) {
  return <label><span className="technical-label text-muted">{label}</span><div className="mt-2">{children}</div></label>
}
