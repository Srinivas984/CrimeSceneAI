import { useEffect, useMemo, useRef, useState } from 'react'
import { Button } from '../components/common/Button'
import { ErrorState } from '../components/common/ErrorState'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Panel } from '../components/common/Panel'
import { StatusBadge } from '../components/common/StatusBadge'
import { ImageThumbnail } from '../features/upload/ImageThumbnail'
import { UploadQueue } from '../features/upload/UploadQueue'
import { UploadResult } from '../features/upload/UploadResult'
import { UploadSummary } from '../features/upload/UploadSummary'
import { UploadZone } from '../features/upload/UploadZone'
import { uploadPageData } from '../features/upload/config'
import { uploadEvidence } from '../services/api/upload'

const formatFileSize = (bytes) => `${(bytes / 1024 / 1024).toFixed(bytes >= 1024 * 1024 ? 1 : 2)} MB`

const getUploadErrorMessage = (error) => {
  if (error.response) return error.response.data?.detail ?? 'The evidence service could not accept this selection. Review the files and retry.'
  if (error.request) return 'The evidence service could not be reached. Verify the server connection and retry.'
  return 'The upload could not be prepared. Please retry the selected images.'
}

export function UploadPage() {
  const [selectedImages, setSelectedImages] = useState([])
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploadResult, setUploadResult] = useState(null)
  const [uploadError, setUploadError] = useState(null)
  const selectedImagesRef = useRef([])
  const imageCount = selectedImages.length
  const totalSize = useMemo(() => formatFileSize(selectedImages.reduce((total, image) => total + image.bytes, 0)), [selectedImages])
  const queueItems = useMemo(() => selectedImages.map((image) => ({ id: image.id, name: image.name, status: isUploading ? 'Uploading' : uploadResult ? 'Complete' : 'Queued' })), [isUploading, selectedImages, uploadResult])

  useEffect(() => {
    selectedImagesRef.current = selectedImages
  }, [selectedImages])

  useEffect(() => () => selectedImagesRef.current.forEach((image) => URL.revokeObjectURL(image.previewUrl)), [])

  const addImages = (files) => {
    const images = files.map((file, index) => ({ id: `${file.name}-${file.lastModified}-${index}`, name: file.name, size: formatFileSize(file.size), bytes: file.size, file, previewUrl: URL.createObjectURL(file) }))
    setUploadError(null)
    setUploadResult(null)
    setSelectedImages((currentImages) => [...currentImages, ...images])
  }
  const removeImage = (imageId) => setSelectedImages((images) => {
    const removedImage = images.find((image) => image.id === imageId)
    if (removedImage) URL.revokeObjectURL(removedImage.previewUrl)
    return images.filter((image) => image.id !== imageId)
  })
  const clearSelection = () => {
    selectedImages.forEach((image) => URL.revokeObjectURL(image.previewUrl))
    setSelectedImages([])
    setUploadError(null)
    setUploadResult(null)
    setUploadProgress(0)
  }
  const startUpload = async () => {
    if (selectedImages.length === 0) return

    setIsUploading(true)
    setUploadProgress(0)
    setUploadError(null)
    setUploadResult(null)
    try {
      const response = await uploadEvidence(selectedImages.map((image) => image.file), setUploadProgress)
      setUploadResult(response)
    } catch (error) {
      setUploadError(getUploadErrorMessage(error))
    } finally {
      setIsUploading(false)
    }
  }

  const intakeCase = uploadResult ? { id: uploadResult.case_id, title: 'Uploaded evidence case', evidenceCount: uploadResult.images_uploaded, status: uploadResult.job_status ?? 'QUEUED' } : null
  return <div className="mx-auto max-w-[1760px] px-6 py-8 lg:px-10 lg:py-10"><header className="border-b border-line pb-7"><p className="technical-label text-system">Evidence ingestion / photographs</p><h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink">{uploadPageData.title}</h1><p className="mt-2 text-base text-muted">{uploadPageData.subtitle}</p></header><section className="mt-7"><Panel className="p-5"><div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-5"><div><p className="technical-label text-muted">Case ID</p><p className="mt-2 break-all font-mono text-sm text-system">{intakeCase?.id ?? 'Assigned after upload'}</p></div><div><p className="technical-label text-muted">Case title</p><p className="mt-2 text-sm font-medium text-ink">{intakeCase?.title ?? 'New evidence intake'}</p></div><div><p className="technical-label text-muted">Lead investigator</p><p className="mt-2 text-sm text-ink">Not assigned</p></div><div><p className="technical-label text-muted">Evidence count</p><p className="mt-2 font-mono text-sm text-ink">{intakeCase?.evidenceCount ?? imageCount}</p></div><div><p className="technical-label text-muted">Status</p><div className="mt-2"><StatusBadge tone={uploadError ? 'evidence' : 'system'}>{uploadError ? 'UPLOAD FAILED' : intakeCase?.status ?? 'READY'}</StatusBadge></div></div></div></Panel></section><section className="mt-5"><UploadZone acceptedFormats={uploadPageData.acceptedFormats} onFilesSelected={addImages} /></section>{imageCount > 0 && <section className="mt-5"><div className="mb-4 flex items-center justify-between"><div><p className="technical-label text-system">Selected images</p><h2 className="mt-1 text-xl font-semibold text-ink">Local evidence selection</h2></div><Button variant="secondary" onClick={clearSelection} disabled={isUploading}>Clear selection</Button></div><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{selectedImages.map((image) => <ImageThumbnail key={image.id} image={image} onRemove={removeImage} />)}</div></section>}<section className="mt-5"><UploadSummary imageCount={imageCount} totalSize={totalSize} minimumImageCount={uploadPageData.minimumImageCount} eligibilityNotice={uploadPageData.eligibilityNotice} /></section>{uploadError && <section className="mt-5"><ErrorState message={uploadError} onRetry={startUpload} /></section>}{uploadResult && <section className="mt-5"><UploadResult result={uploadResult} /></section>}<section className="mt-5 grid gap-5 xl:grid-cols-[1fr_1.7fr]"><Panel className="flex flex-col justify-between p-5"><div><p className="technical-label text-system">Upload control</p><h2 className="mt-2 text-lg font-semibold text-ink">{isUploading ? 'Evidence transfer in progress' : 'Ready for intake'}</h2>{isUploading ? <div className="mt-4"><LoadingSpinner label={`Uploading… ${uploadProgress}%`} /><progress className="mt-4 h-1.5 w-full accent-[#35618c]" value={uploadProgress} max="100">{uploadProgress}%</progress></div> : <p className="mt-2 text-sm leading-6 text-muted">Selected evidence will be transmitted to the active forensic intake service.</p>}</div><Button className="mt-8 w-full" disabled={imageCount === 0 || isUploading} type="button" onClick={startUpload}>{isUploading ? 'Uploading…' : 'Start upload'}</Button></Panel><UploadQueue items={queueItems} /></section></div>
}
