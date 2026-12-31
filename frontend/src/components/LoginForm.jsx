import { useState } from 'react'
import { supabase } from '../supabaseClient.js'

export default function LoginForm({ notice }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)
    setIsSubmitting(true)
    const { error: signInError } = await supabase.auth.signInWithPassword({ email: email.trim(), password })
    setIsSubmitting(false)
    if (!signInError) return // onAuthStateChange in App swaps to the search screen.
    setError(
      signInError.code === 'invalid_credentials'
        ? 'Email or password is incorrect.'
        : `Couldn't sign in: ${signInError.message}`,
    )
  }

  return (
    <form className="login" onSubmit={handleSubmit}>
      <h2 className="login-title">Sign in</h2>
      <p className="login-intro">Accounts are created by your admin. Ask them if you need access.</p>

      {notice && (
        <p className="notice notice-info" role="status">
          {notice}
        </p>
      )}

      <div className="field">
        <label htmlFor="login-email">Email</label>
        <input
          id="login-email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
      </div>
      <div className="field">
        <label htmlFor="login-password">Password</label>
        <input
          id="login-password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
      </div>

      {error && (
        <p className="notice notice-error" role="alert">
          {error}
        </p>
      )}

      <button className="search-button" type="submit" disabled={isSubmitting}>
        {isSubmitting ? 'Signing in…' : 'Sign in'}
      </button>
    </form>
  )
}
