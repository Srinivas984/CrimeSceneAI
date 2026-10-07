import { afterEach, describe, expect, it } from 'vitest'
import { apiClient } from './client'
import { fetchProtectedPointCloud, fetchProtectedSourceImage, getProtectedPointCloudPath, getProtectedSourceImagePath } from './assets'

const originalAdapter = apiClient.defaults.adapter

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter
  window.localStorage.clear()
})

describe('protected point-cloud assets', () => {
  it('generates only the canonical protected point-cloud path', () => {
    const path = getProtectedPointCloudPath('case id/with spaces')

    expect(path).toBe('/api/assets/point-clouds/case%20id%2Fwith%20spaces/fused.ply')
    expect(path).not.toMatch(/^\/assets\//)
  })

  it('uses the authenticated API client to fetch PLY bytes', async () => {
    let request
    window.localStorage.setItem('forensic_access_token', 'test-access-token')
    apiClient.defaults.adapter = async (config) => {
      request = config
      return { config, data: new ArrayBuffer(16), headers: {}, status: 200, statusText: 'OK' }
    }

    const bytes = await fetchProtectedPointCloud('ETH3D-CASE')
    const authorization = request.headers.get?.('Authorization') ?? request.headers.Authorization

    expect(bytes).toBeInstanceOf(ArrayBuffer)
    expect(request.url).toBe('/api/assets/point-clouds/ETH3D-CASE/fused.ply')
    expect(request.responseType).toBe('arraybuffer')
    expect(authorization).toBe('Bearer test-access-token')
  })

  it('uses the authenticated API client for the case-scoped raw source photograph', async () => {
    let request
    window.localStorage.setItem('forensic_access_token', 'test-access-token')
    apiClient.defaults.adapter = async (config) => {
      request = config
      return { config, data: new Blob(['photo'], { type: 'image/jpeg' }), headers: {}, status: 200, statusText: 'OK' }
    }

    const image = await fetchProtectedSourceImage('case id', 'image/id')
    const authorization = request.headers.get?.('Authorization') ?? request.headers.Authorization

    expect(getProtectedSourceImagePath('case id', 'image/id')).toBe('/api/assets/cases/case%20id/images/image%2Fid/raw')
    expect(image).toBeInstanceOf(Blob)
    expect(request.url).toBe('/api/assets/cases/case%20id/images/image%2Fid/raw')
    expect(request.responseType).toBe('blob')
    expect(authorization).toBe('Bearer test-access-token')
  })
})
