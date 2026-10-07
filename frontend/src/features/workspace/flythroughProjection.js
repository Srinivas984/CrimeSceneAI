import { Vector3 } from 'three'

export function projectFlythroughWaypoints(waypoints, radius, pointCloudCenter = new Vector3()) {
  if (!waypoints.length) return []

  const fallbackWaypoints = waypoints.filter((waypoint) => waypoint.coordinate_source !== 'reconstructed_3d')
  const positions = fallbackWaypoints.map((waypoint) => waypoint.position)
  const xValues = positions.map((position) => position.x)
  const yValues = positions.map((position) => position.y)
  const zValues = positions.map((position) => position.z)
  const minimums = positions.length ? [Math.min(...xValues), Math.min(...yValues), Math.min(...zValues)] : [0, 0, 0]
  const maximums = positions.length ? [Math.max(...xValues), Math.max(...yValues), Math.max(...zValues)] : [0, 0, 0]
  const center = minimums.map((minimum, index) => (minimum + maximums[index]) / 2)
  const extent = Math.max(maximums[0] - minimums[0], maximums[1] - minimums[1], maximums[2] - minimums[2], 1)
  const scale = Math.max(radius * 1.25, 1) / extent
  const projectFallback = (position) => new Vector3(
    (position.x - center[0]) * scale,
    (position.z - center[2]) * scale,
    (position.y - center[1]) * scale,
  )
  const projectReconstructed = (position) => new Vector3(position.x, position.y, position.z).sub(pointCloudCenter)

  return waypoints.map((waypoint) => {
    const isReconstructed = waypoint.coordinate_source === 'reconstructed_3d'
    const project = isReconstructed ? projectReconstructed : projectFallback
    const lookAt = project(waypoint.look_at ?? waypoint.position)
    const cameraPosition = project(waypoint.camera_position ?? waypoint.position)
    const direction = cameraPosition.clone().sub(lookAt)
    const minimumDistance = isReconstructed ? 0.2 : Math.max(radius * 0.55, 1.5)

    if (direction.length() < minimumDistance) direction.set(1, 0.75, 1).normalize().multiplyScalar(minimumDistance)
    else if (!isReconstructed) direction.normalize().multiplyScalar(minimumDistance)
    return { ...waypoint, cameraPosition: lookAt.clone().add(direction), lookAt }
  })
}
