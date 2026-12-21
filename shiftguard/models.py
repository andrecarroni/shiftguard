"""Validated, timezone-aware scheduling inputs."""
from datetime import datetime, timezone
from pydantic import BaseModel, Field, model_validator, ConfigDict

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Interval(StrictModel):
    start: datetime
    end: datetime

    @model_validator(mode="after")
    def valid_interval(self):
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("timestamps must include an explicit UTC offset")
        self.start = self.start.astimezone(timezone.utc)
        self.end = self.end.astimezone(timezone.utc)
        seconds = (self.end-self.start).total_seconds()
        if seconds <= 0 or seconds % 60:
            raise ValueError("interval must contain a positive whole number of minutes")
        return self

class Worker(StrictModel):
    id: str = Field(min_length=1, max_length=60)
    skills: set[str] = Field(min_length=1, max_length=20)
    max_minutes: int = Field(default=2400, ge=60, le=10080)
    unavailable: list[Interval] = Field(default_factory=list, max_length=50)

class Shift(Interval):
    id: str = Field(min_length=1,max_length=60)
    skill: str = Field(min_length=1,max_length=60)
    required: int = Field(default=1,ge=1,le=8)

class PlanRequest(StrictModel):
    workers: list[Worker] = Field(min_length=1,max_length=80)
    shifts: list[Shift] = Field(min_length=1,max_length=60)
    min_rest_minutes: int = Field(default=660,ge=0,le=1440)
    node_limit: int = Field(default=25000,ge=100,le=100000)

    @model_validator(mode="after")
    def unique(self):
        for items in (self.workers,self.shifts):
            if len({item.id for item in items}) != len(items):
                raise ValueError("worker and shift IDs must be unique in their collections")
        if sum(s.required for s in self.shifts)>80:
            raise ValueError("at most 80 coverage slots per planning run")
        return self
