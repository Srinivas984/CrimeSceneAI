import { useEffect, useRef, useState } from 'react'
import { Button } from '../components/common/Button'
import { ErrorState } from '../components/common/ErrorState'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { DatasetCard } from '../features/datasets/DatasetCard'
import { DatasetCreateModal } from '../features/datasets/DatasetCreateModal'
import { DatasetStatistics } from '../features/datasets/DatasetStatistics'
import { EvidenceClassList } from '../features/datasets/EvidenceClassList'
import { ValidationReport } from '../features/datasets/ValidationReport'
import { createDataset, deleteDataset, getDataset, getDatasets, getEvidenceClasses, importDataset, validateDataset } from '../services/api/datasets'

const errorMessage = (error, fallback) => error.response?.data?.detail ?? fallback

export function DatasetsPage() {
  const importInputRef = useRef(null)
  const [datasets, setDatasets] = useState([])
  const [evidenceClasses, setEvidenceClasses] = useState([])
  const [selectedDataset, setSelectedDataset] = useState(null)
  const [selectedDatasetId, setSelectedDatasetId] = useState(null)
  const [isCreateOpen, setIsCreateOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [isValidating, setIsValidating] = useState(false)
  const [error, setError] = useState(null)

  const loadRegistry = async (preferredId = null) => {
    setIsLoading(true)
    setError(null)
    try {
      const [nextDatasets, nextClasses] = await Promise.all([getDatasets(), getEvidenceClasses()])
      setDatasets(nextDatasets)
      setEvidenceClasses(nextClasses)
      setSelectedDatasetId((currentId) => preferredId ?? currentId ?? nextDatasets[0]?.id ?? null)
    } catch (requestError) {
      setError(errorMessage(requestError, 'The dataset registry could not be loaded from the backend.'))
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadRegistry()
  }, [])

  useEffect(() => {
    if (!selectedDatasetId) {
      setSelectedDataset(null)
      return undefined
    }

    let ignore = false
    getDataset(selectedDatasetId)
      .then((dataset) => {
        if (!ignore) setSelectedDataset(dataset)
      })
      .catch((requestError) => {
        if (!ignore) setError(errorMessage(requestError, 'The selected dataset could not be loaded.'))
      })

    return () => {
      ignore = true
    }
  }, [selectedDatasetId])

  const handleCreate = async (payload) => {
    setIsSaving(true)
    setError(null)
    try {
      const dataset = await createDataset(payload)
      setIsCreateOpen(false)
      await loadRegistry(dataset.id)
    } catch (requestError) {
      setError(errorMessage(requestError, 'Dataset creation failed.'))
    } finally {
      setIsSaving(false)
    }
  }

  const handleImport = async (event) => {
    const [file] = event.target.files
    event.target.value = ''
    if (!file) return

    setIsSaving(true)
    setError(null)
    try {
      const dataset = await importDataset({ file })
      await loadRegistry(dataset.id)
    } catch (requestError) {
      setError(errorMessage(requestError, 'Dataset import failed. Use a supported ZIP archive.'))
    } finally {
      setIsSaving(false)
    }
  }

  const handleValidate = async () => {
    if (!selectedDatasetId) return
    setIsValidating(true)
    setError(null)
    try {
      const dataset = await validateDataset(selectedDatasetId)
      setSelectedDataset(dataset)
      setDatasets((current) => current.map((item) => item.id === dataset.id ? dataset : item))
    } catch (requestError) {
      setError(errorMessage(requestError, 'Dataset validation failed.'))
    } finally {
      setIsValidating(false)
    }
  }

  const handleDelete = async (dataset) => {
    if (!window.confirm(`Delete dataset “${dataset.name}”? This removes its imported files.`)) return
    setError(null)
    try {
      await deleteDataset(dataset.id)
      const remaining = datasets.filter((item) => item.id !== dataset.id)
      setDatasets(remaining)
      if (selectedDatasetId === dataset.id) setSelectedDatasetId(remaining[0]?.id ?? null)
    } catch (requestError) {
      setError(errorMessage(requestError, 'Dataset deletion failed.'))
    }
  }

  return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10">
    <header className="flex flex-col justify-between gap-5 border-b border-line pb-7 md:flex-row md:items-end"><div><p className="technical-label text-system">Forensic training data / registry</p><h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">Datasets</h1><p className="mt-2 text-base text-muted">Prepare validated forensic evidence datasets for future model development.</p></div><div className="flex flex-wrap gap-3"><input ref={importInputRef} className="sr-only" type="file" accept=".zip,application/zip" onChange={handleImport} /><Button variant="secondary" disabled={isSaving} onClick={() => importInputRef.current?.click()}>{isSaving ? 'Working...' : 'Import dataset'}</Button><Button disabled={isSaving} onClick={() => setIsCreateOpen(true)}>Create dataset</Button></div></header>

    {error && <div className="mt-6"><ErrorState message={error} onRetry={loadRegistry} /></div>}
    {isLoading ? <div className="py-12"><LoadingSpinner label="Loading dataset registry" /></div> : <section className="grid gap-5 py-7 xl:grid-cols-[minmax(0,1.25fr)_minmax(380px,0.75fr)]"><div><div className="mb-4 flex items-center justify-between"><p className="technical-label text-muted">{datasets.length} datasets</p><p className="technical-label text-muted">YOLO / COCO / VOC / JSON</p></div>{datasets.length ? <div className="grid gap-4 md:grid-cols-2">{datasets.map((dataset) => <DatasetCard key={dataset.id} dataset={dataset} isSelected={selectedDatasetId === dataset.id} onSelect={() => setSelectedDatasetId(dataset.id)} onDelete={() => handleDelete(dataset)} />)}</div> : <div className="border border-dashed border-line bg-panel p-8 text-center text-sm text-muted">Create an empty dataset or import a supported ZIP archive to begin.</div>}</div><EvidenceClassList classes={evidenceClasses} /></section>}

    {selectedDataset && <section className="space-y-5 border-t border-line py-7"><div className="flex flex-wrap items-end justify-between gap-4"><div><p className="technical-label text-system">Selected dataset / {selectedDataset.format}</p><h2 className="mt-2 text-2xl font-semibold text-ink">{selectedDataset.name}</h2></div><p className="font-mono text-xs text-muted">{selectedDataset.source_file_name ?? 'Created in registry'}</p></div><DatasetStatistics dataset={selectedDataset} /><ValidationReport dataset={selectedDataset} isValidating={isValidating} onValidate={handleValidate} /></section>}

    <DatasetCreateModal isOpen={isCreateOpen} isSaving={isSaving} onClose={() => setIsCreateOpen(false)} onCreate={handleCreate} />
  </div>
}
