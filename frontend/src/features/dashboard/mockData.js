export const dashboardHeader = {
  title: 'Dashboard',
  subtitle: 'Operational overview of active forensic investigations.',
  date: '29 July 2026',
  status: 'System operational',
}

export const statistics = [
  { label: 'Total cases', value: '128', detail: '+8 this month', icon: '□' },
  { label: 'Processing', value: '06', detail: '2 require review', icon: '◌' },
  { label: 'Reconstructed', value: '84', detail: '65.6% of total', icon: '◇' },
  { label: 'Reports generated', value: '72', detail: '5 issued this week', icon: '▤' },
]

export const recentCases = [
  { id: 'CASE-2026-0142', name: 'Sundar Nagar residence', created: '29 Jul 2026', status: CASE_STATUS.processing, evidenceCount: '38' },
  { id: 'CASE-2026-0138', name: 'Sector 17 office', created: '27 Jul 2026', status: CASE_STATUS.completed, evidenceCount: '24' },
  { id: 'CASE-2026-0131', name: 'East railway quarters', created: '24 Jul 2026', status: CASE_STATUS.pending, evidenceCount: '17' },
  { id: 'CASE-2026-0124', name: 'Lakeview warehouse', created: '19 Jul 2026', status: CASE_STATUS.archived, evidenceCount: '53' },
]

export const reconstructionProgress = [
  { id: 'CASE-2026-0142', progress: 68, remaining: '12 min remaining', status: 'Point cloud generation' },
  { id: 'CASE-2026-0140', progress: 42, remaining: '26 min remaining', status: 'Image alignment' },
  { id: 'CASE-2026-0139', progress: 91, remaining: '4 min remaining', status: 'Mesh verification' },
]

export const activityItems = [
  { time: '11:42', event: 'Evidence uploaded', detail: 'CASE-2026-0142 · 12 source images' },
  { time: '10:18', event: 'Object detection completed', detail: 'CASE-2026-0138 · 7 objects identified' },
  { time: '09:56', event: 'Reconstruction started', detail: 'CASE-2026-0140 · 46 calibrated images' },
  { time: 'Yesterday', event: 'Report generated', detail: 'CASE-2026-0131 · Evidence summary' },
  { time: 'Yesterday', event: 'Case archived', detail: 'CASE-2026-0124 · Review complete' },
]

export const systemServices = [
  { name: 'FastAPI', health: 'Operational', state: 'healthy' },
  { name: 'SQLite', health: 'Available', state: 'healthy' },
  { name: 'YOLO', health: 'Model loaded', state: 'healthy' },
  { name: 'COLMAP', health: 'Queue active', state: 'processing' },
  { name: 'Open3D', health: 'Operational', state: 'healthy' },
]
import { CASE_STATUS } from '../../constants/status'
