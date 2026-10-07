import { lazy, Suspense, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getScene } from '../services/api/scene'

const SceneExplorer=lazy(()=>import('../features/scene/SceneExplorer').then(m=>({default:m.SceneExplorer})))

export function ScenePage(){
  const {caseId}=useParams()
  const [state,setState]=useState({scene:null,error:null})
  const [attempt,setAttempt]=useState(0)
  useEffect(()=>{
    const controller=new AbortController();let active=true
    setState(previous=>previous.scene?.case_id===caseId?previous:{scene:null,error:null})
    getScene(caseId,controller.signal).then(scene=>{if(active)setState({scene,error:null})}).catch(error=>{
      if(active)setState({scene:null,error:error.response?.data?.detail??error.message})
    })
    return()=>{active=false;controller.abort()}
  },[caseId,attempt])
  useEffect(()=>{
    if(!['QUEUED','STARTING','RUNNING'].includes(state.scene?.processing?.status))return undefined
    const timer=setTimeout(()=>setAttempt(a=>a+1),5000)
    return()=>clearTimeout(timer)
  },[state.scene])
  if(state.error)return <div className="p-10"><p role="alert">Scene unavailable: {state.error}</p><button onClick={()=>setAttempt(a=>a+1)}>Retry</button> · <Link to="/cases">Back to cases</Link></div>
  if(!state.scene)return <p className="p-10" role="status">Loading case evidence, recovered cameras and geometry…</p>
  return <>{state.scene.available_views?.length>0&&<section className="mx-6 mt-5 border border-system bg-panel p-5" aria-label="Available room reconstructions"><h2 className="text-xl text-ink">Explore this room in 3D</h2><div className="mt-4 grid gap-4 md:grid-cols-2">{state.scene.available_views.map(view=><div key={view.path}><Link className="inline-block border border-system px-5 py-3 text-ink" to={view.path}>{view.label}</Link><p className="mt-2 text-sm text-muted">{view.description}</p></div>)}</div></section>}<div className="px-6 pt-4 text-sm text-muted">{state.scene.processing&&<span>Processing: {state.scene.processing.stage} · {state.scene.processing.progress}% · {state.scene.processing.status} · </span>}<button onClick={()=>setAttempt(a=>a+1)}>Refresh scene data</button></div><Suspense fallback={<p className="p-10">Loading scene interface…</p>}><SceneExplorer key={caseId} scene={state.scene}/></Suspense></>
}
