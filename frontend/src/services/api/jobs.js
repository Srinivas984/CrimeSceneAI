import { apiClient } from './client'

export async function getJob(jobId) {
  const { data } = await apiClient.get(`/api/jobs/${encodeURIComponent(jobId)}`)
  return data
}

export async function cancelJob(jobId) {
  const { data } = await apiClient.post(`/api/jobs/${encodeURIComponent(jobId)}/cancel`)
  return data
}
