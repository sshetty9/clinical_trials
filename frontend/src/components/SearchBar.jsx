import { useId, useState } from 'react'

const DIGIT_COUNT = 8

// Accept "04368728", "NCT04368728" or "nct 0436 8728" pasted in; keep only the 8 digits.
function toDigits(raw) {
  return raw.toUpperCase().replace(/^\s*NCT/, '').replace(/\D/g, '').slice(0, DIGIT_COUNT)
}

export default function SearchBar({ onSearch, isLoading }) {
  const [digits, setDigits] = useState('')
  const inputId = useId()
  const hintId = useId()
  const isComplete = digits.length === DIGIT_COUNT
  const remaining = DIGIT_COUNT - digits.length

  function handleSubmit(event) {
    event.preventDefault()
    if (isComplete && !isLoading) onSearch(`NCT${digits}`)
  }

  return (
    <form className="search" role="search" onSubmit={handleSubmit}>
      <label className="search-label" htmlFor={inputId}>
        Find a trial by NCT ID
      </label>
      <div className="search-row">
        <div className="id-field">
          <span className="id-prefix" aria-hidden="true">
            NCT
          </span>
          <input
            id={inputId}
            className="id-input"
            inputMode="numeric"
            autoComplete="off"
            spellCheck={false}
            autoFocus
            value={digits}
            onChange={(event) => setDigits(toDigits(event.target.value))}
            aria-describedby={hintId}
          />
        </div>
        <button className="search-button" type="submit" disabled={!isComplete || isLoading}>
          {isLoading ? 'Searching…' : 'Search'}
        </button>
      </div>
      <p className="search-hint" id={hintId}>
        {digits.length > 0 && !isComplete
          ? `${remaining} more ${remaining === 1 ? 'digit' : 'digits'} to go.`
          : 'Type or paste the 8 digits after NCT, for example 04368728.'}
      </p>
    </form>
  )
}
