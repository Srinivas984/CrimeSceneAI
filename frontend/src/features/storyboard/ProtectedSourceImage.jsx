import { useEffect, useState } from 'react'
import { fetchProtectedSourceImage } from '../../services/api/assets'

export function ProtectedSourceImage({ alt, caseId, className = '', imageId, onLoad }) {
  const [state, setState] = useState({ error: null, url: null })

  useEffect(() => {
    if (!caseId || !imageId) {
      setState({ error: 'Source photograph is unavailable.', url: null })
      return undefined
    }

    const controller = new AbortController()
    let objectUrl = null
    let active = true

    fetchProtectedSourceImage(caseId, imageId, controller.signal)
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob)
        if (active) setState({ error: null, url: objectUrl })
      })
      .catch((error) => {
        if (!active || error.name === 'CanceledError' || error.name === 'AbortError') return
        setState({ error: error.response?.data?.detail ?? 'Protected source photograph could not be loaded.', url: null })
      })

    return () => {
      active = false
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [caseId, imageId])

  if (state.error) return <div className="flex min-h-48 items-center justify-center border border-dashed border-line bg-[#13181c] p-5 text-center text-xs leading-5 text-muted">{state.error}</div>
  if (!state.url) return <div className="flex min-h-48 items-center justify-center border border-line bg-[#13181c] p-5 text-xs text-muted">Loading protected source photograph…</div>

  return <img alt={alt} className={className} onLoad={onLoad} src={state.url} />
}
