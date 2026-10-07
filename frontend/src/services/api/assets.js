import { apiClient } from './client'

export function getProtectedPointCloudPath(caseId) {
  if (!caseId) return null

  return `/api/assets/point-clouds/${encodeURIComponent(caseId)}/fused.ply`
}

export async function fetchProtectedPointCloud(caseId, signal) {
  const path = getProtectedPointCloudPath(caseId)
  if (!path) throw new Error('A case ID is required to load the protected point cloud.')

  const { data } = await apiClient.get(path, { responseType: 'arraybuffer', signal })
  return data
}

export function getProtectedSourceImagePath(caseId, imageId) {
  if (!caseId || !imageId) return null

  return `/api/assets/cases/${encodeURIComponent(caseId)}/images/${encodeURIComponent(imageId)}/raw`
}

export async function fetchProtectedSourceImage(caseId, imageId, signal) {
  const path = getProtectedSourceImagePath(caseId, imageId)
  if (!path) throw new Error('A case ID and image ID are required to load a protected source image.')

  const { data } = await apiClient.get(path, { responseType: 'blob', signal })
  return data
}
