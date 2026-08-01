import { apiClient } from './client'

export async function getReconstructionIntelligence(caseId) {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/reconstruction-intelligence`)
  return response.data
}
