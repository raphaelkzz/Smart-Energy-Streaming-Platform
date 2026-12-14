"""Response contracts for the customer UI planned in week 12."""
from pydantic import BaseModel


class Metadata(BaseModel):
    run_id: str
    dataset_sha256: str
    source: str
    time_basis: str
    source_start: str
    source_end_exclusive: str
    source_time_note: str
    interval_minutes: int
    dst_excluded_date: str


class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class Identity(BaseModel):
    username: str
    role: str
    meters: list[str]


class Meter(BaseModel):
    meter_id: str


class MeterDetail(Meter):
    metadata: Metadata


class MeterList(BaseModel):
    items: list[Meter]
    metadata: Metadata


class Reading(Meter):
    window_start_ms: int
    window_end_ms: int
    source_local_time: str
    power_kw: str
    energy_kwh: str
    reading_count: int
    consumption_evaluation_eligible: bool


class ReadingPage(BaseModel):
    items: list[Reading]
    next_after_ms: int | None
    metadata: Metadata


class MeterSummary(Meter):
    windows: int
    energy_kwh: str
    peak_power_kw: str


class Summary(BaseModel):
    items: list[MeterSummary]
    include_dst: bool
    metadata: Metadata
