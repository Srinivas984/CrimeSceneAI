import { apiClient } from './client'

export async function investigateCase(caseId) {
  const response = await apiClient.post(`/api/cases/${encodeURIComponent(caseId)}/investigate`)
  return response.data
}

export async function getEvidenceNarrative(caseId, language = 'en') {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/evidence-narrative`, { params: { language } })
  return response.data
}

export async function generateEvidenceNarrative(caseId, options = {}) {
  const request = typeof options === 'boolean'
    ? { language: 'en', regenerate: options }
    : { language: 'en', regenerate: false, ...options }
  const response = await apiClient.post(`/api/cases/${encodeURIComponent(caseId)}/evidence-narrative`, request)
  return response.data
}
