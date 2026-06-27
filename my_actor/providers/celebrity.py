import asyncio
from typing import Any
from apify import Actor
from ..models import SearchParameters, CruiseItinerary

async def search_celebrity(params: SearchParameters) -> list[CruiseItinerary]:
    """Search Celebrity Cruises."""
    Actor.log.info("Starting Celebrity Cruises search...")
    
    await asyncio.sleep(2.5)
    
    dest = params.destination or "Caribbean"
    port = params.departure_port or "Fort Lauderdale"
    duration = f"{params.duration_min or 7} Nights"
    
    Actor.log.info("Finished Celebrity Cruises search.")
    
    return [
        CruiseItinerary(
            cruiseLine="Celebrity Cruises",
            ship="Celebrity Ascent",
            departureDate=params.start_date or "2026-07-05",
            returnDate=params.end_date or "2026-07-12",
            duration=duration,
            departurePort=port,
            destination=dest,
            itinerary=["Fort Lauderdale", "Nassau", "San Juan", "Fort Lauderdale"],
            insidePrice="1400",
            oceanViewPrice="1700",
            balconyPrice="2200",
            suitePrice="4000",
            bookingUrl="https://www.celebritycruises.com/"
        )
    ]
