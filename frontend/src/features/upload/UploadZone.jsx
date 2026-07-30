import { useRef, useState } from 'react'
import { Button } from '../../components/common/Button'

export function UploadZone({ acceptedFormats, onFilesSelected }) {
  const inputRef = useRef(null)
  const [isDragging, setIsDragging] = useState(false)
  const handleFiles = (files) => onFilesSelected(Array.from(files).filter((file) => file.type.startsWith('image/')))
  const handleDrop = (event) => {
    event.preventDefault()
    setIsDragging(false)
    handleFiles(event.dataTransfer.files)
  }

  return <section className={`border border-dashed p-8 text-center transition-colors sm:p-12 ${isDragging ? 'border-system bg-[#1f2c35]' : 'border-line bg-panel'}`} onDragEnter={(event) => { event.preventDefault(); setIsDragging(true) }} onDragOver={(event) => event.preventDefault()} onDragLeave={(event) => { event.preventDefault(); setIsDragging(false) }} onDrop={handleDrop}><input ref={inputRef} className="sr-only" type="file" accept=".png,.jpeg,.jpg,image/png,image/jpeg" multiple onChange={(event) => { handleFiles(event.target.files); event.target.value = '' }} /><div className="mx-auto flex h-12 w-12 items-center justify-center border border-system text-xl text-system" aria-hidden>⇧</div><h2 className="mt-5 text-lg font-semibold text-ink">Drop scene photographs here</h2><p className="mx-auto mt-2 max-w-md text-sm leading-6 text-muted">Select one or more source images for evidence ingestion. Files remain local until an upload is started.</p><Button className="mt-6" type="button" onClick={() => inputRef.current?.click()}>Browse images</Button><p className="mt-5 technical-label text-muted">Accepted formats / {acceptedFormats}</p></section>
}
