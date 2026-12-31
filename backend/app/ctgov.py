"""Client for the public ClinicalTrials.gov API v2 (no key required)."""

import httpx

BASE_URL = "https://clinicaltrials.gov/api/v2"
STUDY_URL = "https://clinicaltrials.gov/study/{nct_id}"
TIMEOUT_SECONDS = 15.0
HEADERS = {"User-Agent": "clinicaltrial-comparator/0.1", "Accept": "application/json"}
MAX_LOCATIONS = 25

# Only the fields the similar-trials table shows, to keep search responses small.
SIMILAR_FIELDS = ",".join([
  "NCTId",
  "BriefTitle",
  "OverallStatus",
  "Phase",
  "Condition",
  "LeadSponsorName",
  "StartDate",
  "EnrollmentCount",
])


class CtGovError(Exception):
  """ClinicalTrials.gov could not be reached or returned an unexpected response."""


class StudyNotFound(Exception):
  """No study exists for the given NCT ID."""


async def _request(path: str, params: dict | None = None) -> httpx.Response:
  try:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_SECONDS, headers=HEADERS) as client:
      return await client.get(path, params=params)
  except httpx.HTTPError as exc:
    raise CtGovError(f"Could not reach ClinicalTrials.gov: {exc}") from exc


def _parse_json(resp: httpx.Response) -> dict:
  if resp.status_code != 200:
    raise CtGovError(f"ClinicalTrials.gov returned HTTP {resp.status_code}")
  try:
    return resp.json()
  except ValueError as exc:
    raise CtGovError("ClinicalTrials.gov returned invalid JSON") from exc


async def get_study(nct_id: str) -> dict:
  resp = await _request(f"/studies/{nct_id}")
  # CT.gov answers 400 ("incorrect format") for some IDs that pass our NCT######## check,
  # e.g. NCT00000000; either way no such trial exists.
  if resp.status_code in (400, 404):
    raise StudyNotFound(nct_id)
  return _parse_json(resp)


async def search_similar(term: str, exclude_nct_id: str, limit: int = 20) -> list[dict]:
  # Ask for one extra so the list is still full after dropping the trial being viewed.
  params = {"query.cond": term, "pageSize": limit + 1, "fields": SIMILAR_FIELDS, "format": "json"}
  data = _parse_json(await _request("/studies", params))
  summaries = [summarize_study(study) for study in data.get("studies", [])]
  return [s for s in summaries if s["nct_id"] != exclude_nct_id][:limit]


def _get(data: dict, *keys: str, default=None):
  for key in keys:
    if not isinstance(data, dict):
      return default
    data = data.get(key)
    if data is None:
      return default
  return data


def summarize_study(raw: dict) -> dict:
  ps = raw.get("protocolSection", {})
  nct_id = _get(ps, "identificationModule", "nctId")
  return {
    "nct_id": nct_id,
    "title": _get(ps, "identificationModule", "briefTitle"),
    "status": _get(ps, "statusModule", "overallStatus"),
    "phases": _get(ps, "designModule", "phases", default=[]),
    "conditions": _get(ps, "conditionsModule", "conditions", default=[]),
    "sponsor": _get(ps, "sponsorCollaboratorsModule", "leadSponsor", "name"),
    "start_date": _get(ps, "statusModule", "startDateStruct", "date"),
    "enrollment": _get(ps, "designModule", "enrollmentInfo", "count"),
    "ctgov_url": STUDY_URL.format(nct_id=nct_id),
  }


def normalize_study(raw: dict) -> dict:
  """Flatten CT.gov's nested study JSON into the shape the frontend uses."""
  ps = raw.get("protocolSection", {})
  ident = ps.get("identificationModule", {})
  status = ps.get("statusModule", {})
  sponsors = ps.get("sponsorCollaboratorsModule", {})
  description = ps.get("descriptionModule", {})
  conditions = ps.get("conditionsModule", {})
  design = ps.get("designModule", {})
  arms_interventions = ps.get("armsInterventionsModule", {})
  outcomes = ps.get("outcomesModule", {})
  eligibility = ps.get("eligibilityModule", {})
  locations = _get(ps, "contactsLocationsModule", "locations", default=[])

  return {
    **summarize_study(raw),
    "official_title": ident.get("officialTitle"),
    "study_type": design.get("studyType"),
    "collaborators": [c.get("name") for c in sponsors.get("collaborators", []) if c.get("name")],
    "completion_date": _get(status, "completionDateStruct", "date")
      or _get(status, "primaryCompletionDateStruct", "date"),
    "keywords": conditions.get("keywords", []),
    "brief_summary": description.get("briefSummary"),
    "detailed_description": description.get("detailedDescription"),
    "has_results": bool(raw.get("hasResults")),
    "design": {
      "allocation": _get(design, "designInfo", "allocation"),
      "intervention_model": _get(design, "designInfo", "interventionModel"),
      "primary_purpose": _get(design, "designInfo", "primaryPurpose"),
      "masking": _get(design, "designInfo", "maskingInfo", "masking"),
    },
    "arms": [
      {
        "label": arm.get("label"),
        "type": arm.get("type"),
        "description": arm.get("description"),
        "intervention_names": arm.get("interventionNames", []),
      }
      for arm in arms_interventions.get("armGroups", [])
    ],
    "interventions": [
      {"type": i.get("type"), "name": i.get("name"), "description": i.get("description")}
      for i in arms_interventions.get("interventions", [])
    ],
    "primary_outcomes": [_outcome(o) for o in outcomes.get("primaryOutcomes", [])],
    "secondary_outcomes": [_outcome(o) for o in outcomes.get("secondaryOutcomes", [])],
    "eligibility": {
      "criteria": eligibility.get("eligibilityCriteria"),
      "sex": eligibility.get("sex"),
      "min_age": eligibility.get("minimumAge"),
      "max_age": eligibility.get("maximumAge"),
      "healthy_volunteers": eligibility.get("healthyVolunteers"),
    },
    "locations_count": len(locations),
    "locations": [
      {
        "facility": loc.get("facility"),
        "city": loc.get("city"),
        "state": loc.get("state"),
        "country": loc.get("country"),
        "status": loc.get("status"),
      }
      for loc in locations[:MAX_LOCATIONS]
    ],
  }


def _outcome(raw: dict) -> dict:
  return {
    "measure": raw.get("measure"),
    "time_frame": raw.get("timeFrame"),
    "description": raw.get("description"),
  }
