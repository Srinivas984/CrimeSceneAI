import { CASE_STATUS } from '../../constants/status'

export const casesPageData = {
  title: 'Cases',
  subtitle: 'Manage forensic investigations and evidence collections.',
  searchPlaceholder: 'Search by Case ID, title, or case description',
}

export const statusFilterOptions = ['All', CASE_STATUS.open, CASE_STATUS.processing, CASE_STATUS.completed, CASE_STATUS.archived, 'UPLOADED', 'DETECTING', 'RECONSTRUCTING', 'RECONSTRUCTION_FAILED']
export const sortOptions = ['Newest', 'Oldest', 'Case ID', 'Evidence Count']
export const caseTableColumns = ['Case ID', 'Title', 'Lead investigator', 'Created', 'Status', 'Evidence', 'Last updated', 'Actions']

export const newCaseFields = [
  { id: 'title', label: 'Case title', type: 'text', placeholder: 'Enter case title', required: true },
  { id: 'description', label: 'Description', type: 'textarea', placeholder: 'Record a concise case description' },
  { id: 'investigator', label: 'Lead investigator', type: 'text', placeholder: 'Name or investigator ID', required: true },
  { id: 'location', label: 'Location', type: 'text', placeholder: 'Scene location', required: true },
  { id: 'priority', label: 'Priority', type: 'select', options: ['Standard', 'Elevated', 'Urgent'], required: true },
]
