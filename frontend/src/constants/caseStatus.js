export const COMPLETED_CASE_STATUSES = new Set(['COMPLETED', 'COMPLETED_WITH_WARNINGS'])

export const isCompletedCase = (status) => COMPLETED_CASE_STATUSES.has(status)
