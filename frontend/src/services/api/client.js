import axios from 'axios'

export const apiBaseUrl = import.meta.env.VITE_API_BASE_URL

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 60_000,
})

apiClient.interceptors.request.use((config) => {
  const token = window.localStorage.getItem('forensic_access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export const getBackendAssetUrl = (assetPath) => {
  if (!assetPath || !apiBaseUrl) return null

  const normalizedPath = assetPath.replace(/\\/g, '/').replace(/^\/+/, '')

  return `${apiBaseUrl.replace(/\/$/, '')}/${normalizedPath}`
}
