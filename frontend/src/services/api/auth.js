import { apiClient, clearAuthentication, refreshAccessToken } from './client'

export async function login(credentials) {
  const { data } = await apiClient.post('/api/auth/login', credentials)
  window.localStorage.setItem('forensic_access_token', data.access_token)
  window.localStorage.setItem('forensic_refresh_token', data.refresh_token)
  return data
}

export async function register(credentials) {
  const { data } = await apiClient.post('/api/auth/register', credentials)
  window.localStorage.setItem('forensic_access_token', data.access_token)
  window.localStorage.setItem('forensic_refresh_token', data.refresh_token)
  return data
}

export async function refreshToken() {
  return refreshAccessToken()
}

export async function logout() {
  try { await apiClient.post('/api/auth/logout') } finally {
    clearAuthentication()
  }
}
