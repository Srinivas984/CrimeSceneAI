import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { askScene } from '../../services/api/scene'
import { confidenceBand, isRegistered, measurementBetween, measurementEndpoint, selectObservationGroup } from './sceneMath'
import { ScenePhoto } from './ScenePhoto'
import { SceneHierarchy } from './SceneHierarchy'
import './scene.css'
import { createSceneRecording } from './sceneRecording'
import { createFlythroughVideoFilename, downloadWebm, getFlythroughVideoSupport } from '../workspace/flythroughVideo'

const SceneCanvas = lazy(()=>import('./SceneCanvas').then(m=>({default:m.SceneCanvas})))
const modes = [['forensic','Forensic investigation'],['walk','Walkthrough'],['map','Scene map'],['photos','Original evidence'],['playback','Playback / video']]
const percentage = n => Number.isFinite(n) ? `${(n*100).toFixed(1)}%` : 'Not a model prediction'

function downloadNotes(scene, measurements, annotations, scale) {
  const blob = new Blob([JSON.stringify({case_id:scene.case_id,provenance:scene.provenance,
    measurements,annotations,metres_per_unit:scale,scope:'Investigator session notes; not validated forensic findings'},null,2)],{type:'application/json'})
  const url = URL.createObjectURL(blob), a=document.createElement('a')
  a.href=url; a.download=`scene-${scene.case_id}-session-notes.json`; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000)
}

export function SceneExplorer({ scene }) {
  const synthetic = scene.provenance === 'synthetic_ground_truth'
  const [mode,setMode]=useState('forensic'), [selectedId,setSelectedId]=useState(null)
  const [geometryMode,setGeometryMode]=useState(scene.preferred_geometry??(scene.experimental?'cloud':'surface'))
  const renderScene=useMemo(()=>geometryMode==='cloud'?{...scene,geometry:{...scene.geometry,mesh_url:null,glb_url:null}}:scene,[scene,geometryMode])
  const [layers,setLayers]=useState({Cameras:false}),[isolated,setIsolated]=useState(false),[uncertainty,setUncertainty]=useState(true)
  const [target,setTarget]=useState(scene.cameras[0] ?? null),[resetKey,setResetKey]=useState(0)
  const [status,setStatus]=useState('Preparing scene…'),[retry,setRetry]=useState(0)
  const [photoId,setPhotoId]=useState(scene.images[0]?.id ?? null),[photoOpen,setPhotoOpen]=useState(false)
  const [measuring,setMeasuring]=useState(false),[pending,setPending]=useState(null),[measurements,setMeasurements]=useState([])
  const [measurementKind,setMeasurementKind]=useState('distance')
  const [cameraMode,setCameraMode]=useState('free')
  const [annotations,setAnnotations]=useState([]),[note,setNote]=useState(''),[scale,setScale]=useState(scene.metric_scale)
  const [referenceLength,setReferenceLength]=useState(''),[question,setQuestion]=useState(''),[answer,setAnswer]=useState(null),[asking,setAsking]=useState(false)
  const [cameraPosition,setCameraPosition]=useState(null)
  const [canvas,setCanvas]=useState(null),[playing,setPlaying]=useState(false),[tourReset,setTourReset]=useState(0)
  const [tourProgress,setTourProgress]=useState({index:0,percent:0}),[recording,setRecording]=useState(false),[videoMessage,setVideoMessage]=useState('')
  const recorder=useRef(null)
  const tour=useMemo(()=>{
    const registered=scene.evidence.filter(isRegistered)
    if(registered.length)return registered.map(e=>{
      const camera=scene.cameras.find(c=>c.image_id===e.image_id)
      return {position:camera?.position??e.position.map((v,i)=>v+(i===1?.4:.7)),lookAt:e.position,up:camera?.up,
        label:`${e.label} · ${e.class}`,caption:synthetic?'Synthetic ground-truth reference object':`${percentage(e.confidence)} detection confidence · reconstructed location estimate`}
    })
    return scene.cameras.map(c=>({...c,lookAt:c.position.map((v,i)=>v+c.forward[i]),label:`Camera ${c.id}`,caption:c.name}))
  },[scene,synthetic])
  const videoSupport=getFlythroughVideoSupport(canvas)
  useEffect(()=>()=>recorder.current?.cancel(),[])
  const onCanvas=useCallback(value=>setCanvas(value),[])
  const onTourProgress=useCallback(value=>setTourProgress(value),[])
  const finishTour=useCallback(last=>{
    setPlaying(false);setTarget(last)
    // Wait for the final rendered frame before ending canvas capture.
    requestAnimationFrame(()=>requestAnimationFrame(()=>recorder.current?.stop()))
  },[])
  const exportVideo=()=>{
    if(recorder.current||!tour.length)return
    try{
      recorder.current=createSceneRecording(canvas,{
        onComplete:blob=>{downloadWebm(blob,createFlythroughVideoFilename(scene.case_id));recorder.current=null;setRecording(false);setVideoMessage(`Export complete · ${blob.size.toLocaleString()} bytes`)},
        onError:message=>{recorder.current=null;setRecording(false);setPlaying(false);setVideoMessage(message)},
      })
      setRecording(true);setVideoMessage('Recording WebGL scene and caption layer…');setTourReset(v=>v+1);setPlaying(true)
    }catch(error){setVideoMessage(error.message)}
  }
  const selected=scene.evidence.find(e=>e.id===selectedId)
  const evidence=scene.evidence
  const sourceImage=scene.images.find(i=>i.id===(photoOpen && selected ? selected.image_id : photoId))
  const group=selectObservationGroup(scene.evidence,selected)
  const categories=useMemo(()=>[...new Set(['Weapons','Body observations','Blood evidence','Fingerprints','Footprints','Bullet evidence','Other objects',...scene.evidence.map(e=>e.category)])].sort(),[scene])
  const onStatus=useCallback(value=>setStatus(value),[])
  const onPosition=useCallback(value=>setCameraPosition(value),[])
  const select=useCallback(id=>{
    if(id.startsWith('camera:')) {
      const camera=scene.cameras.find(c=>c.id===id.slice(7))
      if(camera){setTarget(camera);setPhotoId(camera.image_id);setPhotoOpen(true);setSelectedId(null)}
    } else {
      setSelectedId(id);const item=scene.evidence.find(e=>e.id===id)
      if(item?.image_id)setPhotoId(item.image_id)
    }
  },[scene])
  const measure=useCallback(point=>{
    if(!pending){setPending(point);return}
    const endpoint=measurementEndpoint(pending,point,measurementKind,scene.up_axis)
    const m=measurementBetween(pending,endpoint,scale)
    if(m)setMeasurements(items=>[...items,{a:pending,b:endpoint,label:`${measurementKind}: ${m.value.toFixed(3)} ${m.unit}`,status:'ESTIMATED',confidence:null,provenance:'Manually selected geometry points; measurement uncertainty is not calibrated',...m}])
    setPending(null);setMeasuring(false)
  },[pending,scale,measurementKind,scene.up_axis])
  const focus=()=>{
    if(!isRegistered(selected))return
    const p=selected.position, camera=scene.cameras.find(c=>c.image_id===selected.image_id)
    setTarget(camera ?? {position:[p[0]+.5,p[1]+.5,p[2]+.5],lookAt:p})
    setMode('forensic')
  }
  const changeMode=value=>{if(recording)return;setPlaying(false);setMode(value);setTarget(value==='map'?null:scene.cameras[0]??null);setResetKey(k=>k+1)}
  const ask=async event=>{
    event.preventDefault();setAsking(true)
    try{
      setAnswer(await askScene(scene.case_id,question))
    }catch{setAnswer({answer:'Scene assistant could not retrieve a response. Try again.',evidence_ids:[]})}
    finally{setAsking(false)}
  }
  const quality=scene.quality
  return <div className="scene-lab">
    <header className="scene-heading"><div><p className="scene-eyebrow">SCENETRACE / INTERACTIVE LABORATORY</p><h1>{scene.title}</h1><p>{synthetic?'SYNTHETIC GROUND TRUTH · authored geometry':'PHOTOGRAPHIC RECONSTRUCTION · estimated geometry'}</p></div>
      <div className="scene-heading-links"><Link to="/cases">Cases</Link>{!synthetic&&!scene.experimental&&<Link to={`/workspace/${scene.case_id}`}>Workspace & reports</Link>}{synthetic&&scene.imported_case&&<Link to={`/cases/${scene.imported_case.case_id}/scene`}>Open recovered case →</Link>}{scene.calibrated_scene_available&&<Link to="/cases/synthetic-calibrated/scene">Calibrated reconstruction experiment →</Link>}{scene.experimental&&<Link to="/cases/synthetic-lab/scene">Compare authored reference</Link>}</div>
    </header>
    {scene.surface_scene_available&&scene.case_id!=='synthetic-surface'&&<p><Link to="/cases/synthetic-surface/scene">Explore coloured room surface — estimated interpolation</Link></p>}
    {scene.case_id==='synthetic-surface'&&<p>ESTIMATED surface interpolated from recovered points; confidence is uncalibrated. Missing regions are not recovered. The coverage figures below describe the source point cloud, not the interpolated mesh.</p>}
    <div className="scene-metrics" aria-label="Reconstruction quality">
      {[['SOURCE PHOTOS',scene.images.length],['OBSERVATIONS',scene.evidence.length],['3D ESTIMATES',synthetic?'Reference':quality.registered_evidence],['RECOVERED CAMERAS',synthetic?'Reference':scene.cameras.length],['DENSE POINTS',quality.dense_points?.toLocaleString()??'—'],['POSITION ERROR',Number.isFinite(quality.positional_error)?`${quality.positional_error.toFixed(2)} ${quality.positional_error_unit?.startsWith('cm')?'cm':''}`:'Not measured']].map(([label,value])=><div key={label}><span>{label}</span><strong>{value??'Unknown'}</strong></div>)}
    </div>
    {scene.alignment&&<section className="scene-quality" aria-label="Calibration disclosure">
      <h2>ESTIMATED metric frame — synthetic calibration experiment</h2>
      <p>Known synthetic camera intrinsics were used. Camera alignment is not independent evidence-location accuracy. No real-world survey accuracy is claimed.</p>
      {quality.surface_metrics?.two_way&&<table><caption>Two-way surface agreement (full authored surfaces, including unseen surfaces)</caption><thead><tr><th>Tolerance</th><th>Point precision</th><th>Surface completeness</th></tr></thead><tbody>
        {Object.entries(quality.surface_metrics.two_way).map(([t,m])=><tr key={t}><td>{Number(t)*100} cm</td><td>{percentage(m.precision)}</td><td>{percentage(m.completeness)}</td></tr>)}
      </tbody></table>}
      <p>Position-error summary: {quality.positional_error??'Unknown'} {quality.positional_error_unit??''}. Possible false-positive observations remain visible for audit.</p>
    </section>}
    <nav className="scene-modes" aria-label="Scene mode">{modes.map(([key,label])=><button key={key} disabled={recording} className={mode===key?'active':''} aria-pressed={mode===key} onClick={()=>changeMode(key)}>{label}</button>)}</nav>
    <div className="scene-workbench">
      <aside className="scene-evidence"><h2>{synthetic?'Authored reference objects':'Evidence observations'}</h2><p className="scene-help">{synthetic?'T-markers identify Blender source objects. They are not YOLO detections or recovered evidence.':`${new Set(evidence.filter(o=>o.entity_id).map(o=>o.entity_id)).size} linked item group(s); ${evidence.filter(o=>!o.entity_id).length} unlinked observation(s). Shared camera tracks suggest identity; they do not prove it.`}</p>
        {scene.evidence.length===0&&<p className="scene-notice">No confirmed detection observations. Geometry and source photos remain available.</p>}
        <div className="scene-evidence-list">{scene.evidence.map(e=><button key={e.id} className={e.id===selectedId?'selected':''} onClick={()=>select(e.id)} aria-pressed={e.id===selectedId}>
          <span className="scene-evidence-ref">{e.label}</span><strong>{e.class}</strong><small>{synthetic?'Ground-truth object':`${percentage(e.confidence)} · observation`}</small><small className={isRegistered(e)?'registered':'unknown'}>{synthetic?'Synthetic coordinates':isRegistered(e)?'3D registered · estimated':'3D unknown · photo only'}</small>
        </button>)}</div>
        <h2>Layers</h2><div className="scene-layers">{['Environment','Objects',...categories,'Cameras','Measurements','Annotations','Detection boxes'].map(name=><label key={name}><input type="checkbox" checked={layers[name]!==false} onChange={e=>setLayers(l=>({...l,[name]:e.target.checked}))}/>{name}{categories.includes(name)?` (${scene.evidence.filter(e=>e.category===name).length})`:''}</label>)}<label><input type="checkbox" disabled checked={false} readOnly/>Trajectory — UNKNOWN (0 support)</label></div>
        <p className="scene-help">Trajectory: unavailable. No measured trajectory is stored.</p>
        <label className="scene-toggle"><input type="checkbox" checked={uncertainty} onChange={e=>setUncertainty(e.target.checked)}/>Show uncertainty</label>
        <p className="scene-help">HIGH (green): support ≥70%. MEDIUM (amber): ≥40%. LOW (red): below 40%. These are support scores, not calibrated location probabilities. Unknown positions have no 3D marker.</p>
      </aside>
      <main className="scene-main">
        <div style={{display:'grid',gridTemplateColumns:photoOpen&&mode!=='photos'?'repeat(auto-fit, minmax(min(100%, 320px), 1fr))':'1fr',gap:12}}>
        <div className="scene-viewport" aria-label="Interactive 3D scene">
          {mode==='photos'?<ScenePhoto key={sourceImage?.id} image={sourceImage} bbox={selected?.image_id===sourceImage?.id?selected.bbox:null} label={selected?.class} showBox={layers['Detection boxes']!==false}/>:
            <Suspense fallback={<p className="scene-notice">Loading the interactive renderer…</p>}><SceneCanvas key={scene.case_id} scene={renderScene} retry={retry} onStatus={onStatus} onCanvas={onCanvas} mode={mode} cameraMode={cameraMode} layers={layers} selectedId={selectedId} onSelect={select} isolated={isolated} uncertainty={uncertainty} target={target} resetKey={resetKey} measuring={measuring} onMeasure={measure} measurements={measurements} annotations={annotations} onPosition={onPosition} tour={tour} playing={playing} tourReset={tourReset} onTourProgress={onTourProgress} onTourComplete={finishTour}/></Suspense>}
        </div>
        {photoOpen&&mode!=='photos'&&<section className="scene-comparison"><div className="scene-section-title"><h2>Original evidence comparison</h2><button onClick={()=>setPhotoOpen(false)}>Close photo</button></div><ScenePhoto key={sourceImage?.id} image={sourceImage} bbox={selected?.image_id===sourceImage?.id?selected.bbox:null} label={selected?.class} showBox={layers['Detection boxes']!==false}/></section>}
        </div>
        <div className="scene-status" role="status">{status}</div>
        {mode==='playback'&&<div className="scene-toolbar" aria-label="Inspection playback controls">
          <button disabled={recording||!tour.length} onClick={()=>{if(tourProgress.percent===100)setTourReset(v=>v+1);setPlaying(true)}}>Play tour</button>
          <button disabled={recording||!playing} onClick={()=>setPlaying(false)}>Pause tour</button>
          <button disabled={recording||!tour.length} onClick={()=>{setTourReset(v=>v+1);setPlaying(false);setTourProgress({index:0,percent:0})}}>Restart tour</button>
          <button disabled={recording||!tour.length||!videoSupport.isSupported||status.startsWith('Loading')} onClick={exportVideo}>Export as Video</button>
          {recording&&<button onClick={()=>{recorder.current?.cancel();recorder.current=null;setRecording(false);setPlaying(false);setVideoMessage('Recording cancelled; no file downloaded.')}}>Cancel recording</button>}
          <progress aria-label="Tour progress" max="100" value={tourProgress.percent}/><span>{tourProgress.index+1}/{tour.length} · {tourProgress.percent}%</span>
          <p role="status">{videoMessage||(!videoSupport.isSupported?videoSupport.message:'WebM records the scene and captions. Inspection path is not event chronology.')}</p>
        </div>}
        <div className="scene-toolbar">
          <label>Camera controls <select aria-label="Camera controls" disabled={recording} value={cameraMode} onChange={e=>setCameraMode(e.target.value)}>
            <option value="first">First-person</option><option value="third">Third-person orbit pivot</option><option value="free">Free camera</option>
          </select></label>
          <p className="scene-help">First-person: horizontal WASD with mouse look. Third-person: drag to orbit the moving inspection pivot; WASD moves it. Free camera additionally permits Q/E elevation. No investigator body or floor contact is inferred.</p>
          <label>Measurement type <select aria-label="Measurement type" value={measurementKind} onChange={e=>{setMeasurementKind(e.target.value);setPending(null)}}>
            <option value="distance">Object-to-object / two points</option><option value="object-wall">Object-to-wall (select surface)</option>
            <option value="height" disabled={scene.up_axis!=='Y'}>Height (aligned Y axis)</option><option value="room">Room dimension</option><option value="door">Door dimension</option><option value="window">Window dimension</option>
          </select></label>
          {(scene.geometry.mesh_url||scene.geometry.glb_url)&&scene.geometry.point_cloud_url&&<><button disabled={recording} aria-pressed={geometryMode==='cloud'} onClick={()=>setGeometryMode('cloud')}>Recovered point cloud</button><button disabled={recording} aria-pressed={geometryMode==='surface'} onClick={()=>setGeometryMode('surface')}>Estimated surface</button></>}
          <button onClick={()=>{setTarget(scene.cameras[0]??null);setResetKey(v=>v+1)}}>Reset viewpoint</button>
          <button aria-pressed={measuring} onClick={()=>{setMeasuring(v=>!v);setPending(null)}}>{measuring?(pending?'Choose second point':'Choose first point'):'Measure two points'}</button>
          <button disabled={!selected||!isRegistered(selected)} onClick={focus}>Focus evidence</button>
          <button onClick={()=>setRetry(v=>v+1)}>Retry geometry</button>
          <button disabled={!measurements.length&&!annotations.length} onClick={()=>downloadNotes(scene,measurements,annotations,scale)}>Export session notes</button>
        </div>
        <p className="scene-help scene-control-help">Click the scene, then WASD to move left/right/forward/back. In Free camera, Q/E moves down/up. Left-drag rotates 360°; right-drag pans; scroll zooms. Double-click for mouse-look; Esc releases the mouse. Shift moves faster. {mode==='map'?'Map is an X/Z projection; it is not a surveyed floor plan.':'Collision is available on surfaces only; point clouds do not define solid walls.'}</p>
        {cameraPosition&&<p className="scene-coordinate">Camera: {cameraPosition.map(v=>v.toFixed(3)).join(' / ')} · {scene.units}</p>}
        <div className="scene-photo-strip" aria-label="Source photographs">{scene.images.map((image,i)=><button key={image.id} onClick={()=>{setPhotoId(image.id);setPhotoOpen(true);setSelectedId(null)}}>Photo {String(i+1).padStart(2,'0')}</button>)}</div>
        <details className="scene-quality"><summary>Quality & reconstruction limits</summary><ul>{scene.warnings.map((w,i)=><li key={i}>{w}</li>)}</ul><p>Coverage: {quality.scene_coverage??'not measured'}. Segmentation and physical object dimensions are unavailable unless explicitly recorded. No invented environment objects are added to recovered cases.</p></details>
        <SceneHierarchy graph={scene.scene_graph} onSelect={select}/>
      </main>
      <aside className="scene-inspector">
        <h2>Investigation panel</h2>
        {selected?<><p className="scene-eyebrow">{selected.label} / {selected.status}</p><h3>{selected.class}</h3><dl>
          <dt>Classification confidence</dt><dd>{percentage(selected.confidence)}</dd><dt>Category</dt><dd>{selected.category}</dd>
          <dt>Coordinate provenance</dt><dd>{synthetic?'Synthetic ground truth':isRegistered(selected)?'3D registered · estimated':'Image-plane fallback'}</dd>
          <dt>XYZ position</dt><dd>{selected.position?selected.position.map(v=>v.toFixed(4)).join(' / '):'Unknown'}</dd>
          <dt>Geometry support</dt><dd>{synthetic?'Authored coordinates; not measured reconstruction confidence':isRegistered(selected)?percentage(selected.coordinate_confidence):'Unavailable'}</dd>
          <dt>Support band</dt><dd>{synthetic?'Reference only':confidenceBand(selected.coordinate_confidence)}</dd>
          <dt>Bounding box (source pixels)</dt><dd>{selected.bbox?.join(' / ')??'Unknown'}</dd>
          <dt>Position uncertainty</dt><dd>{Number.isFinite(selected.uncertainty_metres)?`${selected.uncertainty_metres.toFixed(4)} m — heuristic, not a calibrated confidence interval`:'Unknown; not calibrated'} {selected.uncertainty_note}</dd>
          {selected.low_confidence&&<><dt>Detection triage</dt><dd>Low-confidence observation; not confirmed evidence</dd></>}
          {selected.registration_support!==undefined&&<><dt>Registration support</dt><dd>{selected.registration_support} reconstructed feature observation(s)</dd></>}
          {selected.source_case_id&&<><dt>Source case</dt><dd className="scene-id">{selected.source_case_id}</dd></>}
          <dt>Evidence ID</dt><dd className="scene-id">{selected.id}</dd><dt>Physical identity</dt><dd>{synthetic?`Authored object; ${selected.observations?.length??0} projected image boxes (visibility not certified)`:selected.entity_id?`${new Set(group.map(o=>o.image_id)).size} linked supporting source image(s)`:'Unlinked observation; object count unknown'}</dd>
          <dt>Dimensions / segmentation</dt><dd>Not measured / not available</dd></dl>
          <h4>Recorded relationships</h4>
          {(scene.relationships??[]).filter(r=>r.source===selected.node_id||r.target===selected.node_id).map(r=><p key={r.id} className="scene-help">{r.type} · {percentage(r.confidence)} · {r.coordinate_frame}. Reference: {r.id}</p>)}
          {!(scene.relationships??[]).some(r=>r.source===selected.node_id||r.target===selected.node_id)&&<p className="scene-help">No persisted relationships for this observation.</p>}
          <p className="scene-help">Image-plane relationships are not world-space directions or event chronology.</p>
          <button disabled={!selected.image_id} onClick={()=>{setPhotoId(selected.image_id);setPhotoOpen(true)}}>View original evidence</button>
          <button disabled={!selected.image_id} onClick={()=>{setPhotoId(selected.image_id);setPhotoOpen(true);changeMode('photos')}}>View detection</button>
          {!selected.image_id&&<p className="scene-help">No detection-linked source photo. Use a camera/photo button to inspect the available images.</p>}
          <button disabled={!isRegistered(selected)} onClick={()=>{setPending(selected.position);setMeasuring(true)}}>Measure from evidence</button>
          <button aria-pressed={isolated} onClick={()=>setIsolated(v=>!v)}>{isolated?'Return to scene':'Isolate marker'}</button>
          <p className="scene-help">Isolates the evidence marker; an independently segmented object mesh is not available.</p>
          <label>Investigator annotation<textarea value={note} maxLength={200} onChange={e=>setNote(e.target.value)} placeholder="Your observation (session only)"/></label>
          <button disabled={!note.trim()||!isRegistered(selected)} onClick={()=>{setAnnotations(a=>[...a,{text:note.trim(),position:selected.position,evidence_id:selected.id,source:'investigator-authored session note'}]);setNote('')}}>Add annotation</button>
        </>:<p className="scene-notice">Select an evidence marker or an observation from the list to inspect its provenance.</p>}
        <h2>Registered viewpoints</h2><div className="scene-camera-list">{scene.cameras.map(c=><button key={c.id} onClick={()=>select(`camera:${c.id}`)}>Camera {c.id} · {c.name}</button>)}</div>
        <h2>Measurements</h2><p className="scene-help">Euclidean point spacing; no claim of cause or event sequence.</p>
        {measurements.map((m,i)=><p key={i}>{i+1}. {m.label}</p>)}
        {!synthetic&&measurements.length>0&&<><label>Known reference length (metres)<input type="number" min="0.001" step="any" value={referenceLength} onChange={e=>setReferenceLength(e.target.value)}/></label><button disabled={!(Number(referenceLength)>0)} onClick={()=>{const m=measurements[measurements.length-1],units=measurementBetween(m.a,m.b);if(units?.value>0)setScale(Number(referenceLength)/units.value)}}>Use last pair as scale reference</button><p className="scene-help">User-supplied session calibration applies to subsequent measurements. It is not independently verified.</p></>}
        <h2>Scene retrieval assistant</h2><p className="scene-help">Answers from recorded metadata only.</p><form onSubmit={ask}><input aria-label="Scene question" value={question} maxLength={500} onChange={e=>setQuestion(e.target.value)} placeholder="What weapons were detected?"/><button disabled={!question.trim()||asking}>{asking?'Retrieving…':'Ask scene'}</button></form>
        {answer&&<div className="scene-answer" role="status"><p>{answer.answer}</p>{answer.evidence_ids?.map(id=><button key={id} onClick={()=>select(id)}>Inspect {scene.evidence.find(e=>e.id===id)?.label??'observation'}</button>)}</div>}
      </aside>
    </div>
  </div>
}
