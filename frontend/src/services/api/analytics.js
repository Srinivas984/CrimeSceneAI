import { apiClient } from './client'

export async function getAnalytics() { const { data } = await apiClient.get('/api/analytics'); return data }
export async function downloadBenchmark(format) { return apiClient.get(`/api/analytics/export.${format}`, { responseType: 'blob' }) }
