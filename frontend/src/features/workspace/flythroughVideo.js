const WEBM_MIME_TYPES = [
  'video/webm;codecs=vp9',
  'video/webm;codecs=vp8',
  'video/webm',
]

export function selectWebmMimeType(MediaRecorderConstructor = globalThis.MediaRecorder) {
  if (!MediaRecorderConstructor) return null
  if (typeof MediaRecorderConstructor.isTypeSupported !== 'function') return 'video/webm'

  return WEBM_MIME_TYPES.find((mimeType) => MediaRecorderConstructor.isTypeSupported(mimeType)) ?? null
}

export function getFlythroughVideoSupport(canvas, MediaRecorderConstructor = globalThis.MediaRecorder) {
  if (!MediaRecorderConstructor) {
    return { isSupported: false, message: 'Video export is unavailable because this browser does not support MediaRecorder.', mimeType: null }
  }
  if (!canvas || typeof canvas.captureStream !== 'function') {
    return { isSupported: false, message: 'Video export is unavailable because this browser cannot capture the WebGL canvas.', mimeType: null }
  }

  const mimeType = selectWebmMimeType(MediaRecorderConstructor)
  if (!mimeType) {
    return { isSupported: false, message: 'Video export is unavailable because this browser has no supported WebM recording codec.', mimeType: null }
  }
  return { isSupported: true, message: null, mimeType }
}

export function createFlythroughVideoFilename(caseId) {
  const safeCaseId = String(caseId ?? 'case').replace(/[^A-Za-z0-9_-]/g, '-')
  return `crime-scene-${safeCaseId}-flythrough.webm`
}

export function downloadWebm(blob, filename) {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')

  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 0)
}
