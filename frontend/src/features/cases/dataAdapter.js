const formatDate = (value) => new Intl.DateTimeFormat('en-US', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(value))

export function createCaseRows(cases) {
  return cases.map((caseItem) => ({
    id: caseItem.id,
    title: caseItem.title,
    investigator: 'Not assigned',
    location: caseItem.description || 'No location recorded',
    created: formatDate(caseItem.created_at),
    status: caseItem.status,
    evidence: caseItem.image_count,
    updated: formatDate(caseItem.updated_at),
  }))
}
