import { describe, it, expect, vi } from 'vitest'
import { getScene, askScene } from '../services/api/scene'
import { apiClient } from '../services/api/client'

vi.mock('../services/api/client',()=>({apiClient:{get:vi.fn().mockResolvedValue({data:{}}),post:vi.fn().mockResolvedValue({data:{}})}}))

describe('calibrated experiment routing',()=>{
  it('keeps the authored showcase reference separate from case reconstruction',async()=>{
    await getScene('showcase-reference')
    expect(apiClient.get).toHaveBeenLastCalledWith('/api/demo/showcase/scene',expect.any(Object))
    await askScene('showcase-reference','Show reference objects')
    expect(apiClient.post).toHaveBeenLastCalledWith('/api/demo/showcase/scene/query',{question:'Show reference objects'})
    await getScene('14c4bff4-9c29-4ca7-8dda-307b33504675')
    expect(apiClient.get).toHaveBeenLastCalledWith('/api/cases/14c4bff4-9c29-4ca7-8dda-307b33504675/scene',expect.any(Object))
  })
  it('routes the derived surface through authenticated API, never the authored mesh',async()=>{
    await getScene('synthetic-surface')
    expect(apiClient.get).toHaveBeenCalledWith('/api/demo/calibrated/surface-scene',expect.any(Object))
    await askScene('synthetic-surface','Show cameras')
    expect(apiClient.post).toHaveBeenCalledWith('/api/demo/calibrated/surface-scene/query',{question:'Show cameras'})
  })
  it('uses the protected experimental manifest, not authored ground truth',async()=>{
    await getScene('synthetic-calibrated')
    expect(apiClient.get).toHaveBeenCalledWith('/api/demo/calibrated/scene',expect.any(Object))
  })
  it('routes queries to the experimental evidence context',async()=>{
    await askScene('synthetic-calibrated','Show cameras')
    expect(apiClient.post).toHaveBeenCalledWith('/api/demo/calibrated/scene/query',{question:'Show cameras'})
  })
})
