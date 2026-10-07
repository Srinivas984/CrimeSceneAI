export function parseBoundingBox(value) {
  if (Array.isArray(value) && value.length === 4) return value.map(Number)
  if (typeof value !== 'string') return null

  try {
    const parsed = JSON.parse(value)
    return Array.isArray(parsed) && parsed.length === 4 ? parsed.map(Number) : null
  } catch {
    return null
  }
}

export function isValidBoundingBox(bbox) {
  return Array.isArray(bbox)
    && bbox.length === 4
    && bbox.every(Number.isFinite)
    && bbox[2] >= bbox[0]
    && bbox[3] >= bbox[1]
}

export function calculateObjectContainRect(containerWidth, containerHeight, imageWidth, imageHeight) {
  if (![containerWidth, containerHeight, imageWidth, imageHeight].every((value) => Number.isFinite(value) && value > 0)) return null

  const scale = Math.min(containerWidth / imageWidth, containerHeight / imageHeight)
  const width = imageWidth * scale
  const height = imageHeight * scale
  return {
    left: (containerWidth - width) / 2,
    top: (containerHeight - height) / 2,
    width,
    height,
  }
}

export function scaleBoundingBoxToImageRect(bbox, imageRect, imageWidth, imageHeight) {
  if (!isValidBoundingBox(bbox) || !imageRect || ![imageWidth, imageHeight].every((value) => Number.isFinite(value) && value > 0)) return null

  const scaleX = imageRect.width / imageWidth
  const scaleY = imageRect.height / imageHeight
  return {
    left: imageRect.left + bbox[0] * scaleX,
    top: imageRect.top + bbox[1] * scaleY,
    width: (bbox[2] - bbox[0]) * scaleX,
    height: (bbox[3] - bbox[1]) * scaleY,
  }
}

export function formatConfidence(value) {
  return `${((Number(value) || 0) * 100).toFixed(1)}%`
}

export function registrationLabel(node) {
  if (node?.coordinate_source === 'reconstructed_3d') return '3D Registered'
  return node?.coordinate_source === 'image_plane_fallback' ? 'Image-plane fallback' : 'Not 3D registered'
}

export function buildEvidenceCards(detections = [], graphNodes = [], images = []) {
  const nodesByDetectionId = new Map(graphNodes.filter((node) => node.detection_id).map((node) => [node.detection_id, node]))
  const imagesById = new Map(images.map((image) => [image.id, image]))

  return detections.map((detection) => {
    const node = nodesByDetectionId.get(detection.id) ?? null
    const imageId = node?.source_image_id ?? detection.image_id
    return {
      detection,
      image: imagesById.get(imageId) ?? null,
      node,
      bbox: parseBoundingBox(node?.bounding_box ?? detection.bbox),
    }
  })
}

export function describeRelationship(relationship) {
  if (relationship.same_image) return 'Detected in the same source image; any distance shown is image-plane only.'
  if (relationship.relationship === 'CONNECTED_TO') return 'Linked by the persisted evidence graph across source images.'
  return 'Persisted evidence-graph relationship.'
}
