import { apiClient } from './client'

export async function getCases() {
  const response = await apiClient.get('/api/cases')

  return response.data
}

export async function getCase(caseId) {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}`)

  return response.data
}

export async function downloadCaseReport(caseId) {
  return apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/report`, {
    responseType: 'arraybuffer',
  })
}