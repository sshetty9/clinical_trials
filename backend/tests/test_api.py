import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from app import ctgov, supabase_repo
from app.main import app

GOOD_TOKEN = "good-token"
# Signed-in client for most tests; anon_client for the login checks.
client = TestClient(app, headers={"Authorization": f"Bearer {GOOD_TOKEN}"})
anon_client = TestClient(app)

NCT = "NCT04368728"


def make_raw_study(nct_id=NCT, conditions=("COVID-19", "SARS-CoV-2 Infection")):
  return {
    "hasResults": True,
    "protocolSection": {
      "identificationModule": {"nctId": nct_id, "briefTitle": "Vaccine Study", "officialTitle": "A Phase 3 Study"},
      "statusModule": {
        "overallStatus": "COMPLETED",
        "startDateStruct": {"date": "2020-04-29"},
        "primaryCompletionDateStruct": {"date": "2023-02-10"},
      },
      "sponsorCollaboratorsModule": {
        "leadSponsor": {"name": "Acme Pharma"},
        "collaborators": [{"name": "Partner Co"}],
      },
      "descriptionModule": {"briefSummary": "Short summary."},
      "conditionsModule": {"conditions": list(conditions), "keywords": ["vaccine"]},
      "designModule": {
        "studyType": "INTERVENTIONAL",
        "phases": ["PHASE2", "PHASE3"],
        "enrollmentInfo": {"count": 47079},
        "designInfo": {"allocation": "RANDOMIZED", "maskingInfo": {"masking": "QUADRUPLE"}},
      },
      "armsInterventionsModule": {
        "armGroups": [{"label": "Vaccine", "type": "EXPERIMENTAL", "interventionNames": ["Biological: X"]}],
        "interventions": [{"type": "BIOLOGICAL", "name": "X"}],
      },
      "outcomesModule": {"primaryOutcomes": [{"measure": "Efficacy", "timeFrame": "2 years"}]},
      "eligibilityModule": {"eligibilityCriteria": "Adults", "sex": "ALL", "minimumAge": "12 Years", "healthyVolunteers": True},
      "contactsLocationsModule": {"locations": [{"facility": "Site A", "city": "Boston", "country": "United States"}] * 30},
    },
  }


@pytest.fixture
def fake_backends(monkeypatch):
  """Replace CT.gov and Supabase with in-memory fakes; tests tweak `state` as needed."""
  state = {
    "study": make_raw_study(),
    "meta": None,
    "study_error": None,
    "meta_error": None,
    "auth_error": None,
    "search_calls": [],
    "meta_tokens": [],
  }

  async def fake_get_study(nct_id):
    if state["study_error"]:
      raise state["study_error"]
    return state["study"]

  def fake_get_user_email(token):
    if state["auth_error"]:
      raise state["auth_error"]
    if token != GOOD_TOKEN:
      raise supabase_repo.InvalidSessionError("bad token")
    return "tester@example.com"

  def fake_get_meta(nct_id, token):
    state["meta_tokens"].append(token)
    if state["meta_error"]:
      raise state["meta_error"]
    return state["meta"]

  async def fake_search(term, exclude_nct_id, limit=20):
    state["search_calls"].append((term, exclude_nct_id))
    return [ctgov.summarize_study(make_raw_study("NCT00000001"))]

  monkeypatch.setattr(ctgov, "get_study", fake_get_study)
  monkeypatch.setattr(ctgov, "search_similar", fake_search)
  monkeypatch.setattr(supabase_repo, "get_trial_meta", fake_get_meta)
  monkeypatch.setattr(supabase_repo, "get_user_email", fake_get_user_email)
  return state


@pytest.mark.parametrize("path", [f"/api/trials/{NCT}", f"/api/trials/{NCT}/similar"])
def test_request_without_login_returns_401(fake_backends, path):
  resp = anon_client.get(path)
  assert resp.status_code == 401
  assert resp.json()["detail"] == "Sign in to use this app."
  assert fake_backends["meta_tokens"] == []


def test_request_with_invalid_token_returns_401(fake_backends):
  resp = anon_client.get(f"/api/trials/{NCT}", headers={"Authorization": "Bearer expired-or-fake"})
  assert resp.status_code == 401


def test_auth_outage_returns_502_not_401(fake_backends):
  fake_backends["auth_error"] = supabase_repo.SupabaseError("Could not reach Supabase Auth")
  resp = client.get(f"/api/trials/{NCT}")
  assert resp.status_code == 502
  assert "Supabase Auth" in resp.json()["detail"]


def test_users_token_is_used_for_database_lookup(fake_backends):
  client.get(f"/api/trials/{NCT}")
  assert fake_backends["meta_tokens"] == [GOOD_TOKEN]


def test_get_trial_returns_normalized_details_with_db_meta(fake_backends):
  fake_backends["meta"] = {"therapeutic_area": "Infectious Disease", "indication": "COVID-19"}
  resp = client.get(f"/api/trials/{NCT}")
  assert resp.status_code == 200
  body = resp.json()
  assert body["nct_id"] == NCT
  assert body["title"] == "Vaccine Study"
  assert body["phases"] == ["PHASE2", "PHASE3"]
  assert body["sponsor"] == "Acme Pharma"
  assert body["completion_date"] == "2023-02-10"
  assert body["design"]["masking"] == "QUADRUPLE"
  assert body["locations_count"] == 30
  assert len(body["locations"]) == ctgov.MAX_LOCATIONS
  assert body["ctgov_url"] == f"https://clinicaltrials.gov/study/{NCT}"
  assert body["db_meta"] == {"therapeutic_area": "Infectious Disease", "indication": "COVID-19"}


def test_get_trial_not_in_db_has_null_meta(fake_backends):
  resp = client.get(f"/api/trials/{NCT}")
  assert resp.status_code == 200
  assert resp.json()["db_meta"] is None


def test_lowercase_id_is_accepted(fake_backends):
  assert client.get("/api/trials/nct04368728").status_code == 200


@pytest.mark.parametrize("bad_id", ["abc", "NCT123", "NCT0436872X", "04368728"])
def test_invalid_id_returns_422(fake_backends, bad_id):
  resp = client.get(f"/api/trials/{bad_id}")
  assert resp.status_code == 422
  assert "NCT" in resp.json()["detail"]


def test_unknown_study_returns_404(fake_backends):
  fake_backends["study_error"] = ctgov.StudyNotFound(NCT)
  resp = client.get(f"/api/trials/{NCT}")
  assert resp.status_code == 404


def test_ctgov_failure_returns_502(fake_backends):
  fake_backends["study_error"] = ctgov.CtGovError("ClinicalTrials.gov returned HTTP 503")
  resp = client.get(f"/api/trials/{NCT}")
  assert resp.status_code == 502
  assert "503" in resp.json()["detail"]


def test_supabase_failure_returns_502(fake_backends):
  fake_backends["meta_error"] = supabase_repo.SupabaseError("Supabase is not configured")
  resp = client.get(f"/api/trials/{NCT}")
  assert resp.status_code == 502
  assert "Supabase" in resp.json()["detail"]


def test_similar_uses_supabase_indication(fake_backends):
  fake_backends["meta"] = {"therapeutic_area": "Infectious Disease", "indication": "COVID-19"}
  resp = client.get(f"/api/trials/{NCT}/similar")
  assert resp.status_code == 200
  body = resp.json()
  assert body["source"] == "supabase"
  assert body["search_term"] == "COVID-19"
  assert body["therapeutic_area"] == "Infectious Disease"
  assert fake_backends["search_calls"] == [("COVID-19", NCT)]
  assert body["results"][0]["nct_id"] == "NCT00000001"


def test_similar_falls_back_to_ctgov_conditions_when_not_in_db(fake_backends):
  resp = client.get(f"/api/trials/{NCT}/similar")
  body = resp.json()
  assert body["source"] == "ctgov_conditions"
  assert body["search_term"] == '"COVID-19" OR "SARS-CoV-2 Infection"'


def test_similar_with_no_term_returns_empty(fake_backends):
  fake_backends["study"] = make_raw_study(conditions=())
  body = client.get(f"/api/trials/{NCT}/similar").json()
  assert body["search_term"] is None
  assert body["results"] == []
  assert fake_backends["search_calls"] == []


def test_search_similar_excludes_input_trial_and_caps_results(monkeypatch):
  studies = [make_raw_study(NCT)] + [make_raw_study(f"NCT{i:08d}") for i in range(1, 25)]
  captured = {}

  async def fake_request(path, params=None):
    captured["params"] = params
    return httpx.Response(200, json={"studies": studies}, request=httpx.Request("GET", "https://x"))

  monkeypatch.setattr(ctgov, "_request", fake_request)
  results = asyncio.run(ctgov.search_similar("COVID-19", exclude_nct_id=NCT))

  assert len(results) == 20
  assert NCT not in [r["nct_id"] for r in results]
  assert captured["params"]["query.cond"] == "COVID-19"
  assert captured["params"]["pageSize"] == 21


@pytest.mark.parametrize("status_code", [400, 404])
def test_get_study_maps_400_and_404_to_study_not_found(monkeypatch, status_code):
  async def fake_request(path, params=None):
    return httpx.Response(status_code, request=httpx.Request("GET", "https://x"))

  monkeypatch.setattr(ctgov, "_request", fake_request)
  with pytest.raises(ctgov.StudyNotFound):
    asyncio.run(ctgov.get_study(NCT))


def test_normalize_study_handles_missing_sections():
  result = ctgov.normalize_study({"protocolSection": {"identificationModule": {"nctId": NCT}}})
  assert result["nct_id"] == NCT
  assert result["phases"] == []
  assert result["arms"] == []
  assert result["locations_count"] == 0
  assert result["eligibility"]["criteria"] is None
