import { apiClient } from './client'

export async function getFlythrough(caseId) {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/flythrough`)
  return response.data
}
