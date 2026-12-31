import { NOT_LISTED, formatDate, formatNumber, formatPhases } from '../format.js'
import StatusBadge from './StatusBadge.jsx'

function MatchBasis({ data, inDatabase }) {
  const term = <strong>{data.search_term}</strong>

  if (data.source === 'supabase') {
    return (
      <p className="similar-basis">
        Matched on the indication {term} from your database
        {data.therapeutic_area && <> (therapeutic area: {data.therapeutic_area})</>}.
      </p>
    )
  }
  const reason = inDatabase
    ? 'Your database has no indication for this trial'
    : "This trial isn't in your database"
  if (!data.search_term) {
    return <p className="similar-basis">{reason}, and it lists no conditions on ClinicalTrials.gov, so there's nothing to match on.</p>
  }
  return (
    <p className="similar-basis">
      {reason}, so these are matched on its ClinicalTrials.gov conditions: {term}.
    </p>
  )
}

export default function SimilarTrials({ state, inDatabase }) {
  const { status, data, error } = state

  return (
    <section className="similar" aria-labelledby="similar-heading">
      <h2 id="similar-heading">Similar trials</h2>

      {status === 'loading' && (
        <p className="status-line" role="status">
          Finding similar trials on ClinicalTrials.gov…
        </p>
      )}

      {status === 'error' && (
        <p className="notice notice-error" role="alert">
          Couldn't load similar trials. {error}
        </p>
      )}

      {status === 'ok' && (
        <>
          <MatchBasis data={data} inDatabase={inDatabase} />
          {data.search_term && data.results.length === 0 && (
            <p className="muted">No other trials on ClinicalTrials.gov matched.</p>
          )}
          {data.results.length > 0 && (
            <>
              <div className="table-wrap">
                <table className="data-table similar-table">
                  <thead>
                    <tr>
                      <th scope="col">Trial</th>
                      <th scope="col">Status</th>
                      <th scope="col">Phase</th>
                      <th scope="col">Lead sponsor</th>
                      <th scope="col">Start date</th>
                      <th scope="col" className="numeric">
                        Enrollment
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.map((result) => (
                      <tr key={result.nct_id}>
                        <td className="trial-cell">
                          <a href={result.ctgov_url} target="_blank" rel="noopener noreferrer">
                            {result.nct_id}
                          </a>
                          <span className="trial-cell-title">{result.title ?? NOT_LISTED}</span>
                        </td>
                        <td>
                          <StatusBadge status={result.status} />
                        </td>
                        <td>{formatPhases(result.phases)}</td>
                        <td>{result.sponsor ?? NOT_LISTED}</td>
                        <td className="nowrap">{formatDate(result.start_date)}</td>
                        <td className="numeric">{formatNumber(result.enrollment)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="muted table-note">
                Showing {data.results.length} {data.results.length === 1 ? 'trial' : 'trials'}, any status.
              </p>
            </>
          )}
        </>
      )}
    </section>
  )
}
