import { useEffect, useState } from 'react'
import './App.css'
import { setSessionExpiredHandler } from './api.js'
import LoginForm from './components/LoginForm.jsx'
import TrialSearch from './components/TrialSearch.jsx'
import { supabase, supabaseConfigError } from './supabaseClient.js'

export default function App() {
  const [session, setSession] = useState(null)
  const [authReady, setAuthReady] = useState(false)
  const [loginNotice, setLoginNotice] = useState(null)

  useEffect(() => {
    if (!supabase) return undefined
    // Fires once right away with the stored session (INITIAL_SESSION), then on every sign-in/out.
    const { data } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession)
      setAuthReady(true)
    })
    setSessionExpiredHandler(async () => {
      setLoginNotice('Your session expired. Sign in again.')
      await supabase.auth.signOut()
    })
    return () => data.subscription.unsubscribe()
  }, [])

  async function handleSignOut() {
    setLoginNotice(null)
    await supabase.auth.signOut()
  }

  let content
  if (supabaseConfigError) {
    content = (
      <p className="notice notice-error" role="alert">
        {supabaseConfigError}
      </p>
    )
  } else if (!authReady) {
    content = (
      <p className="status-line" role="status">
        Checking sign-in…
      </p>
    )
  } else if (!session) {
    content = <LoginForm notice={loginNotice} />
  } else {
    // Keyed by user so a different sign-in never sees the previous user's results.
    content = <TrialSearch key={session.user.id} />
  }

  return (
    <div className="page">
      <header className="masthead">
        <h1 className="wordmark">Clinical Trial Comparator</h1>
        <p className="masthead-note">Your trial records next to what ClinicalTrials.gov publishes</p>
        {session && (
          <div className="masthead-user">
            <span className="masthead-email">{session.user.email}</span>
            <button className="link-button" type="button" onClick={handleSignOut}>
              Sign out
            </button>
          </div>
        )}
      </header>

      <main>{content}</main>
    </div>
  )
}
