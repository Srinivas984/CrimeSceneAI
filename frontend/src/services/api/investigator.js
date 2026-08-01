import { apiClient } from './client'

export async function investigateCase(caseId) {
  const response = await apiClient.post(`/api/cases/${encodeURIComponent(caseId)}/investigate`)
  return response.data
}
