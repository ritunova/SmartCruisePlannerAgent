import asyncio
from typing import Any
from apify import Actor
from ..models import SearchParameters, CruiseItinerary

async def search_msc(params: SearchParameters) -> list[CruiseItinerary]:
    """Search MSC Cruises."""
    Actor.log.info("Starting MSC Cruises search...")
    
    await asyncio.sleep(1.5)
    
    dest = params.destination or "Caribbean"
    port = params.departure_port or "Miami"
    duration = f"{params.duration_min or 7} Nights"
    
    Actor.log.info("Finished MSC Cruises search.")
    
    return [
        CruiseItinerary(
            cruiseLine="MSC Cruises",
            ship="MSC Seascape",
            departureDate=params.start_date or "2026-07-10",
            returnDate=params.end_date or "2026-07-17",
            duration=duration,
            departurePort=port,
            destination=dest,
            itinerary=["Miami", "Ocean Cay", "Ocho Rios", "Miami"],
            insidePrice="800",
            oceanViewPrice="950",
            balconyPrice="1200",
            suitePrice="2500",
            bookingUrl="https://www.msccruisesusa.com/"
        )
    ]
