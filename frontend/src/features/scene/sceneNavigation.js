// Only recovered triangle surfaces are collision boundaries. Never raycast the
// dense point cloud on every movement frame or imply its gaps are solid walls.
export function updateOrbitNavigation(orbit, mouseLocked, playing) {
  if (!orbit) return
  orbit.enabled = !mouseLocked && !playing
  // OrbitControls.update() still changes the camera when enabled is false.
  if (orbit.enabled) orbit.update()
}

export function surfaceBlocksMovement(root, ray, origin, direction, step, clearance) {
  if (!root || !(step > 0)) return false
  const meshes = []
  root.traverse(object => { if (object.isMesh) meshes.push(object) })
  if (!meshes.length) return false
  root.updateMatrixWorld(true)
  ray.set(origin, direction)
  ray.near = 0
  ray.far = step + Math.max(0, clearance)
  return ray.intersectObjects(meshes, false).length > 0
}
