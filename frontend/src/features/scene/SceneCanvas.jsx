import { Component, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Box3, BufferGeometry, CanvasTexture, DoubleSide, Float32BufferAttribute, Matrix4, MeshBasicMaterial, Raycaster, Vector3 } from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { PointerLockControls } from 'three/examples/jsm/controls/PointerLockControls.js'
import { PLYLoader } from 'three/examples/jsm/loaders/PLYLoader.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { getSceneAsset } from '../../services/api/scene'
import { cameraFieldOfView, confidenceColor, filterEvidence } from './sceneMath'
import { surfaceBlocksMovement, updateOrbitNavigation } from './sceneNavigation'

function disposeAsset(asset) {
  if (asset?.geometry) asset.geometry.dispose()
  asset?.object?.traverse(o => {
    o.geometry?.dispose()
    for (const m of Array.isArray(o.material) ? o.material : o.material ? [o.material] : []) {
      for (const value of Object.values(m)) if (value?.isTexture) value.dispose()
      m.dispose()
    }
  })
}

function reduceCloud(geometry, cap = 250_000) {
  const position = geometry.getAttribute('position'), color = geometry.getAttribute('color')
  if (!position) throw new Error('The PLY has no positions.')
  if (position.count <= cap) return geometry
  const result = new BufferGeometry(), stride = Math.ceil(position.count / cap), points = [], colors = []
  for (let i = 0; i < position.count; i += stride) {
    points.push(position.getX(i), position.getY(i), position.getZ(i))
    if (color) colors.push(color.getX(i), color.getY(i), color.getZ(i))
  }
  result.setAttribute('position', new Float32BufferAttribute(points, 3))
  if (color) result.setAttribute('color', new Float32BufferAttribute(colors, 3))
  geometry.dispose()
  return result
}

function useSceneGeometry(scene, retry, onStatus) {
  const [asset, setAsset] = useState(null)
  const { glb_url: glbUrl, mesh_url: meshUrl, point_cloud_url: cloudUrl } = scene.geometry
  const transform = scene.geometry.transform
  useEffect(() => {
    const controller = new AbortController()
    let alive = true, loaded = null
    setAsset(null)
    const url = glbUrl || meshUrl || cloudUrl
    if (!url) { onStatus('No dense geometry. Displaying available sparse observations.'); return undefined }
    onStatus('Loading protected scene geometry…')
    getSceneAsset(url, controller.signal).then(async bytes => {
      if (glbUrl) {
        const gltf = await new GLTFLoader().parseAsync(bytes, '')
        if (scene.provenance === 'photographic_reconstruction') {
          // Photographs already contain scene illumination. Additional lights
          // wash out recovered texture detail and do not recover missing geometry.
          gltf.scene.traverse(object => {
            if (!object.isMesh) return
            const convert = material => {
              const display = new MeshBasicMaterial({ map: material.map, color: material.color,
                vertexColors: material.vertexColors, side: DoubleSide })
              material.dispose()
              return display
            }
            object.material = Array.isArray(object.material) ? object.material.map(convert) : convert(object.material)
          })
        }
        loaded = { object: gltf.scene }
      } else {
        let geometry = new PLYLoader().parse(bytes)
        if (transform) {
          const r = transform.rotation, t = transform.translation, s = transform.scale
          geometry.applyMatrix4(new Matrix4().set(s*r[0][0],s*r[0][1],s*r[0][2],t[0],s*r[1][0],s*r[1][1],s*r[1][2],t[1],s*r[2][0],s*r[2][1],s*r[2][2],t[2],0,0,0,1))
        }
        const isMesh = Boolean(meshUrl && geometry.index?.count)
        if (!isMesh) geometry = reduceCloud(geometry)
        else geometry.computeVertexNormals()
        geometry.computeBoundingBox()
        loaded = { geometry, isMesh }
      }
      if (!alive) { disposeAsset(loaded); return }
      setAsset(loaded)
      onStatus(loaded.object ? (scene.provenance === 'synthetic_ground_truth' ? 'Synthetic ground-truth geometry loaded' : 'Estimated photo-textured reconstruction loaded') : `${loaded.isMesh ? 'Estimated surface' : 'Point cloud'} · ${loaded.geometry.getAttribute('position').count.toLocaleString()} rendered vertices`)
    }).catch(error => { if (alive) onStatus(`Geometry unavailable: ${error.message}. Sparse preview remains available; retry below.`) })
    return () => { alive = false; controller.abort(); disposeAsset(loaded) }
  }, [glbUrl, meshUrl, cloudUrl, retry, onStatus, transform, scene.provenance])
  return asset
}

function Label({ text, position, color = '#e6c08a', scale = 1 }) {
  const texture = useMemo(() => {
    const canvas = document.createElement('canvas')
    canvas.width = 512; canvas.height = 80
    const context = canvas.getContext('2d')
    context.fillStyle = '#101b24e8'; context.fillRect(0, 0, 512, 80)
    context.fillStyle = color; context.font = '26px monospace'; context.fillText(text.slice(0, 32), 14, 50)
    return new CanvasTexture(canvas)
  }, [color, text])
  useEffect(() => () => texture.dispose(), [texture])
  return <sprite position={position} scale={[scale, scale * .156, 1]} renderOrder={5}>
    <spriteMaterial map={texture} depthTest={false} transparent />
  </sprite>
}

function Segment({ a, b, color = '#e1b966' }) {
  const geometry = useMemo(() => new BufferGeometry().setFromPoints([new Vector3(...a), new Vector3(...b)]), [a, b])
  useEffect(() => () => geometry.dispose(), [geometry])
  return <line geometry={geometry}><lineBasicMaterial color={color} depthTest={false} /></line>
}

function Navigation({ mode, cameraMode, target, bounds, surfaceRef, resetKey, onPosition, playing, metricUp }) {
  const { camera, gl } = useThree()
  const controls = useRef(), pointer = useRef(), keys = useRef(new Set()), last = useRef(0)
  const ray = useMemo(() => new Raycaster(), [])
  const velocity = useRef(new Vector3())
  const center = useMemo(() => bounds.getCenter(new Vector3()), [bounds])
  const radius = Math.max(bounds.getSize(new Vector3()).length()/2, 1)
  useEffect(() => {
    const orbit = new OrbitControls(camera, gl.domElement)
    orbit.enableDamping = true; orbit.enablePan = true; orbit.target.copy(center)
    const walk = new PointerLockControls(camera, gl.domElement)
    controls.current = orbit; pointer.current = walk
    const canvas = gl.domElement
    const previousTabIndex = canvas.getAttribute('tabindex')
    canvas.tabIndex = 0
    const focus = () => canvas.focus({ preventScroll: true })
    const onKey = e => {
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName) || e.target.isContentEditable) return
      if (e.code === 'Escape') { walk.unlock(); keys.current.clear(); return }
      if (!walk.isLocked && document.activeElement !== canvas) return
      if (['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE'].includes(e.code)) e.preventDefault()
      if (e.type === 'keydown') keys.current.add(e.code); else keys.current.delete(e.code)
    }
    const clear = () => keys.current.clear()
    const release = () => {
      // Resume orbit at the direction chosen with mouse-look, not its old pivot.
      camera.getWorldDirection(velocity.current)
      orbit.target.copy(camera.position).add(velocity.current)
      velocity.current.set(0,0,0)
      clear()
    }
    const lock = () => { if (cameraMode !== 'third' && (mode === 'walk' || mode === 'forensic')) walk.lock() }
    window.addEventListener('keydown', onKey); window.addEventListener('keyup', onKey); window.addEventListener('blur', clear)
    canvas.addEventListener('pointerdown', focus); canvas.addEventListener('blur', clear)
    walk.addEventListener('unlock', release)
    gl.domElement.addEventListener('dblclick', lock)
    return () => {
      walk.removeEventListener('unlock', release)
      walk.unlock(); walk.dispose(); orbit.dispose(); clear()
      canvas.removeEventListener('pointerdown', focus); canvas.removeEventListener('blur', clear)
      if (previousTabIndex === null) canvas.removeAttribute('tabindex'); else canvas.setAttribute('tabindex', previousTabIndex)
      gl.domElement.removeEventListener('dblclick', lock)
      window.removeEventListener('keydown', onKey); window.removeEventListener('keyup', onKey); window.removeEventListener('blur', clear)
    }
  }, [camera, gl, center, mode, cameraMode])
  useEffect(() => {
    if (target?.position) {
      camera.position.fromArray(target.position)
      camera.up.fromArray(target.up ?? [0,1,0])
      const aim = target.lookAt ? new Vector3(...target.lookAt) : new Vector3(...target.position).add(new Vector3(...(target.forward ?? [0,0,-1])))
      camera.lookAt(aim); controls.current?.target.copy(aim)
      camera.fov = cameraFieldOfView(target.intrinsics)
    } else if (mode === 'map') {
      camera.position.copy(center).add(new Vector3(0,radius*2.5,0))
      camera.up.set(0,0,-1); camera.lookAt(center); controls.current?.target.copy(center)
      camera.fov = 50
    } else {
      camera.position.copy(center).add(new Vector3(radius*.8,radius*.65,radius))
      camera.up.set(0,1,0); camera.lookAt(center); controls.current?.target.copy(center); camera.fov = 55
    }
    camera.near = Math.max(radius/10000,.002); camera.far = radius*50; camera.updateProjectionMatrix()
    if (controls.current) controls.current.enableRotate = mode !== 'map'
  }, [camera, center, mode, radius, resetKey, target, cameraMode])
  useFrame((state, delta) => {
    const walk = pointer.current
    updateOrbitNavigation(controls.current, walk?.isLocked, playing)
    const thirdPerson = cameraMode === 'third' && ['walk','forensic'].includes(mode)
    const focusedNavigation = document.activeElement === gl.domElement && ['walk','forensic'].includes(mode)
    if ((walk?.isLocked || focusedNavigation) && !playing) {
      const direction = new Vector3()
      camera.getWorldDirection(direction)
      const navigationUp=metricUp ? new Vector3(0,1,0) : camera.up
      direction.addScaledVector(navigationUp, -direction.dot(navigationUp)).normalize()
      const right = new Vector3().crossVectors(direction,navigationUp).normalize()
      const movement = new Vector3()
      if (keys.current.has('KeyW')) movement.add(direction)
      if (keys.current.has('KeyS')) movement.sub(direction)
      if (keys.current.has('KeyD')) movement.add(right)
      if (keys.current.has('KeyA')) movement.sub(right)
      if (cameraMode === 'free' && keys.current.has('KeyE')) movement.add(navigationUp)
      if (cameraMode === 'free' && keys.current.has('KeyQ')) movement.sub(navigationUp)
      const dt = Math.min(delta, .05)
      const desired = movement.normalize().multiplyScalar(radius*.25*(keys.current.has('ShiftLeft')?2.5:1))
      velocity.current.lerp(desired, 1-Math.exp(-12*dt))
      if (velocity.current.lengthSq() > .000001) {
        const step = velocity.current.length()*dt
        movement.copy(velocity.current).normalize()
        const hit = surfaceBlocksMovement(surfaceRef.current, ray,
          thirdPerson ? controls.current.target : camera.position, movement, step, radius*.015)
        if (!hit) {
          camera.position.addScaledVector(movement,step)
          if (!walk?.isLocked) controls.current.target.addScaledVector(movement,step)
        }
        else velocity.current.set(0,0,0)
      }
    } else velocity.current.set(0,0,0)
    if (state.clock.elapsedTime-last.current > .25) { last.current=state.clock.elapsedTime; onPosition(camera.position.toArray()) }
  })
  return null
}

function CameraTour({ tour, playing, tourReset, onTourProgress, onTourComplete }) {
  const { camera } = useThree()
  const elapsed = useRef(0), complete = useRef(false), last = useRef(-1), sprite = useRef()
  const canvas = useMemo(() => { const c=document.createElement('canvas'); c.width=1024; c.height=160; return c },[])
  const texture = useMemo(()=>new CanvasTexture(canvas),[canvas])
  useEffect(()=>()=>texture.dispose(),[texture])
  useEffect(()=>{elapsed.current=0;complete.current=false;last.current=-1},[tourReset,tour])
  useFrame((_state,delta)=>{
    if(!tour.length)return
    if(playing&&!complete.current)elapsed.current=Math.min(elapsed.current+delta,tour.length*3)
    const i=Math.min(Math.floor(elapsed.current/3),tour.length-1),percent=Math.round(elapsed.current/(tour.length*3)*100)
    const current=tour[i],previous=tour[Math.max(0,i-1)]
    if(playing&&!complete.current){
      const t=Math.min((elapsed.current-i*3)/3,1),ease=t*t*(3-2*t)
      camera.position.fromArray(previous.position).lerp(new Vector3(...current.position),ease)
      const aim=new Vector3(...previous.lookAt).lerp(new Vector3(...current.lookAt),ease)
      camera.up.fromArray(current.up??[0,1,0]);camera.lookAt(aim)
      if(elapsed.current>=tour.length*3){complete.current=true;onTourComplete(current)}
    }
    if(last.current!==percent){
      last.current=percent
      const ctx=canvas.getContext('2d')
      ctx.fillStyle='#101b24ee';ctx.fillRect(0,0,1024,160)
      ctx.fillStyle='#79c7b6';ctx.font='22px monospace';ctx.fillText(`INSPECTION TOUR · ${i+1}/${tour.length} · ${percent}%`,20,33)
      ctx.fillStyle='#ffffff';ctx.font='25px sans-serif';ctx.fillText(current.label.slice(0,70),20,73)
      ctx.fillStyle='#bed0d9';ctx.font='19px sans-serif';ctx.fillText(current.caption.slice(0,98),20,108)
      ctx.fillStyle='#d9b87c';ctx.fillText('Spatial inspection path · no event chronology claimed',20,141)
      texture.needsUpdate=true;onTourProgress({index:i,percent})
    }
    if(sprite.current){
      const distance=Math.max(camera.near*4,.5)
      const width=2*distance*Math.tan(camera.fov*Math.PI/360)*Math.min(camera.aspect*.9,1.4)
      const offset=new Vector3(0,-distance*Math.tan(camera.fov*Math.PI/360)*.66,-distance).applyQuaternion(camera.quaternion)
      sprite.current.position.copy(camera.position).add(offset)
      sprite.current.scale.set(width,width*160/1024,1)
    }
  })
  return tour.length?<sprite ref={sprite} renderOrder={100}><spriteMaterial map={texture} transparent depthTest={false} depthWrite={false}/></sprite>:null
}

function World({ scene, asset, mode, cameraMode, layers, selectedId, onSelect, isolated, uncertainty, target, resetKey, onMeasure, measuring, measurements, annotations, onPosition, tour, playing, tourReset, onTourProgress, onTourComplete }) {
  const surfaceRef = useRef()
  const preview = useMemo(() => new BufferGeometry().setFromPoints((scene.geometry.preview ?? []).map(p => new Vector3(...p))), [scene])
  useEffect(() => () => preview.dispose(), [preview])
  const bounds = useMemo(() => {
    if (asset?.object) return new Box3().setFromObject(asset.object)
    if (asset?.geometry?.boundingBox) return asset.geometry.boundingBox.clone()
    const points = [...(scene.geometry.preview ?? []), ...scene.cameras.map(c => c.position)]
    return points.length ? new Box3().setFromPoints(points.map(p => new Vector3(...p))) : new Box3(new Vector3(-1,-1,-1), new Vector3(1,1,1))
  }, [asset, scene])
  const radius = Math.max(bounds.getSize(new Vector3()).length()/2,1)
  const evidence = filterEvidence(scene.evidence,layers,isolated && selectedId ? [selectedId] : null)
  const markerSize = radius/100
  const geometryClick = event => { if (measuring) { event.stopPropagation(); onMeasure(event.point.toArray()) } }
  return <>
    <color attach="background" args={['#0e151c']} /><ambientLight intensity={1.5} /><directionalLight position={[3,8,5]} intensity={2} />
    <Navigation mode={mode} cameraMode={cameraMode} target={target} bounds={bounds} surfaceRef={surfaceRef} resetKey={resetKey} onPosition={onPosition} playing={playing} metricUp={scene.up_axis==='Y'} />
    {mode==='playback'&&<CameraTour tour={tour} playing={playing} tourReset={tourReset} onTourProgress={onTourProgress} onTourComplete={onTourComplete}/>}
    <group ref={surfaceRef} visible={layers.Environment !== false} onClick={measuring ? geometryClick : undefined}>
      {asset?.object ? <primitive object={asset.object} /> : asset?.isMesh ?
        <mesh geometry={asset.geometry}><meshStandardMaterial vertexColors={Boolean(asset.geometry.getAttribute('color'))} color={asset.geometry.getAttribute('color')?'#ffffff':'#84949d'} side={DoubleSide} roughness={.95} transparent opacity={isolated?.valueOf()? .24 : 1} /></mesh> :
        <points geometry={asset?.geometry ?? preview} frustumCulled><pointsMaterial vertexColors={Boolean(asset?.geometry?.getAttribute('color'))} color={asset?.geometry?.getAttribute('color')?'#ffffff':'#8cacbc'} size={2.2} sizeAttenuation={false} transparent opacity={isolated ? .25 : 1} /></points>}
    </group>
    {evidence.map(item => <group key={item.id}>
      <mesh position={item.position} onClick={e => { e.stopPropagation(); onSelect(item.id); if (measuring) onMeasure(item.position) }}>
        <sphereGeometry args={[markerSize*(selectedId===item.id?1.7:1),16,12]} />
        <meshBasicMaterial color={selectedId===item.id?'#ffffff':uncertainty?confidenceColor(item.coordinate_confidence):'#66c8b5'} transparent opacity={selectedId && selectedId!==item.id ? .3 : 1} depthTest={false} />
      </mesh>
      {uncertainty && selectedId===item.id && Number.isFinite(item.uncertainty_metres) && item.uncertainty_metres>0 && scene.metric_scale>0 && <mesh position={item.position}>
        <sphereGeometry args={[item.uncertainty_metres/scene.metric_scale,24,16]} />
        <meshBasicMaterial color={confidenceColor(item.coordinate_confidence)} wireframe transparent opacity={.35} depthWrite={false}/>
      </mesh>}
      <Label text={`${item.label} · ${item.class}`} position={[item.position[0],item.position[1]+markerSize*3,item.position[2]]} scale={radius*.16} />
    </group>)}
    {layers.Cameras !== false && scene.cameras.map(c => <group key={c.id}>
      <mesh position={c.position} onClick={e => { e.stopPropagation(); onSelect(`camera:${c.id}`) }}><boxGeometry args={[markerSize*1.5,markerSize,markerSize*2]} /><meshBasicMaterial color="#699cc4" /></mesh>
      <Segment a={c.position} b={c.position.map((v,i)=>v+c.forward[i]*radius*.06)} color="#699cc4" />
      <Label text={`CAM ${c.id}`} position={[c.position[0],c.position[1]+markerSize*2,c.position[2]]} scale={radius*.12} color="#8ab5dc" />
    </group>)}
    {layers.Measurements !== false && measurements.map((m,i) => <group key={i}><Segment a={m.a} b={m.b} /><Label text={m.label} position={m.a.map((v,j)=>(v+m.b[j])/2)} scale={radius*.25} /></group>)}
    {layers.Annotations !== false && annotations.map((n,i)=><Label key={i} text={n.text} position={n.position} scale={radius*.22} />)}
  </>
}

class WebGLErrorBoundary extends Component {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() { return this.state.failed ? <p role="alert" className="p-8">WebGL could not initialize. Original photographs remain available. Enable hardware acceleration and reload.</p> : this.props.children }
}

export function SceneCanvas({ scene, retry, onStatus, onCanvas, ...props }) {
  const asset = useSceneGeometry(scene,retry,onStatus)
  return <WebGLErrorBoundary><Canvas onCreated={({gl})=>onCanvas?.(gl.domElement)} style={{height:'100%',minHeight:600}} dpr={[1,1.5]} camera={{position:[4,3,4],fov:55}}>
    <World scene={scene} asset={asset} {...props} />
  </Canvas></WebGLErrorBoundary>
}
