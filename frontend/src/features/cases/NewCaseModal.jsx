import { useState } from 'react'
import { Button } from '../../components/common/Button'
import { Modal } from '../../components/common/Modal'

const inputClassName = 'mt-2 w-full border border-line bg-[#14181c] px-3 py-2.5 text-sm text-ink outline-none placeholder:text-muted focus:border-system'

export function NewCaseModal({ fields, isOpen, onClose }) {
  const [formValues, setFormValues] = useState({ priority: fields.find((field) => field.id === 'priority')?.options[0] ?? '' })
  const updateValue = (event) => setFormValues((values) => ({ ...values, [event.target.name]: event.target.value }))

  return <Modal isOpen={isOpen} onClose={onClose} title="Create new case"><form onSubmit={(event) => { event.preventDefault(); onClose() }}><div className="grid gap-5 p-6 sm:grid-cols-2">{fields.map((field) => <label key={field.id} className={field.type === 'textarea' ? 'sm:col-span-2' : ''}><span className="technical-label text-muted">{field.label}</span>{field.type === 'textarea' ? <textarea className={inputClassName} rows="4" name={field.id} value={formValues[field.id] ?? ''} onChange={updateValue} placeholder={field.placeholder} /> : field.type === 'select' ? <select className={inputClassName} name={field.id} value={formValues[field.id] ?? ''} onChange={updateValue}>{field.options.map((option) => <option key={option}>{option}</option>)}</select> : <input className={inputClassName} type={field.type} name={field.id} value={formValues[field.id] ?? ''} onChange={updateValue} placeholder={field.placeholder} required={field.required} />}</label>)}</div><footer className="flex justify-end gap-3 border-t border-line px-6 py-5"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button type="submit">Create case</Button></footer></form></Modal>
}
