import {
  NOT_LISTED,
  cleanText,
  formatAgeRange,
  formatDate,
  formatHealthyVolunteers,
  formatNumber,
  formatPhases,
  humanize,
} from '../format.js'
import StatusBadge from './StatusBadge.jsx'

function FactList({ facts, className = 'facts' }) {
  return (
    <dl className={className}>
      {facts.map(([label, value]) => (
        <div className="fact" key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function Section({ title, meta, defaultOpen = false, children }) {
  return (
    <details className="section" open={defaultOpen}>
      <summary>
        <span className="section-title">{title}</span>
        {meta && <span className="section-meta">{meta}</span>}
      </summary>
      <div className="section-body">{children}</div>
    </details>
  )
}

function Prose({ text }) {
  return text ? <p className="prose">{cleanText(text)}</p> : <p className="muted">{NOT_LISTED}</p>
}

function DatabasePanel({ dbMeta }) {
  return (
    <aside className="db-panel" aria-labelledby="db-panel-heading">
      <h3 id="db-panel-heading">In your database</h3>
      {dbMeta ? (
        <FactList
          className="facts facts-stacked"
          facts={[
            ['Therapeutic area', dbMeta.therapeutic_area ?? NOT_LISTED],
            ['Indication', dbMeta.indication ?? NOT_LISTED],
          ]}
        />
      ) : (
        <p className="db-panel-empty">
          This trial isn't in your Supabase trials table, so similar trials are matched on its ClinicalTrials.gov
          conditions instead.
        </p>
      )}
    </aside>
  )
}

function OutcomeList({ title, outcomes }) {
  if (!outcomes.length) return null
  return (
    <>
      <h4>{title}</h4>
      <ol className="outcomes">
        {outcomes.map((outcome, index) => (
          <li key={index}>
            <span className="outcome-measure">{outcome.measure}</span>
            {outcome.time_frame && <span className="muted"> Time frame: {outcome.time_frame}</span>}
          </li>
        ))}
      </ol>
    </>
  )
}

export default function TrialDetails({ trial }) {
  const facts = [
    ['Status', <StatusBadge key="status" status={trial.status} />],
    ['Phase', formatPhases(trial.phases)],
    ['Study type', humanize(trial.study_type) ?? NOT_LISTED],
    ['Lead sponsor', trial.sponsor ?? NOT_LISTED],
    ['Enrollment', formatNumber(trial.enrollment)],
    ['Start date', formatDate(trial.start_date)],
    ['Completion date', formatDate(trial.completion_date)],
    ['Results posted', trial.has_results ? 'Yes' : 'No'],
  ]
  if (trial.collaborators.length) facts.push(['Collaborators', trial.collaborators.join(', ')])

  const { design, eligibility } = trial
  const hiddenLocations = trial.locations_count - trial.locations.length

  return (
    <article className="trial" aria-labelledby="trial-title">
      <div className="trial-header">
        <div>
          <p className="trial-id">
            {trial.nct_id}
            <a className="external-link" href={trial.ctgov_url} target="_blank" rel="noopener noreferrer">
              View on ClinicalTrials.gov
            </a>
          </p>
          <h2 className="trial-title" id="trial-title">
            {trial.title}
          </h2>
          {trial.official_title && trial.official_title !== trial.title && (
            <p className="trial-official-title">{trial.official_title}</p>
          )}
        </div>
        <DatabasePanel dbMeta={trial.db_meta} />
      </div>

      <FactList facts={facts} />

      <div className="sections">
        <Section title="Summary" defaultOpen>
          <Prose text={trial.brief_summary} />
          {trial.detailed_description && (
            <>
              <h4>Detailed description</h4>
              <Prose text={trial.detailed_description} />
            </>
          )}
        </Section>

        <Section
          title="Conditions and keywords"
          meta={`${trial.conditions.length} conditions, ${trial.keywords.length} keywords`}
        >
          <h4>Conditions</h4>
          {trial.conditions.length ? (
            <ul className="tags">
              {trial.conditions.map((condition) => <li key={condition}>{condition}</li>)}
            </ul>
          ) : (
            <p className="muted">{NOT_LISTED}</p>
          )}
          <h4>Keywords</h4>
          {trial.keywords.length ? (
            <ul className="tags">
              {trial.keywords.map((keyword) => <li key={keyword}>{keyword}</li>)}
            </ul>
          ) : (
            <p className="muted">{NOT_LISTED}</p>
          )}
        </Section>

        <Section title="Design">
          <FactList
            facts={[
              ['Allocation', humanize(design.allocation) ?? NOT_LISTED],
              ['Intervention model', humanize(design.intervention_model) ?? NOT_LISTED],
              ['Primary purpose', humanize(design.primary_purpose) ?? NOT_LISTED],
              ['Masking', humanize(design.masking) ?? NOT_LISTED],
            ]}
          />
        </Section>

        <Section
          title="Arms and interventions"
          meta={`${trial.arms.length} arms, ${trial.interventions.length} interventions`}
        >
          <h4>Interventions</h4>
          {trial.interventions.length ? (
            <ul className="plain-list">
              {trial.interventions.map((intervention, index) => (
                <li key={index}>
                  <span className="list-label">{humanize(intervention.type)}</span> {intervention.name}
                  {intervention.description && <p className="prose muted">{intervention.description}</p>}
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">{NOT_LISTED}</p>
          )}
          <h4>Arms</h4>
          {trial.arms.length ? (
            <ul className="plain-list">
              {trial.arms.map((arm, index) => (
                <li key={index}>
                  <span className="list-label">{humanize(arm.type) ?? 'Arm'}</span> {arm.label}
                  {arm.description && <p className="prose muted">{arm.description}</p>}
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">{NOT_LISTED}</p>
          )}
        </Section>

        <Section
          title="Outcome measures"
          meta={`${trial.primary_outcomes.length} primary, ${trial.secondary_outcomes.length} secondary`}
        >
          {!trial.primary_outcomes.length && !trial.secondary_outcomes.length && (
            <p className="muted">{NOT_LISTED}</p>
          )}
          <OutcomeList title="Primary" outcomes={trial.primary_outcomes} />
          <OutcomeList title="Secondary" outcomes={trial.secondary_outcomes} />
        </Section>

        <Section title="Eligibility">
          <FactList
            facts={[
              ['Sex', humanize(eligibility.sex) ?? NOT_LISTED],
              ['Ages', formatAgeRange(eligibility.min_age, eligibility.max_age)],
              ['Healthy volunteers', formatHealthyVolunteers(eligibility.healthy_volunteers)],
            ]}
          />
          <h4>Criteria</h4>
          <Prose text={eligibility.criteria} />
        </Section>

        <Section title="Locations" meta={`${formatNumber(trial.locations_count)} sites`}>
          {trial.locations.length ? (
            <>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">Facility</th>
                      <th scope="col">City</th>
                      <th scope="col">Country</th>
                      <th scope="col">Recruitment</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trial.locations.map((location, index) => (
                      <tr key={index}>
                        <td>{location.facility ?? NOT_LISTED}</td>
                        <td>{[location.city, location.state].filter(Boolean).join(', ') || NOT_LISTED}</td>
                        <td>{location.country ?? NOT_LISTED}</td>
                        <td>{humanize(location.status) ?? NOT_LISTED}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {hiddenLocations > 0 && (
                <p className="muted table-note">
                  Showing the first {trial.locations.length} of {formatNumber(trial.locations_count)} sites.{' '}
                  <a href={trial.ctgov_url} target="_blank" rel="noopener noreferrer">
                    See every site on ClinicalTrials.gov
                  </a>
                </p>
              )}
            </>
          ) : (
            <p className="muted">No locations listed.</p>
          )}
        </Section>
      </div>
    </article>
  )
}
