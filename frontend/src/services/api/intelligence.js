import { apiClient } from './client'

export async function getEvidenceGraph(caseId) {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/graph`)
  return response.data
}

export async function getEvidenceRelationships(caseId) {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/relationships`)
  return response.data
}

export async function getEvidenceStatistics(caseId) {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/statistics`)
  return response.data
}

export async function getEvidenceTimeline(caseId) {
  const response = await apiClient.get(`/api/cases/${encodeURIComponent(caseId)}/timeline`)
  return response.data
}
