import { useEffect, useState } from 'react'
import { apiClient } from '../../services/api/client'

export function ScenePhoto({ image, bbox, label, showBox = true }) {
  const [state, setState] = useState({url:null,error:null})
  const [size,setSize] = useState(null)
  useEffect(() => {
    const controller = new AbortController()
    let active = true, url
    setState({url:null,error:null}); setSize(null)
    if (!image?.url?.startsWith('/api/')) return undefined
    apiClient.get(image.url,{signal:controller.signal,responseType:'blob'}).then(({data})=>{
      if (!active) return
      url = URL.createObjectURL(data); setState({url,error:null})
    }).catch(error=>{if(active) setState({url:null,error:error.message})})
    return ()=>{active=false;controller.abort();if(url)URL.revokeObjectURL(url)}
  },[image?.url])
  if (!image) return <p className="scene-notice">No source photograph is linked to this observation.</p>
  if (state.error) return <p role="alert">Source photograph unavailable: {state.error}</p>
  return <figure className="scene-photo">
    <div className="scene-photo-frame">{state.url ? <div className="scene-photo-bitmap">
      <img src={state.url} alt={`Original evidence: ${image.file_name}`} onLoad={e=>setSize([e.currentTarget.naturalWidth,e.currentTarget.naturalHeight])} />
      {showBox && size && Array.isArray(bbox) && bbox.length===4 && bbox.every(Number.isFinite) && <svg aria-label={`Detection extent: ${label}`} viewBox={`0 0 ${size[0]} ${size[1]}`}>
        <rect x={bbox[0]} y={bbox[1]} width={bbox[2]-bbox[0]} height={bbox[3]-bbox[1]} stroke="#f6bd6d" strokeWidth={size[0]/300} fill="#f6bd6d15" />
        <text x={bbox[0]} y={Math.max(22,bbox[1]-8)} fill="#fff4d4" fontSize={size[0]/35}>{label}</text>
      </svg>}
    </div> : <p>Loading authenticated photograph…</p>}</div>
    <figcaption>{image.file_name} · original source image</figcaption>
  </figure>
}
