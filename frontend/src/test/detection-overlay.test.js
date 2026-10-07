import { describe, expect, it } from 'vitest'
import { calculateObjectContainRect, scaleBoundingBoxToImageRect } from '../features/storyboard/storyboardUtils'

describe('detection overlay geometry', () => {
  it.each([
    ['square image scaled down', [1000, 1000], [500, 500], { left: 0, top: 0, width: 500, height: 500 }],
    ['wide image at matching aspect ratio', [2000, 1000], [1000, 500], { left: 0, top: 0, width: 1000, height: 500 }],
    ['portrait image at matching aspect ratio', [1000, 2000], [500, 1000], { left: 0, top: 0, width: 500, height: 1000 }],
    ['horizontal letterboxing', [1000, 2000], [1000, 1000], { left: 250, top: 0, width: 500, height: 1000 }],
    ['vertical letterboxing', [2000, 1000], [1000, 1000], { left: 0, top: 250, width: 1000, height: 500 }],
  ])('calculates object-fit contain rect for %s', (_name, image, container, expected) => {
    expect(calculateObjectContainRect(container[0], container[1], image[0], image[1])).toEqual(expected)
  })

  it('scales an interior bbox using independent x/y dimensions', () => {
    expect(scaleBoundingBoxToImageRect([100, 200, 400, 800], { left: 0, top: 0, width: 500, height: 1000 }, 1000, 2000)).toEqual({ left: 50, top: 100, width: 150, height: 300 })
  })

  it('keeps an edge bbox within a horizontally letterboxed image rectangle', () => {
    expect(scaleBoundingBoxToImageRect([0, 0, 1000, 2000], { left: 250, top: 0, width: 500, height: 1000 }, 1000, 2000)).toEqual({ left: 250, top: 0, width: 500, height: 1000 })
  })

  it('updates placement for responsive container resizing', () => {
    const bbox = [100, 100, 900, 1900]
    const compact = calculateObjectContainRect(500, 500, 1000, 2000)
    const expanded = calculateObjectContainRect(1000, 500, 1000, 2000)

    expect(scaleBoundingBoxToImageRect(bbox, compact, 1000, 2000)).toEqual({ left: 150, top: 25, width: 200, height: 450 })
    expect(scaleBoundingBoxToImageRect(bbox, expanded, 1000, 2000)).toEqual({ left: 400, top: 25, width: 200, height: 450 })
  })
})
