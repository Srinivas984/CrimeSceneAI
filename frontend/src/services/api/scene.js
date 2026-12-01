import { apiClient } from './client'

export async function getScene(caseId, signal, includeLowConfidence = false) {
  if (caseId === 'showcase-coverage') return (await apiClient.get('/api/demo/coverage/scene', { signal, params: { include_low_confidence: includeLowConfidence } })).data
  if (caseId === 'showcase-reference') return (await apiClient.get('/api/demo/showcase/scene', { signal })).data
  const path = caseId === 'synthetic-surface' ? '/api/demo/calibrated/surface-scene' : caseId === 'synthetic-lab' ? '/api/demo/scene' : caseId==='synthetic-calibrated'?'/api/demo/calibrated/scene':`/api/cases/${encodeURIComponent(caseId)}/scene`
  return (await apiClient.get(path, { signal, params: { include_low_confidence: includeLowConfidence } })).data
}

export async function askScene(caseId, question) {
  if (caseId === 'showcase-coverage') return (await apiClient.post('/api/demo/coverage/scene/query', { question })).data
  if (caseId === 'showcase-reference') return (await apiClient.post('/api/demo/showcase/scene/query', { question })).data
  const path=caseId==='synthetic-surface'?'/api/demo/calibrated/surface-scene/query':caseId==='synthetic-lab'?'/api/demo/scene/query':caseId==='synthetic-calibrated'?'/api/demo/calibrated/scene/query':`/api/cases/${encodeURIComponent(caseId)}/scene/query`
  return (await apiClient.post(path, { question })).data
}

export async function getSceneAsset(url, signal) {
  // Reuse JWT and refresh interceptors for meshes, clouds and source photos.
  if (!url?.startsWith('/api/')) throw new Error('Scene assets must use the protected API.')
  return (await apiClient.get(url, { responseType: 'arraybuffer', signal })).data
}
