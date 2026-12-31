import { useRef, useState } from 'react'
import { fetchSimilarTrials, fetchTrial } from '../api.js'
import SearchBar from './SearchBar.jsx'
import SimilarTrials from './SimilarTrials.jsx'
import TrialDetails from './TrialDetails.jsx'

const IDLE = { status: 'idle', data: null, error: null }
const LOADING = { status: 'loading', data: null, error: null }

export default function TrialSearch() {
  const [trial, setTrial] = useState(IDLE)
  const [similar, setSimilar] = useState(IDLE)
  const [searchedId, setSearchedId] = useState(null)
  // Ignore responses from an older search if the user has searched again since.
  const latestSearch = useRef(0)

  async function handleSearch(nctId) {
    const searchNumber = ++latestSearch.current
    const isCurrent = () => searchNumber === latestSearch.current

    setSearchedId(nctId)
    setTrial(LOADING)
    setSimilar(IDLE)

    try {
      const data = await fetchTrial(nctId)
      if (!isCurrent()) return
      setTrial({ status: 'ok', data, error: null })
    } catch (err) {
      if (isCurrent()) setTrial({ status: 'error', data: null, error: err.message })
      return
    }

    setSimilar(LOADING)
    try {
      const data = await fetchSimilarTrials(nctId)
      if (isCurrent()) setSimilar({ status: 'ok', data, error: null })
    } catch (err) {
      if (isCurrent()) setSimilar({ status: 'error', data: null, error: err.message })
    }
  }

  return (
    <>
      <SearchBar onSearch={handleSearch} isLoading={trial.status === 'loading'} />

      {trial.status === 'loading' && (
        <p className="status-line" role="status">
          Loading {searchedId} from ClinicalTrials.gov…
        </p>
      )}

      {trial.status === 'error' && (
        <p className="notice notice-error" role="alert">
          {trial.error}
        </p>
      )}

      {trial.status === 'ok' && (
        <>
          <TrialDetails trial={trial.data} />
          <SimilarTrials state={similar} inDatabase={Boolean(trial.data.db_meta)} />
        </>
      )}
    </>
  )
}
