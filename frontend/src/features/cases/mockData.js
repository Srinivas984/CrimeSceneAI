import { CASE_STATUS } from '../../constants/status'

export const casesPageData = {
  title: 'Cases',
  subtitle: 'Manage forensic investigations and evidence collections.',
  searchPlaceholder: 'Search by Case ID, title, lead investigator, or location',
}

export const statusFilterOptions = ['All', CASE_STATUS.open, CASE_STATUS.processing, CASE_STATUS.completed, CASE_STATUS.archived]
export const sortOptions = ['Newest', 'Oldest', 'Case ID', 'Evidence Count']
export const caseTableColumns = ['Case ID', 'Title', 'Lead investigator', 'Created', 'Status', 'Evidence', 'Last updated', 'Actions']

export const cases = [
  { id: 'CASE-2026-0142', title: 'Sundar Nagar residence', investigator: 'D. Mehra', location: 'Sundar Nagar, Delhi', created: '29 Jul 2026', status: CASE_STATUS.processing, evidence: 38, updated: '11:42 today' },
  { id: 'CASE-2026-0138', title: 'Sector 17 office', investigator: 'R. Bhatia', location: 'Chandigarh', created: '27 Jul 2026', status: CASE_STATUS.completed, evidence: 24, updated: '10:18 today' },
  { id: 'CASE-2026-0131', title: 'East railway quarters', investigator: 'P. Rao', location: 'New Delhi', created: '24 Jul 2026', status: CASE_STATUS.open, evidence: 17, updated: 'Yesterday' },
  { id: 'CASE-2026-0124', title: 'Lakeview warehouse', investigator: 'A. Kapoor', location: 'Gurugram', created: '19 Jul 2026', status: CASE_STATUS.archived, evidence: 53, updated: '25 Jul 2026' },
  { id: 'CASE-2026-0119', title: 'Westgate apartment', investigator: 'S. Iyer', location: 'Noida', created: '15 Jul 2026', status: CASE_STATUS.processing, evidence: 31, updated: '23 Jul 2026' },
]

export const newCaseFields = [
  { id: 'title', label: 'Case title', type: 'text', placeholder: 'Enter case title', required: true },
  { id: 'description', label: 'Description', type: 'textarea', placeholder: 'Record a concise case description' },
  { id: 'investigator', label: 'Lead investigator', type: 'text', placeholder: 'Name or investigator ID', required: true },
  { id: 'location', label: 'Location', type: 'text', placeholder: 'Scene location', required: true },
  { id: 'priority', label: 'Priority', type: 'select', options: ['Standard', 'Elevated', 'Urgent'], required: true },
]
