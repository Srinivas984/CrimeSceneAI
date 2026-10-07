import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { EvidenceStoryboardPage } from '../pages/EvidenceStoryboardPage'
import { getCase } from '../services/api/cases'
import { getEvidenceGraph } from '../services/api/intelligence'
import { fetchProtectedSourceImage } from '../services/api/assets'

vi.mock('../services/api/cases', () => ({ getCase: vi.fn() }))
vi.mock('../services/api/intelligence', () => ({ getEvidenceGraph: vi.fn() }))
vi.mock('../services/api/assets', () => ({ fetchProtectedSourceImage: vi.fn() }))
vi.mock('../services/api/investigator', () => ({ investigateCase: vi.fn() }))

const caseDetails = {
  case: { id: 'CASE-STORY', title: 'Workshop scene', status: 'COMPLETED', image_count: 1 },
  images: [{ id: 'IMAGE-1', file_name: 'scene-angle-01.jpg', file_type: 'image/jpeg', file_size: 2048 }],
  detections: [{ id: 'DETECTION-1', image_id: 'IMAGE-1', object_name: 'Knife', confidence: 0.914, bbox: '[100, 120, 400, 360]' }],
  reconstruction: { status: 'COMPLETED', point_cloud_path: '/api/assets/point-clouds/CASE-STORY/fused.ply' },
}

const graph = {
  nodes: [{ id: 'NODE-1', detection_id: 'DETECTION-1', evidence_class: 'Knife', original_detector_class: 'knife', confidence: 0.914, bounding_box: [100, 120, 400, 360], source_image: 'scene-angle-01.jpg', source_image_id: 'IMAGE-1', coordinate_source: 'reconstructed_3d', coordinate_confidence: 0.87, coordinates: { x: 1, y: 2, z: 3 } }],
  relationships: [{ id: 'REL-1', source_node_id: 'NODE-1', target_node_id: 'NODE-1', relationship: 'NEAR', distance: 24.5, same_image: true, confidence: 0.8 }],
}

function renderStoryboard() {
  return render(<MemoryRouter initialEntries={['/cases/CASE-STORY/storyboard']}><Routes><Route path="/cases/:caseId/storyboard" element={<EvidenceStoryboardPage />} /></Routes></MemoryRouter>)
}

beforeEach(() => {
  vi.clearAllMocks()
  getCase.mockResolvedValue(caseDetails)
  getEvidenceGraph.mockResolvedValue(graph)
  fetchProtectedSourceImage.mockResolvedValue(new Blob(['photo'], { type: 'image/jpeg' }))
  URL.createObjectURL = vi.fn(() => 'blob:source-photo')
  URL.revokeObjectURL = vi.fn()
})

describe('EvidenceStoryboardPage', () => {
  it('loads live case and graph data and renders a protected source image', async () => {
    renderStoryboard()

    expect(await screen.findByText('Workshop scene')).toBeInTheDocument()
    expect(screen.getByText('1 / 1')).toBeInTheDocument()
    expect(await screen.findByAltText('Source photograph scene-angle-01.jpg')).toHaveAttribute('src', 'blob:source-photo')
    expect(getCase).toHaveBeenCalledWith('CASE-STORY')
    expect(getEvidenceGraph).toHaveBeenCalledWith('CASE-STORY')
    expect(fetchProtectedSourceImage).toHaveBeenCalledWith('CASE-STORY', 'IMAGE-1', expect.any(AbortSignal))
  })

  it('renders a scaled [x1, y1, x2, y2] bounding box and evidence confidence', async () => {
    renderStoryboard()
    await screen.findByText('Workshop scene')
    fireEvent.click(screen.getByRole('button', { name: /Detected Evidence/ }))
    const image = await screen.findByAltText('Source photograph scene-angle-01.jpg')
    Object.defineProperty(image, 'naturalWidth', { configurable: true, value: 1000 })
    Object.defineProperty(image, 'naturalHeight', { configurable: true, value: 800 })
    fireEvent.load(image)

    expect(await screen.findByText('91.4%')).toBeInTheDocument()
    expect(screen.getByText('3D Registered')).toBeInTheDocument()
    expect(screen.getByText('Bounding box [x1, y1, x2, y2]: [100, 120, 400, 360]')).toBeInTheDocument()
    expect(screen.getByTestId('detection-bounding-box')).toHaveAttribute('x', '100')
    expect(screen.getByTestId('detection-bounding-box')).toHaveAttribute('width', '300')
    expect(screen.getByTestId('detection-bounding-box')).toHaveAttribute('height', '240')
    expect(screen.getByTestId('detection-image-frame')).toContainElement(image)
  })

  it('uses an honest image-plane fallback indicator when graph coordinates are unavailable', async () => {
    getEvidenceGraph.mockResolvedValue({ ...graph, nodes: [{ ...graph.nodes[0], coordinate_source: 'image_plane_fallback', coordinate_confidence: 0, coordinates: null }] })
    renderStoryboard()
    await screen.findByText('Workshop scene')
    fireEvent.click(screen.getByRole('button', { name: /Detected Evidence/ }))

    expect(await screen.findByText('Image-plane fallback')).toBeInTheDocument()
  })

  it('renders persisted relationships with image-plane-only wording', async () => {
    renderStoryboard()
    await screen.findByText('Workshop scene')
    fireEvent.click(screen.getByRole('button', { name: /Evidence Relationships/ }))

    expect(await screen.findByText('NEAR')).toBeInTheDocument()
    expect(screen.getByText(/distance shown is image-plane only/i)).toBeInTheDocument()
    expect(screen.queryByText(/physical proximity/i)).toBeInTheDocument()
  })

  it('navigates between storyboard stages and tolerates missing detection data', async () => {
    getCase.mockResolvedValue({ ...caseDetails, detections: [], images: [] })
    getEvidenceGraph.mockResolvedValue({ nodes: [], relationships: [] })
    renderStoryboard()

    expect(await screen.findByText('Workshop scene')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    expect(await screen.findByText('No detections are available for this case.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Previous' }))
    expect(screen.getByText('Evidence scene gallery')).toBeInTheDocument()
  })
})
