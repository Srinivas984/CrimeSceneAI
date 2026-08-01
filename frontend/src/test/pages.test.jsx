import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { CasesPage } from '../pages/CasesPage'
import { DashboardPage } from '../pages/DashboardPage'
import { DatasetsPage } from '../pages/DatasetsPage'
import { LandingPage } from '../pages/LandingPage'
import { ReportsPage } from '../pages/ReportsPage'
import { UploadPage } from '../pages/UploadPage'
import { WorkspacePage } from '../pages/WorkspacePage'
import { PointCloudViewer } from '../features/workspace/PointCloudViewer'
import { DashboardLayout } from '../layouts/DashboardLayout'
import { Navbar } from '../components/layout/Navbar'
import { getCase, getCases } from '../services/api/cases'
import { getSystemHealth } from '../services/api/system'
import { uploadEvidence } from '../services/api/upload'
import { getDataset, getDatasets, getEvidenceClasses } from '../services/api/datasets'
import { getEvidenceGraph, getEvidenceRelationships, getEvidenceStatistics, getEvidenceTimeline } from '../services/api/intelligence'
import { investigateCase } from '../services/api/investigator'
import { getReconstructionIntelligence } from '../services/api/reconstructionIntelligence'

vi.mock('../services/api/cases', () => ({
  getCases: vi.fn(),
  getCase: vi.fn(),
  downloadCaseReport: vi.fn(),
}))

vi.mock('../services/api/system', () => ({ getSystemHealth: vi.fn() }))
vi.mock('../services/api/upload', () => ({ uploadEvidence: vi.fn() }))
vi.mock('../services/api/datasets', () => ({
  createDataset: vi.fn(),
  deleteDataset: vi.fn(),
  getDataset: vi.fn(),
  getDatasets: vi.fn(),
  getEvidenceClasses: vi.fn(),
  importDataset: vi.fn(),
  validateDataset: vi.fn(),
}))

vi.mock('../services/api/intelligence', () => ({
  getEvidenceGraph: vi.fn(),
  getEvidenceRelationships: vi.fn(),
  getEvidenceStatistics: vi.fn(),
  getEvidenceTimeline: vi.fn(),
}))

vi.mock('../services/api/investigator', () => ({ investigateCase: vi.fn() }))
vi.mock('../services/api/reconstructionIntelligence', () => ({ getReconstructionIntelligence: vi.fn() }))

const testCase = {
  id: 'CASE-1001',
  title: 'Warehouse evidence',
  description: 'North entrance',
  status: 'UPLOADED',
  image_count: 1,
  created_at: '2026-01-01T12:00:00Z',
  updated_at: '2026-01-02T12:00:00Z',
}

const detailResponse = {
  case: testCase,
  images: [],
  detections: [],
  reconstruction: null,
}

const testDataset = {
  id: 'DATASET-1',
  name: 'Knife reference set',
  description: 'Validated imagery',
  format: 'YOLO',
  total_images: 4,
  total_annotations: 7,
  class_distribution: { Knife: 7 },
  split_distribution: { train: 4 },
  size_bytes: 1024,
  validation_status: 'VALID',
  validation_report: { is_valid: true },
}

const renderWithRouter = (element) => render(<MemoryRouter>{element}</MemoryRouter>)

beforeEach(() => {
  vi.clearAllMocks()
  getCases.mockResolvedValue([testCase])
  getSystemHealth.mockResolvedValue({ status: 'healthy' })
  getCase.mockResolvedValue(detailResponse)
  getDatasets.mockResolvedValue([testDataset])
  getDataset.mockResolvedValue(testDataset)
  getEvidenceClasses.mockResolvedValue([{ id: 'knife', name: 'Knife', aliases: ['knife'] }])
  getEvidenceGraph.mockResolvedValue({ nodes: [{ id: 'NODE-1', evidence_class: 'Knife', original_detector_class: 'knife', confidence: 0.93, source_image: 'scene.jpg', metadata: {} }], relationships: [], statistics: { node_count: 1, relationship_count: 0, cluster_summary: [{ id: 'cluster-001', node_count: 1, classes: { Knife: 1 } }], object_density: 1, top_evidence_classes: { Knife: 1 }, confidence_histogram: { '90-100%': 1 }, relationship_counts: {} }, timeline: [{ type: 'CASE_CREATED', event: 'Case Created', detail: 'Case record created.', timestamp: '2026-01-01T12:00:00Z' }] })
  getEvidenceRelationships.mockResolvedValue({ relationships: [] })
  getEvidenceStatistics.mockResolvedValue({ statistics: { node_count: 1, relationship_count: 0, cluster_summary: [{ id: 'cluster-001', node_count: 1, classes: { Knife: 1 } }], object_density: 1, top_evidence_classes: { Knife: 1 }, confidence_histogram: { '90-100%': 1 }, relationship_counts: {} } })
  getEvidenceTimeline.mockResolvedValue({ timeline: [{ type: 'CASE_CREATED', event: 'Case Created', detail: 'Case record created.', timestamp: '2026-01-01T12:00:00Z' }] })
  investigateCase.mockResolvedValue({ id: 'INVESTIGATION-1', provider: 'deterministic-grounded', confidence: 0.9, supporting_evidence: { evidence_ids: ['NODE-1'], relationship_ids: [] }, scene_summary: { text: 'One structured evidence item is available.', evidence_ids: ['NODE-1'], relationship_ids: [], confidence: 0.9 }, observations: [], possible_sequence: [], alternative_sequence: [], evidence_gaps: [], recommendations: [], timeline: [{ type: 'CASE_CREATED', event: 'Case Created', detail: 'Case record created.', timestamp: '2026-01-01T12:00:00Z' }] })
  getReconstructionIntelligence.mockResolvedValue({ statistics: { images_processed: 4, registered_images: 4, feature_count: 200, match_count: 30, sparse_points: 80, dense_points: 1200, execution_time_seconds: null, bounding_box: null }, quality_metrics: { registration_rate: 1 }, pipeline: [{ id: 'images', name: 'Images Uploaded', status: 'COMPLETED', description: 'Images persisted.', output_files: ['4 images'], statistics: { images: 4 }, execution_time: 'Not recorded' }, { id: 'point-cloud', name: 'Point Cloud Generation', status: 'COMPLETED', description: 'Point cloud available.', output_files: ['fused.ply'], statistics: { points: 1200 }, execution_time: 'Not recorded' }], views: { images: { available: true, image_count: 4, mode: 'metadata-preview' }, cameras: { available: true, mode: 'metadata-preview', cameras: [{ id: 1, order: 1, name: 'scene.jpg', position: [0, 0, 0] }], capture_path: [1] }, sparse: { available: true, mode: 'metadata-preview', point_count: 80, bounding_box: null, notice: 'Sparse PLY unavailable.' }, dense: { available: false, mode: 'point-cloud', point_count: 0, point_cloud_path: null }, final: { available: false, mode: 'point-cloud', point_count: 0, point_cloud_path: null } } })
})

describe('application page smoke tests', () => {
  it('renders Dashboard loading and operational states', async () => {
    renderWithRouter(<DashboardPage />)

    expect(screen.getByText('Loading operational data')).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
    expect(screen.getByText('System operational')).toBeInTheDocument()
    expect(screen.getByText('5 online')).toBeInTheDocument()
    expect(screen.getByText('FastAPI')).toBeInTheDocument()
    expect(screen.getByText('SQLite')).toBeInTheDocument()
    expect(screen.getByText('YOLO')).toBeInTheDocument()
    expect(screen.getByText('COLMAP')).toBeInTheDocument()
    expect(screen.getByText('Reports')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'View all' })).toHaveAttribute('href', '/cases')
    expect(screen.getByRole('link', { name: 'View' })).toHaveAttribute('href', '/workspace/CASE-1001')
  })

  it('renders working dashboard navigation links', () => {
    renderWithRouter(<DashboardLayout />)

    expect(screen.getByRole('link', { name: 'Dashboard' })).toHaveAttribute('href', '/dashboard')
    expect(screen.getByRole('link', { name: 'Datasets' })).toHaveAttribute('href', '/datasets')
    expect(screen.getByRole('link', { name: 'Cases' })).toHaveAttribute('href', '/cases')
    expect(screen.getByRole('link', { name: 'Workspace' })).toHaveAttribute('href', '/workspace')
    expect(screen.getByRole('link', { name: 'Reports' })).toHaveAttribute('href', '/reports')
  })

  it('renders the live dataset registry and selected validation data', async () => {
    renderWithRouter(<DatasetsPage />)

    expect(await screen.findByRole('heading', { name: 'Datasets' })).toBeInTheDocument()
    expect(screen.getAllByText('Knife reference set').length).toBeGreaterThan(0)
    expect(await screen.findByText('Dataset statistics')).toBeInTheDocument()
    expect(screen.getByText('Evidence class registry')).toBeInTheDocument()
  })

  it('renders functional landing navigation and call-to-action links', () => {
    renderWithRouter(<><Navbar /><LandingPage /></>)

    expect(screen.getByRole('link', { name: 'Overview' })).toHaveAttribute('href', '#overview')
    expect(screen.getByRole('link', { name: 'Workspace' })).toHaveAttribute('href', '#workspace')
    expect(screen.getByRole('link', { name: 'Method' })).toHaveAttribute('href', '#method')
    expect(screen.getByRole('link', { name: /Open case workspace/ })).toHaveAttribute('href', '/workspace')
    expect(screen.getByRole('link', { name: /Generate report/ })).toHaveAttribute('href', '/reports')
  })

  it('renders Dashboard errors without an exception', async () => {
    getCases.mockRejectedValue({ response: { data: { detail: 'Backend unavailable' } } })

    renderWithRouter(<DashboardPage />)

    expect(await screen.findByText('Backend unavailable')).toBeInTheDocument()
  })

  it('renders Cases data from the API service', async () => {
    renderWithRouter(<CasesPage />)

    expect(screen.getByText('Loading case registry')).toBeInTheDocument()
    expect((await screen.findAllByText('Warehouse evidence')).length).toBeGreaterThan(0)
    expect(screen.getByText('CASE-1001')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open workspace' })).toHaveAttribute('href', '/workspace/CASE-1001')
  })

  it('renders the report registry and directs users to the existing report workflow', async () => {
    renderWithRouter(<ReportsPage />)

    expect(await screen.findByRole('heading', { name: 'Reports' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open report' })).toHaveAttribute('href', '/workspace/CASE-1001')
  })

  it('renders Cases errors without an exception', async () => {
    getCases.mockRejectedValue({ response: { data: { detail: 'Case registry unavailable' } } })

    renderWithRouter(<CasesPage />)

    expect(await screen.findByText('Case registry unavailable')).toBeInTheDocument()
  })

  it('uploads a selected image and renders the success result', async () => {
    uploadEvidence.mockResolvedValue({
      case_id: 'CASE-UPLOAD',
      images_uploaded: 1,
      detections: [{ objects: [{ class: 'evidence-item' }] }],
      reconstruction: { status: 'COMPLETED' },
    })

    const { container } = renderWithRouter(<UploadPage />)
    const fileInput = container.querySelector('input[type="file"]')
    const image = new File(['image-content'], 'evidence.png', { type: 'image/png' })

    fireEvent.change(fileInput, { target: { files: [image] } })
    fireEvent.click(screen.getByRole('button', { name: 'Start upload' }))

    expect(await screen.findByText('Evidence intake recorded')).toBeInTheDocument()
    expect(screen.getByText('Available')).toBeInTheDocument()
  })

  it('renders Upload errors without a runtime exception', async () => {
    uploadEvidence.mockRejectedValue({ request: {} })

    const { container } = renderWithRouter(<UploadPage />)
    const fileInput = container.querySelector('input[type="file"]')
    const image = new File(['image-content'], 'evidence.png', { type: 'image/png' })

    fireEvent.change(fileInput, { target: { files: [image] } })
    fireEvent.click(screen.getByRole('button', { name: 'Start upload' }))

    expect(await screen.findByText('The evidence service could not be reached. Verify the server connection and retry.')).toBeInTheDocument()
  })

  it('renders Workspace loading and selected-case detail states', async () => {
    renderWithRouter(<WorkspacePage />)

    expect(screen.getByText('Loading cases')).toBeInTheDocument()
    expect((await screen.findAllByText('Warehouse evidence')).length).toBeGreaterThan(0)
    await waitFor(() => expect(getCase).toHaveBeenCalledWith('CASE-1001'))
    expect(await screen.findByText('No dense point cloud is available for this case yet.')).toBeInTheDocument()
  })

  it('loads persisted intelligence for a completed workspace case', async () => {
    getCases.mockResolvedValue([{ ...testCase, status: 'COMPLETED' }])
    getCase.mockResolvedValue({ ...detailResponse, case: { ...testCase, status: 'COMPLETED' } })

    renderWithRouter(<WorkspacePage />)

    await screen.findByText('Warehouse evidence')
    fireEvent.click(screen.getByRole('button', { name: 'Intelligence' }))
    expect(await screen.findByText('Evidence statistics')).toBeInTheDocument()
    expect(screen.getAllByText('Knife').length).toBeGreaterThan(0)
    fireEvent.click(screen.getByRole('button', { name: 'Select Knife' }))
    expect(screen.getByText('Selected evidence')).toBeInTheDocument()
    expect(screen.getByText('Detector: knife')).toBeInTheDocument()
    expect(getEvidenceGraph).toHaveBeenCalledWith('CASE-1001')
    expect(getEvidenceRelationships).not.toHaveBeenCalled()
    expect(getEvidenceStatistics).not.toHaveBeenCalled()
    expect(getEvidenceTimeline).not.toHaveBeenCalled()
  })

  it('generates an evidence-grounded investigator briefing for a completed case', async () => {
    getCases.mockResolvedValue([{ ...testCase, status: 'COMPLETED' }])
    getCase.mockResolvedValue({ ...detailResponse, case: { ...testCase, status: 'COMPLETED' } })

    renderWithRouter(<WorkspacePage />)

    await screen.findByText('Warehouse evidence')
    fireEvent.click(screen.getByRole('button', { name: 'AI Investigator' }))
    fireEvent.click(screen.getByRole('button', { name: 'Generate briefing' }))
    expect(await screen.findByText('One structured evidence item is available.')).toBeInTheDocument()
    expect(screen.getByText('AI-generated / evidence-grounded')).toBeInTheDocument()
    expect(investigateCase).toHaveBeenCalledWith('CASE-1001')
  })

  it('renders reconstruction intelligence from the artifact service', async () => {
    getCases.mockResolvedValue([{ ...testCase, status: 'COMPLETED' }])
    getCase.mockResolvedValue({ ...detailResponse, case: { ...testCase, status: 'COMPLETED' } })

    renderWithRouter(<WorkspacePage />)

    await screen.findByText('Warehouse evidence')
    fireEvent.click(screen.getByRole('button', { name: 'Reconstruction Intelligence' }))
    expect(await screen.findByText('Reconstruction pipeline')).toBeInTheDocument()
    expect(screen.getByText('Images processed')).toBeInTheDocument()
    expect(screen.getByText('Camera positions')).toBeInTheDocument()
    expect(getReconstructionIntelligence).toHaveBeenCalledWith('CASE-1001')
  })

  it('renders Workspace errors without an exception', async () => {
    getCases.mockRejectedValue({ response: { data: { detail: 'Workspace backend unavailable' } } })

    renderWithRouter(<WorkspacePage />)

    expect(await screen.findByText('Workspace backend unavailable')).toBeInTheDocument()
  })

  it('mounts PointCloudViewer safely when no point cloud exists', () => {
    render(<PointCloudViewer pointCloudPath={null} />)

    expect(screen.getByText('No dense point cloud is available for this case yet.')).toBeInTheDocument()
  })
})
