import { apiClient } from './client'

export async function getDatasets() {
  const response = await apiClient.get('/api/datasets')
  return response.data
}

export async function getDataset(datasetId) {
  const response = await apiClient.get(`/api/datasets/${encodeURIComponent(datasetId)}`)
  return response.data
}

export async function createDataset(payload) {
  const response = await apiClient.post('/api/datasets', payload)
  return response.data
}

export async function importDataset({ description, file, format, name }) {
  const formData = new FormData()
  formData.append('file', file)
  if (name) formData.append('name', name)
  if (description) formData.append('description', description)
  if (format) formData.append('dataset_format', format)

  const response = await apiClient.post('/api/datasets/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

export async function validateDataset(datasetId) {
  const response = await apiClient.post(`/api/datasets/${encodeURIComponent(datasetId)}/validate`)
  return response.data
}

export async function deleteDataset(datasetId) {
  await apiClient.delete(`/api/datasets/${encodeURIComponent(datasetId)}`)
}

export async function getEvidenceClasses() {
  const response = await apiClient.get('/api/datasets/evidence-classes')
  return response.data
}
