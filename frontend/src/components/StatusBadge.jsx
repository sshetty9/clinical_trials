import { statusLabel, statusTone } from '../format.js'

export default function StatusBadge({ status }) {
  return <span className={`status-badge status-${statusTone(status)}`}>{statusLabel(status)}</span>
}
