from typing import Literal

from pydantic import BaseModel


class DbMeta(BaseModel):
  therapeutic_area: str | None = None
  indication: str | None = None


class Design(BaseModel):
  allocation: str | None = None
  intervention_model: str | None = None
  primary_purpose: str | None = None
  masking: str | None = None


class Arm(BaseModel):
  label: str | None = None
  type: str | None = None
  description: str | None = None
  intervention_names: list[str] = []


class Intervention(BaseModel):
  type: str | None = None
  name: str | None = None
  description: str | None = None


class Outcome(BaseModel):
  measure: str | None = None
  time_frame: str | None = None
  description: str | None = None


class Eligibility(BaseModel):
  criteria: str | None = None
  sex: str | None = None
  min_age: str | None = None
  max_age: str | None = None
  healthy_volunteers: bool | None = None


class Location(BaseModel):
  facility: str | None = None
  city: str | None = None
  state: str | None = None
  country: str | None = None
  status: str | None = None


class SimilarTrial(BaseModel):
  nct_id: str
  title: str | None = None
  status: str | None = None
  phases: list[str] = []
  conditions: list[str] = []
  sponsor: str | None = None
  start_date: str | None = None
  enrollment: int | None = None
  ctgov_url: str


class TrialDetails(SimilarTrial):
  official_title: str | None = None
  study_type: str | None = None
  collaborators: list[str] = []
  completion_date: str | None = None
  keywords: list[str] = []
  brief_summary: str | None = None
  detailed_description: str | None = None
  has_results: bool = False
  design: Design
  arms: list[Arm] = []
  interventions: list[Intervention] = []
  primary_outcomes: list[Outcome] = []
  secondary_outcomes: list[Outcome] = []
  eligibility: Eligibility
  locations_count: int = 0
  locations: list[Location] = []
  db_meta: DbMeta | None = None


class SimilarResponse(BaseModel):
  source: Literal["supabase", "ctgov_conditions"]
  search_term: str | None = None
  therapeutic_area: str | None = None
  results: list[SimilarTrial] = []
