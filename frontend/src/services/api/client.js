import axios from 'axios'

export const apiBaseUrl = import.meta.env.VITE_API_BASE_URL

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
})

export const clearAuthentication = () => {
  window.localStorage.removeItem('forensic_access_token')
  window.localStorage.removeItem('forensic_refresh_token')
}

export async function refreshAccessToken() {
  const token = window.localStorage.getItem('forensic_refresh_token')
  if (!token) throw new Error('Sign in to access protected scene evidence.')
  const { data } = await apiClient.post('/api/auth/refresh', { refresh_token: token })
  window.localStorage.setItem('forensic_access_token', data.access_token)
  window.localStorage.setItem('forensic_refresh_token', data.refresh_token)
  return data
}

let sceneRefresh = null
apiClient.interceptors.request.use(config => {
  const token = window.localStorage.getItem('forensic_access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
apiClient.interceptors.response.use(undefined, async error => {
  const request = error.config
  if (error.response?.status !== 401 || !request || request._authenticationRetried || request.url?.startsWith('/api/auth/')) throw error
  request._authenticationRetried = true
  try {
    sceneRefresh ??= refreshAccessToken()
    await sceneRefresh
    return apiClient(request)
  } catch {
    clearAuthentication()
    if (window.location.pathname !== '/login') window.location.assign('/login')
    throw error
  } finally { sceneRefresh = null }
})

export const getBackendAssetUrl = (assetPath) => {
  if (!assetPath || !apiBaseUrl) return null

  const normalizedPath = assetPath.replace(/\\/g, '/').replace(/^\/+/, '')

  return `${apiBaseUrl.replace(/\/$/, '')}/${normalizedPath}`
}
