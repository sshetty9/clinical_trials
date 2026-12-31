import asyncio
import re

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import ctgov, supabase_repo
from app.models import SimilarResponse, TrialDetails

NCT_ID_PATTERN = re.compile(r"^NCT\d{8}$")

app = FastAPI(title="Clinical Trial Comparator API")

# The Vite dev server normally proxies /api, but allow direct calls from it too.
app.add_middleware(
  CORSMiddleware,
  allow_origins=["http://localhost:5173"],
  allow_methods=["GET"],
  allow_headers=["*"],
)


def _validate_nct_id(nct_id: str) -> str:
  cleaned = nct_id.strip().upper()
  if not NCT_ID_PATTERN.match(cleaned):
    raise HTTPException(status_code=422, detail="NCT ID must look like NCT followed by 8 digits, e.g. NCT04368728")
  return cleaned


async def _fetch_study(nct_id: str) -> dict:
  try:
    return await ctgov.get_study(nct_id)
  except ctgov.StudyNotFound:
    raise HTTPException(status_code=404, detail=f"No trial found on ClinicalTrials.gov for {nct_id}")
  except ctgov.CtGovError as exc:
    raise HTTPException(status_code=502, detail=str(exc))


SIGN_IN_MESSAGE = "Sign in to use this app."
bearer_scheme = HTTPBearer(auto_error=False)


async def require_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)) -> str:
  """Reject requests without a valid Supabase login; return the token for RLS-scoped queries."""
  if credentials is None or not credentials.credentials:
    raise HTTPException(status_code=401, detail=SIGN_IN_MESSAGE, headers={"WWW-Authenticate": "Bearer"})
  token = credentials.credentials
  try:
    await asyncio.to_thread(supabase_repo.get_user_email, token)
  except supabase_repo.InvalidSessionError:
    raise HTTPException(status_code=401, detail=SIGN_IN_MESSAGE, headers={"WWW-Authenticate": "Bearer"})
  except supabase_repo.SupabaseError as exc:
    raise HTTPException(status_code=502, detail=str(exc))
  return token


async def _fetch_meta(nct_id: str, token: str) -> dict | None:
  try:
    # The Supabase client is synchronous; run it off the event loop.
    return await asyncio.to_thread(supabase_repo.get_trial_meta, nct_id, token)
  except supabase_repo.SupabaseError as exc:
    raise HTTPException(status_code=502, detail=str(exc))


@app.get("/api/trials/{nct_id}", response_model=TrialDetails)
async def get_trial(nct_id: str, token: str = Depends(require_user)):
  nct_id = _validate_nct_id(nct_id)
  raw, meta = await asyncio.gather(_fetch_study(nct_id), _fetch_meta(nct_id, token))
  return TrialDetails(**ctgov.normalize_study(raw), db_meta=meta)


@app.get("/api/trials/{nct_id}/similar", response_model=SimilarResponse)
async def get_similar_trials(nct_id: str, token: str = Depends(require_user)):
  nct_id = _validate_nct_id(nct_id)
  meta = await _fetch_meta(nct_id, token)

  if meta and meta.get("indication"):
    source = "supabase"
    term = meta["indication"]
  else:
    # Not in our DB (or no indication recorded): use the trial's own listed conditions.
    source = "ctgov_conditions"
    conditions = ctgov.normalize_study(await _fetch_study(nct_id))["conditions"]
    term = " OR ".join(f'"{c.replace(chr(34), "")}"' for c in conditions) or None

  therapeutic_area = meta.get("therapeutic_area") if meta else None
  if not term:
    return SimilarResponse(source=source, search_term=None, therapeutic_area=therapeutic_area, results=[])

  try:
    results = await ctgov.search_similar(term, exclude_nct_id=nct_id)
  except ctgov.CtGovError as exc:
    raise HTTPException(status_code=502, detail=str(exc))

  return SimilarResponse(source=source, search_term=term, therapeutic_area=therapeutic_area, results=results)
