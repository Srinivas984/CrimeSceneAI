import { Component, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useLoader, useThree } from '@react-three/fiber'
import { OrbitControls as OrbitControlsImpl } from 'three/examples/jsm/controls/OrbitControls'
import { PLYLoader } from 'three/examples/jsm/loaders/PLYLoader'
import { BufferAttribute, BufferGeometry } from 'three'
import { Button } from '../../components/common/Button'
import { LoadingSpinner } from '../../components/common/LoadingSpinner'
import { getBackendAssetUrl } from '../../services/api/client'

function OrbitControls({ radius, resetSignal }) {
  const controlsRef = useRef(null)
  const { camera, gl } = useThree()

  useEffect(() => {
    const controls = new OrbitControlsImpl(camera, gl.domElement)

    controls.enableDamping = true
    controls.dampingFactor = 0.08
    controls.rotateSpeed = 0.6
    controls.zoomSpeed = 0.8
    controls.panSpeed = 0.7
    controlsRef.current = controls

    return () => {
      controls.dispose()
      controlsRef.current = null
    }
  }, [camera, gl])

  useEffect(() => {
    const controls = controlsRef.current

    if (!controls) return

    const distance = Math.max(radius * 1.8, 3)

    camera.position.set(distance, distance, distance)
    camera.near = Math.max(radius / 1000, 0.01)
    camera.far = Math.max(radius * 100, 100)
    camera.updateProjectionMatrix()
    controls.target.set(0, 0, 0)
    controls.update()
  }, [camera, radius, resetSignal])

  useFrame(() => {
    controlsRef.current?.update()
  })

  return null
}

const MAX_RENDERED_POINTS = 250_000

function createRenderableGeometry(geometry) {
  const position = geometry.getAttribute('position')
  const color = geometry.getAttribute('color')
  const sourceCount = position?.count ?? 0
  const step = Math.max(1, Math.ceil(sourceCount / MAX_RENDERED_POINTS))
  const count = Math.ceil(sourceCount / step)
  const clone = geometry.clone()
  if (step === 1) return { geometry: clone, sourceCount, renderedCount: sourceCount }

  const sampled = new Float32Array(count * 3)
  const sampledColors = color ? new Float32Array(count * color.itemSize) : null
  for (let source = 0, target = 0; source < sourceCount; source += step, target += 1) {
    sampled[target * 3] = position.getX(source); sampled[target * 3 + 1] = position.getY(source); sampled[target * 3 + 2] = position.getZ(source)
    if (sampledColors) for (let channel = 0; channel < color.itemSize; channel += 1) sampledColors[target * color.itemSize + channel] = color.getComponent(source, channel)
  }
  clone.dispose()
  const reduced = new BufferGeometry()
  reduced.setAttribute('position', new BufferAttribute(sampled, 3))
  if (sampledColors) reduced.setAttribute('color', new BufferAttribute(sampledColors, color.itemSize))
  return { geometry: reduced, sourceCount, renderedCount: count }
}

function PointCloudScene({ onPointCount, pointCloudUrl, resetSignal }) {
  const geometry = useLoader(PLYLoader, pointCloudUrl)

  const { centeredGeometry, radius, hasVertexColors, pointCount, renderedCount } = useMemo(() => {
    const { geometry: clone, sourceCount, renderedCount: nextRenderedCount } = createRenderableGeometry(geometry)
    clone.computeBoundingBox()
    clone.computeBoundingSphere()

    clone.center()
    clone.computeBoundingSphere()

    return {
      centeredGeometry: clone,
      radius: Math.max(clone.boundingSphere?.radius ?? 1, 1),
      hasVertexColors: clone.hasAttribute('color'),
      pointCount: sourceCount,
      renderedCount: nextRenderedCount,
    }
  }, [geometry])

  useEffect(() => () => centeredGeometry.dispose(), [centeredGeometry])

  useEffect(() => {
    onPointCount({ pointCount, renderedCount })
  }, [onPointCount, pointCount, renderedCount])

  return <>
    <ambientLight intensity={1.1} />
    <pointLight position={[8, 8, 8]} intensity={1.2} />
    <gridHelper args={[radius * 4, 24, '#3a4954', '#20272d']} />
    <axesHelper args={[radius * 1.5]} />
    <OrbitControls radius={radius} resetSignal={resetSignal} />
    <points geometry={centeredGeometry} frustumCulled>
      <pointsMaterial color="#8fb6cf" size={Math.max(radius / 120, 0.015)} sizeAttenuation vertexColors={hasVertexColors} />
    </points>
  </>
}

function ViewerShell({ label, actions, children }) {
  return <div className="flex h-full min-h-[420px] flex-col rounded-sm border border-line bg-[#13181c]">
    <div className="flex items-center justify-between border-b border-line px-4 py-3">
      <span className="technical-label text-system">{label}</span>
      <div className="flex items-center gap-3">
        {actions}
        <span className="technical-label text-muted">Three.js</span>
      </div>
    </div>
    <div className="relative min-h-[360px] flex-1">{children}</div>
  </div>
}

function ViewerLoadingState() {
  return <ViewerShell label="Loading point cloud"><div className="flex h-full items-center justify-center p-6"><LoadingSpinner label="Loading PLY point cloud" /></div></ViewerShell>
}

function ViewerErrorState({ message, onRetry }) {
  return <ViewerShell label="Point cloud unavailable">
    <div className="flex h-full items-center justify-center p-6">
      <div className="max-w-md text-center">
        <p className="text-sm leading-6 text-ink">{message}</p>
        <Button className="mt-4" variant="secondary" onClick={onRetry}>Retry</Button>
      </div>
    </div>
  </ViewerShell>
}

class ViewerErrorBoundary extends Component {
  constructor(props) {
    super(props)

    this.state = { error: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  render() {
    if (this.state.error) {
      return this.props.fallback(this.state.error)
    }

    return this.props.children
  }
}

export function PointCloudViewer({ pointCloudPath }) {
  const [pointMetrics, setPointMetrics] = useState({ pointCount: 0, renderedCount: 0 })
  const [retryKey, setRetryKey] = useState(0)
  const [resetSignal, setResetSignal] = useState(0)

  const pointCloudUrl = useMemo(() => getBackendAssetUrl(pointCloudPath), [pointCloudPath])

  useEffect(() => {
    setRetryKey(0)
    setPointMetrics({ pointCount: 0, renderedCount: 0 })
  }, [pointCloudPath])

  const handlePointCount = useCallback((metrics) => setPointMetrics(metrics), [])

  if (!pointCloudUrl) {
    return <ViewerShell label="Point cloud"><div className="flex h-full items-center justify-center p-6 text-sm text-muted">No dense point cloud is available for this case yet.</div></ViewerShell>
  }

  return <ViewerErrorBoundary
    key={`${pointCloudUrl}-${retryKey}`}
    fallback={(error) => <ViewerErrorState message={error?.message ?? 'The point cloud could not be loaded from the backend.'} onRetry={() => setRetryKey((current) => current + 1)} />}
  >
    <Suspense fallback={<ViewerLoadingState />}>
      <ViewerShell
        label="Point cloud"
        actions={<>
          <span className="technical-label text-muted">{pointMetrics.renderedCount.toLocaleString()} / {pointMetrics.pointCount.toLocaleString()} points</span>
          <Button className="px-3 py-1.5 text-xs" variant="secondary" onClick={() => setResetSignal((current) => current + 1)}>Reset camera</Button>
        </>}
      >
        <Canvas camera={{ position: [4, 4, 4], fov: 45 }} dpr={[1, 1.5]}>
          <color attach="background" args={['#13181c']} />
          <PointCloudScene key={`${pointCloudUrl}-${retryKey}`} onPointCount={handlePointCount} pointCloudUrl={pointCloudUrl} resetSignal={resetSignal} />
        </Canvas>
      </ViewerShell>
    </Suspense>
  </ViewerErrorBoundary>
}
