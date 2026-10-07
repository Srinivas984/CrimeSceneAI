import { afterEach, describe, expect, it } from 'vitest'
import { apiClient } from './client'

const originalAdapter = apiClient.defaults.adapter

const authorizationFor = (config) => config.headers.get?.('Authorization') ?? config.headers.Authorization

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter
  window.history.replaceState({}, '', '/')
  window.localStorage.clear()
})

describe('authenticated API client', () => {
  it('refreshes an expired access token once and retries the protected request', async () => {
    const requests = []
    window.localStorage.setItem('forensic_access_token', 'expired-access-token')
    window.localStorage.setItem('forensic_refresh_token', 'valid-refresh-token')

    apiClient.defaults.adapter = async (config) => {
      requests.push(config)
      if (config.url === '/api/auth/refresh') {
        return { config, data: { access_token: 'fresh-access-token', refresh_token: 'fresh-refresh-token' }, headers: {}, status: 200, statusText: 'OK' }
      }
      if (!config._authenticationRetried) {
        return Promise.reject({ config, response: { status: 401 } })
      }
      return { config, data: [{ id: 'CASE-1' }], headers: {}, status: 200, statusText: 'OK' }
    }

    const response = await apiClient.get('/api/cases')

    expect(response.data).toEqual([{ id: 'CASE-1' }])
    expect(requests.filter((request) => request.url === '/api/auth/refresh')).toHaveLength(1)
    expect(authorizationFor(requests.at(-1))).toBe('Bearer fresh-access-token')
    expect(window.localStorage.getItem('forensic_access_token')).toBe('fresh-access-token')
    expect(window.localStorage.getItem('forensic_refresh_token')).toBe('fresh-refresh-token')
  })

  it('clears stale tokens when refresh cannot recover the session', async () => {
    window.history.replaceState({}, '', '/login')
    window.localStorage.setItem('forensic_access_token', 'expired-access-token')
    window.localStorage.setItem('forensic_refresh_token', 'expired-refresh-token')

    apiClient.defaults.adapter = async (config) => {
      if (config.url === '/api/auth/refresh') return Promise.reject({ config, response: { status: 401 } })
      return Promise.reject({ config, response: { status: 401 } })
    }

    await expect(apiClient.get('/api/cases')).rejects.toMatchObject({ response: { status: 401 } })
    expect(window.localStorage.getItem('forensic_access_token')).toBeNull()
    expect(window.localStorage.getItem('forensic_refresh_token')).toBeNull()
  })
})
