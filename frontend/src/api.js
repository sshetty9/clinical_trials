import { supabase } from './supabaseClient.js'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

let onSessionExpired = null

// App registers this so an expired or revoked login sends the user back to the sign-in form.
export function setSessionExpiredHandler(handler) {
  onSessionExpired = handler
}

async function authHeaders() {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function getJson(url) {
  let response
  try {
    response = await fetch(url, { headers: await authHeaders() })
  } catch {
    throw new ApiError("Couldn't reach the server. Check your connection and try again.", 0)
  }

  let body = null
  try {
    body = await response.json()
  } catch {
    // Non-JSON body (e.g. the dev proxy's own error page); handled below.
  }

  if (response.status === 401) {
    await onSessionExpired?.()
    throw new ApiError('Your session expired. Sign in again.', 401)
  }

  if (!response.ok) {
    if (body?.detail) {
      const detail = Array.isArray(body.detail) ? body.detail.map((d) => d.msg).join('; ') : body.detail
      throw new ApiError(detail, response.status)
    }
    if (response.status >= 500) {
      throw new ApiError(
        `The server didn't respond (HTTP ${response.status}). Try again in a minute.`,
        response.status,
      )
    }
    throw new ApiError(`Request failed with HTTP ${response.status}.`, response.status)
  }
  return body
}

export async function fetchTrial(nctId) {
  return getJson(`/api/trials/${encodeURIComponent(nctId)}`)
}

export async function fetchSimilarTrials(nctId) {
  return getJson(`/api/trials/${encodeURIComponent(nctId)}/similar`)
}
