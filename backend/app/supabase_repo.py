"""Supabase access: verifies the signed-in user and reads internal trial metadata."""

import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import Client, create_client
from supabase.lib.client_options import SyncClientOptions
from supabase_auth.errors import AuthApiError, AuthInvalidJwtError, AuthSessionMissingError

# .env lives at the project root, two levels above this file. On Vercel there is no
# .env file and the variables come from the project settings instead.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

TABLE = "trials"

_anon_client: Client | None = None


class SupabaseError(Exception):
  """Supabase is misconfigured, unreachable, or the query failed."""


class InvalidSessionError(Exception):
  """The login token is missing, malformed, expired, or revoked."""


def _settings() -> tuple[str, str]:
  url = os.getenv("SUPABASE_URL")
  key = os.getenv("SUPABASE_ANON_KEY")
  if not url or not key:
    raise SupabaseError("Supabase is not configured: set SUPABASE_URL and SUPABASE_ANON_KEY")
  return url, key


def _create(options: SyncClientOptions | None = None) -> Client:
  url, key = _settings()
  try:
    return create_client(url, key, options)
  except Exception as exc:
    raise SupabaseError(f"Could not create Supabase client: {exc}") from exc


def _get_anon_client() -> Client:
  global _anon_client
  if _anon_client is None:
    _anon_client = _create()
  return _anon_client


def get_user_email(token: str) -> str:
  """Ask Supabase Auth who owns this token; raises InvalidSessionError if nobody valid does."""
  try:
    resp = _get_anon_client().auth.get_user(token)
  except (AuthInvalidJwtError, AuthSessionMissingError) as exc:
    raise InvalidSessionError(str(exc)) from exc
  except AuthApiError as exc:
    if exc.status in (401, 403):
      raise InvalidSessionError(str(exc)) from exc
    raise SupabaseError(f"Supabase Auth error: {exc}") from exc
  except SupabaseError:
    raise
  except Exception as exc:
    # Network failures etc. are an outage, not a bad login: keep them distinct.
    raise SupabaseError(f"Could not reach Supabase Auth: {exc}") from exc

  if resp is None or resp.user is None:
    raise InvalidSessionError("No user for this token")
  return resp.user.email or resp.user.id


def get_trial_meta(nct_id: str, token: str) -> dict | None:
  """Return {therapeutic_area, indication} for the trial, or None if it is not in the table.

  Queries as the signed-in user so Row Level Security only allows authenticated reads.
  A fresh client per call keeps one user's token from leaking into another request.
  """
  client = _create(SyncClientOptions(headers={"Authorization": f"Bearer {token}"}))
  try:
    resp = (
      client.table(TABLE)
      .select("therapeutic_area,indication")
      .eq("nct_id", nct_id)
      .limit(1)
      .execute()
    )
  except Exception as exc:
    raise SupabaseError(f"Supabase query failed: {exc}") from exc

  rows = resp.data or []
  if not rows:
    return None
  return {"therapeutic_area": rows[0].get("therapeutic_area"), "indication": rows[0].get("indication")}
