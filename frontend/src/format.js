// ClinicalTrials.gov returns enum codes (e.g. ACTIVE_NOT_RECRUITING); these turn them into readable text.

export const NOT_LISTED = 'Not listed'

const STATUS_LABELS = {
  RECRUITING: 'Recruiting',
  NOT_YET_RECRUITING: 'Not yet recruiting',
  ENROLLING_BY_INVITATION: 'Enrolling by invitation',
  ACTIVE_NOT_RECRUITING: 'Active, not recruiting',
  COMPLETED: 'Completed',
  SUSPENDED: 'Suspended',
  TERMINATED: 'Terminated',
  WITHDRAWN: 'Withdrawn',
  UNKNOWN: 'Unknown status',
}

// Tone groups statuses by what they mean for a reader: still enrolling, running, finished, stopped early.
const STATUS_TONES = {
  RECRUITING: 'open',
  NOT_YET_RECRUITING: 'open',
  ENROLLING_BY_INVITATION: 'open',
  ACTIVE_NOT_RECRUITING: 'active',
  COMPLETED: 'done',
  SUSPENDED: 'stopped',
  TERMINATED: 'stopped',
  WITHDRAWN: 'stopped',
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export function humanize(code) {
  if (!code) return null
  const text = code.toLowerCase().replace(/_/g, ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

export function statusLabel(status) {
  return STATUS_LABELS[status] ?? humanize(status) ?? NOT_LISTED
}

export function statusTone(status) {
  return STATUS_TONES[status] ?? 'unknown'
}

export function formatPhases(phases) {
  if (!phases?.length) return NOT_LISTED
  return phases
    .map((phase) => (phase === 'NA' ? 'Not applicable' : phase.replace('EARLY_PHASE', 'Early phase ').replace('PHASE', 'Phase ')))
    .join(' / ')
}

// CT.gov dates are "YYYY-MM-DD" or "YYYY-MM"; format by hand to avoid time-zone shifts from Date parsing.
export function formatDate(value) {
  if (!value) return NOT_LISTED
  const [year, month, day] = value.split('-')
  if (!month) return year
  const monthName = MONTHS[Number(month) - 1]
  return day ? `${monthName} ${Number(day)}, ${year}` : `${monthName} ${year}`
}

export function formatNumber(value) {
  return value == null ? NOT_LISTED : value.toLocaleString('en-US')
}

export function formatAgeRange(minAge, maxAge) {
  if (minAge && maxAge) return `${minAge} to ${maxAge}`
  if (minAge) return `${minAge} and older`
  if (maxAge) return `Up to ${maxAge}`
  return 'No age limits listed'
}

// CT.gov free text is Markdown-escaped (e.g. "\[", "\>", "\*"); drop the backslashes for display.
export function cleanText(text) {
  return text ? text.replace(/\\([\\[\]()*_>#<.\-+!`{}|~])/g, '$1') : text
}

export function formatHealthyVolunteers(value) {
  if (value == null) return NOT_LISTED
  return value ? 'Accepted' : 'Not accepted'
}
