import { Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { OrbitControls as OrbitControlsImpl } from 'three/examples/jsm/controls/OrbitControls'
import { BufferGeometry, Float32BufferAttribute } from 'three'
import { Button } from '../../components/common/Button'

function SparseControls({ radius, resetSignal }) {
  const controlsRef = useRef(null)
  const { camera, gl } = useThree()
  useEffect(() => {
    const controls = new OrbitControlsImpl(camera, gl.domElement)
    controls.enableDamping = true
    controlsRef.current = controls
    return () => controls.dispose()
  }, [camera, gl])
  useEffect(() => {
    const distance = Math.max(radius * 1.8, 3)
    camera.position.set(distance, distance, distance)
    camera.near = Math.max(radius / 1000, 0.01)
    camera.far = Math.max(radius * 100, 100)
    camera.updateProjectionMatrix()
    controlsRef.current?.target.set(0, 0, 0)
    controlsRef.current?.update()
  }, [camera, radius, resetSignal])
  useFrame(() => controlsRef.current?.update())
  return null
}

function SparseScene({ points, onCount, resetSignal }) {
  const { geometry, radius } = useMemo(() => {
    const value = new BufferGeometry()
    value.setAttribute('position', new Float32BufferAttribute(points.flat(), 3))
    value.computeBoundingBox()
    value.center()
    value.computeBoundingSphere()
    return { geometry: value, radius: Math.max(value.boundingSphere?.radius ?? 1, 1) }
  }, [points])
  useEffect(() => { onCount(points.length) }, [onCount, points.length])
  useEffect(() => () => geometry.dispose(), [geometry])
  return <><ambientLight intensity={1.1} /><gridHelper args={[radius * 4, 24, '#3a4954', '#20272d']} /><axesHelper args={[radius * 1.5]} /><SparseControls radius={radius} resetSignal={resetSignal} /><points geometry={geometry}><pointsMaterial color="#c98a3b" size={Math.max(radius / 160, 0.01)} sizeAttenuation /></points></>
}

export function SparseCloudViewer({ points }) {
  const [resetSignal, setResetSignal] = useState(0)
  const [pointCount, setPointCount] = useState(0)
  if (!points?.length) return <div className="p-8 text-sm text-muted">No sparse coordinates are available for this case.</div>
  return <div className="flex min-h-[420px] flex-col bg-[#13181c]"><div className="flex items-center justify-between border-b border-line px-4 py-3"><span className="technical-label text-system">Sparse COLMAP binary coordinates</span><div className="flex items-center gap-3"><span className="technical-label text-muted">{pointCount.toLocaleString()} points</span><Button className="px-3 py-1.5 text-xs" variant="secondary" onClick={() => setResetSignal((value) => value + 1)}>Reset camera</Button></div></div><div className="min-h-[360px] flex-1"><Suspense fallback={null}><Canvas camera={{ position: [4, 4, 4], fov: 45 }} dpr={[1, 1.5]}><color attach="background" args={['#13181c']} /><SparseScene points={points} onCount={setPointCount} resetSignal={resetSignal} /></Canvas></Suspense></div></div>
}
