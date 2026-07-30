import { CASE_STATUS } from '../../constants/status'

export const uploadPageData = {
  title: 'Upload Evidence',
  subtitle: 'Add photographs for reconstruction and forensic analysis.',
  acceptedFormats: 'PNG, JPEG, JPG',
  eligibilityNotice: 'Minimum 5 images required for 3D reconstruction.',
  minimumImageCount: 5,
}

export const activeCase = {
  id: 'CASE-2026-0142',
  title: 'Sundar Nagar residence',
  investigator: 'D. Mehra',
  evidenceCount: 38,
  status: CASE_STATUS.processing,
}

export const queueItems = [
  { id: 'IMG-0142-01', name: 'scene-overview-01.jpg', status: 'Queued' },
  { id: 'IMG-0142-02', name: 'entry-point-02.jpg', status: 'Ready' },
  { id: 'IMG-0142-03', name: 'living-room-03.jpg', status: 'Uploading' },
  { id: 'IMG-0142-04', name: 'evidence-table-04.jpg', status: 'Complete' },
  { id: 'IMG-0142-05', name: 'rear-window-05.jpg', status: 'Failed' },
]
