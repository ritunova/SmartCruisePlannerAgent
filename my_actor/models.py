from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict
from pydantic import BaseModel, Field

class SearchParameters(BaseModel):
    """Parameters extracted from the user's natural language query."""
    start_date: str | None = Field(default=None, description="Start date for the cruise in YYYY-MM-DD format if known, or approximate like '2026-07' for July 2026.")
    end_date: str | None = Field(default=None, description="End date for the cruise in YYYY-MM-DD format if known, or approximate.")
    duration_min: int | None = Field(default=None, description="Minimum duration in nights/days.")
    duration_max: int | None = Field(default=None, description="Maximum duration in nights/days.")
    destination: str | None = Field(default=None, description="The general destination (e.g. 'Caribbean', 'Alaska', 'Europe').")
    departure_port: str | None = Field(default=None, description="The departure port (e.g. 'Miami', 'Seattle').")


class CruiseItinerary(BaseModel):
    """Standardized output schema for a cruise itinerary."""
    cruiseLine: str
    ship: str
    departureDate: str
    returnDate: str
    duration: str
    departurePort: str
    destination: str
    itinerary: list[str]
    insidePrice: str | None = None
    oceanViewPrice: str | None = None
    balconyPrice: str | None = None
    suitePrice: str | None = None
    currency: str = "USD"
    bookingUrl: str

class GraphState(TypedDict):
    """The state passed between nodes in the LangGraph workflow."""
    query: str
    parsed_params: SearchParameters | None
    results: Annotated[list[CruiseItinerary], operator.add]
    errors: Annotated[list[str], operator.add]
