import { getFlythroughVideoSupport } from '../workspace/flythroughVideo'

// Records only the WebGL surface. The same render pass includes the caption sprite.
export function createSceneRecording(canvas, { onComplete, onError, Recorder = globalThis.MediaRecorder }) {
  const support = getFlythroughVideoSupport(canvas, Recorder)
  if (!support.isSupported) throw new Error(support.message)
  const stream = canvas.captureStream(30)
  let recorder, cancelled = false, finished = false
  const chunks = []
  const cleanup = () => stream.getTracks().forEach(track => track.stop())
  try { recorder = new Recorder(stream, { mimeType: support.mimeType, videoBitsPerSecond: 6_000_000 }) }
  catch (error) { cleanup(); throw error }
  recorder.ondataavailable = event => { if (event.data?.size) chunks.push(event.data) }
  recorder.onerror = event => {
    if (finished) return
    cancelled = true; finished = true; cleanup()
    onError(event.error?.message ?? 'Browser recording failed')
  }
  recorder.onstop = () => {
    cleanup()
    if (cancelled || finished) return
    finished = true
    const blob = new Blob(chunks, { type: support.mimeType })
    if (!blob.size) onError('The browser produced an empty recording')
    else onComplete(blob)
  }
  try { recorder.start(250) } catch (error) { cleanup(); throw error }
  return {
    stop: () => { if (recorder.state !== 'inactive') recorder.stop() },
    cancel: () => { cancelled = true; if (recorder.state !== 'inactive') recorder.stop(); cleanup() },
  }
}
