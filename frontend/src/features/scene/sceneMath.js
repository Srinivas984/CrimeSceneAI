export function isRegistered(item) {
  return ['reconstructed_3d', 'synthetic_ground_truth', 'dense_ray_estimate'].includes(item.coordinate_source) &&
    Array.isArray(item.position) && item.position.length === 3 && item.position.every(Number.isFinite)
}

export function measurementBetween(a, b, metresPerUnit = null) {
  if (![a, b].every(p => Array.isArray(p) && p.length === 3 && p.every(Number.isFinite))) return null
  const scale = Number.isFinite(metresPerUnit) && metresPerUnit > 0 ? metresPerUnit : null
  return { value: Math.hypot(...a.map((v, i) => v - b[i])) * (scale ?? 1),
    unit: scale ? 'm' : 'reconstruction units', calibrated: Boolean(scale) }
}

export function filterEvidence(evidence, layers, highlightedIds = null) {
  return evidence.filter(e => isRegistered(e) && layers.Objects !== false && layers[e.category] !== false &&
    (!highlightedIds || highlightedIds.includes(e.id)))
}

export function cameraFieldOfView(intrinsics) {
  if (!intrinsics) return 55
  const fy = [0, 2, 3, 8, 9].includes(intrinsics.model_id) ? intrinsics.parameters[0] : intrinsics.parameters[1]
  return fy > 0 ? 2 * Math.atan(intrinsics.height / (2 * fy)) * 180 / Math.PI : 55
}

export function selectObservationGroup(evidence, item) {
  // Only persisted entity links establish shared identity; class alone never does.
  return item?.entity_id ? evidence.filter(e => e.entity_id === item.entity_id) : item ? [item] : []
}

export function confidenceBand(value) {
  if (!Number.isFinite(value) || value < 0 || value > 1) return 'UNKNOWN'
  return value >= .7 ? 'HIGH' : value >= .4 ? 'MEDIUM' : 'LOW'
}

// This is a visual support band, not a calibrated probability of physical location.
export function confidenceColor(value) {
  return { HIGH: '#66c8b5', MEDIUM: '#dfaa56', LOW: '#e07878', UNKNOWN: '#93a6b2' }[confidenceBand(value)]
}

export function measurementEndpoint(a, b, kind, upAxis) {
  if (!measurementBetween(a, b)) return null
  if (kind !== 'height') return [...b]
  if (upAxis !== 'Y') return null // Never assume an unaligned COLMAP axis is vertical.
  return [a[0], b[1], a[2]]
}
