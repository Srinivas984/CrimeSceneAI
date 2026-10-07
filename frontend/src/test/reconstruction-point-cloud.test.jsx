import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ReconstructionIntelligencePanel } from '../features/reconstruction/ReconstructionIntelligencePanel'
import { getReconstructionIntelligence } from '../services/api/reconstructionIntelligence'

vi.mock('../features/workspace/PointCloudViewer', () => ({
  PointCloudViewer: ({ caseId, pointCloudPath }) => <output data-testid="reconstruction-point-cloud-viewer" data-case-id={caseId}>{pointCloudPath}</output>,
}))

vi.mock('../features/storyboard/ProtectedSourceImage', () => ({
  ProtectedSourceImage: ({ alt, imageId }) => <img alt={alt} data-image-id={imageId} />,
}))

vi.mock('../services/api/reconstructionIntelligence', () => ({
  getReconstructionIntelligence: vi.fn(),
}))

const pointCloudPath = '/api/assets/point-clouds/CASE-DENSE/fused.ply'

beforeEach(() => {
  getReconstructionIntelligence.mockResolvedValue({
    statistics: {
      images_processed: 11,
      registered_images: 11,
      feature_count: 100,
      match_count: 50,
      sparse_points: 3590,
      dense_points: 250000,
      execution_time_seconds: 12,
      bounding_box: null,
    },
    quality_metrics: { registration_rate: 1 },
    pipeline: [{
      id: 'point-cloud',
      name: 'Point Cloud Generation',
      status: 'COMPLETED',
      description: 'Dense point cloud is available.',
      output_files: ['fused.ply'],
      statistics: { points: 250000 },
      execution_time: '12s',
    }],
    views: {
      images: { available: true, image_count: 11, mode: 'metadata-preview' },
      cameras: { available: true, cameras: [], capture_path: [], mode: 'metadata-preview' },
      sparse: { available: false, mode: 'metadata-preview', point_count: 3590, bounding_box: null, notice: 'Sparse PLY unavailable.' },
      dense: { available: true, mode: 'point-cloud', point_count: 250000, point_cloud_path: pointCloudPath },
      final: { available: true, mode: 'point-cloud', point_count: 250000, point_cloud_path: pointCloudPath },
    },
  })
})

describe('ReconstructionIntelligencePanel point-cloud integration', () => {
  it('passes the current case ID to the protected point-cloud viewer', async () => {
    render(<ReconstructionIntelligencePanel caseId="CASE-DENSE" caseStatus="COMPLETED" />)

    const viewer = await screen.findByTestId('reconstruction-point-cloud-viewer')
    expect(viewer).toHaveAttribute('data-case-id', 'CASE-DENSE')
    expect(viewer).toHaveTextContent(pointCloudPath)
  })

  it('shows authenticated source-photo references beside a dense reconstruction without presenting them as 3D geometry', async () => {
    render(<ReconstructionIntelligencePanel caseDetails={{ images: [{ id: 'IMAGE-1', file_name: 'scene-wide.jpg' }, { id: 'IMAGE-2', file_name: 'scene-evidence.jpg' }] }} caseId="CASE-DENSE" caseStatus="COMPLETED" />)

    expect(await screen.findByText('Actual captured room and evidence')).toBeInTheDocument()
    expect(screen.getByText('scene-wide.jpg')).toBeInTheDocument()
    expect(screen.getByText('scene-evidence.jpg')).toBeInTheDocument()
    expect(screen.getByAltText('Source photograph 1: scene-wide.jpg')).toHaveAttribute('data-image-id', 'IMAGE-1')
    expect(screen.getByText(/not substituted for, or projected as, reconstructed 3D geometry/i)).toBeInTheDocument()
  })
})
