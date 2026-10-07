const formatDate = (value) => new Intl.DateTimeFormat('en-US', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(value))

const mapStatusToProgress = (status) => {
  if (['COMPLETED', 'COMPLETED_WITH_WARNINGS'].includes(status)) return 100
  if (status === 'RECONSTRUCTING') return 65
  if (status === 'DETECTING') return 35
  return 0
}

export function createDashboardData(cases, health) {
  const processingCases = cases.filter((caseItem) => ['DETECTING', 'RECONSTRUCTING'].includes(caseItem.status))
  const reconstructedCases = cases.filter((caseItem) => ['COMPLETED', 'COMPLETED_WITH_WARNINGS'].includes(caseItem.status))

  return {
    header: {
      title: 'Dashboard',
      subtitle: 'Operational overview of active forensic investigations.',
      date: new Intl.DateTimeFormat('en-US', { day: '2-digit', month: 'long', year: 'numeric' }).format(new Date()),
      status: health.status === 'healthy' ? 'System operational' : 'System attention required',
    },
    statistics: [
      { label: 'Total cases', value: String(cases.length), detail: 'Live case registry', icon: '□' },
      { label: 'Processing', value: String(processingCases.length).padStart(2, '0'), detail: 'Detection or reconstruction active', icon: '◌' },
      { label: 'Reconstructed', value: String(reconstructedCases.length), detail: 'Completed reconstruction records', icon: '◇' },
      { label: 'Reports generated', value: '—', detail: 'Report history is not persisted', icon: '▤' },
    ],
    recentCases: cases.slice(0, 4).map((caseItem) => ({
      id: caseItem.id,
      name: caseItem.title,
      created: formatDate(caseItem.created_at),
      status: caseItem.status,
      evidenceCount: String(caseItem.image_count),
    })),
    reconstructionProgress: processingCases.slice(0, 3).map((caseItem) => ({
      id: caseItem.id,
      progress: mapStatusToProgress(caseItem.status),
      remaining: 'Live status',
      status: caseItem.status.replaceAll('_', ' ').toLowerCase(),
    })),
    activityItems: cases.slice(0, 5).map((caseItem) => ({
      id: caseItem.id,
      time: formatDate(caseItem.updated_at),
      event: 'Case record updated',
      detail: `${caseItem.id} · ${caseItem.status.replaceAll('_', ' ').toLowerCase()}`,
    })),
    systemServices: [
      {
        name: 'FastAPI',
        health: health.status === 'healthy' ? 'Operational' : 'Unavailable',
        state: health.status === 'healthy' ? 'healthy' : 'processing',
      },
      {
        name: 'SQLite',
        health: `${cases.length} live case records`,
        state: 'healthy',
      },
      {
        name: 'YOLO',
        health: cases.some((caseItem) => caseItem.image_count > 0) ? 'Evidence pipeline available' : 'No evidence submitted',
        state: 'healthy',
      },
      {
        name: 'COLMAP',
        health: cases.some((caseItem) => caseItem.status === 'RECONSTRUCTING') ? 'Reconstruction active' : 'Ready',
        state: cases.some((caseItem) => caseItem.status === 'RECONSTRUCTING') ? 'processing' : 'healthy',
      },
      {
        name: 'Reports',
        health: 'Case reports available',
        state: 'healthy',
      },
    ],
  }
}
