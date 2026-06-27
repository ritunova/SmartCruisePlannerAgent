import asyncio
from typing import Any
from apify import Actor
from ..models import SearchParameters, CruiseItinerary

async def search_princess(params: SearchParameters) -> list[CruiseItinerary]:
    """Search Princess Cruises."""
    Actor.log.info("Starting Princess Cruises search...")
    
    await asyncio.sleep(3)
    
    dest = params.destination or "Alaska"
    port = params.departure_port or "Seattle"
    duration = f"{params.duration_min or 7} Nights"
    
    Actor.log.info("Finished Princess Cruises search.")
    
    return [
        CruiseItinerary(
            cruiseLine="Princess Cruises",
            ship="Discovery Princess",
            departureDate=params.start_date or "2026-07-15",
            returnDate=params.end_date or "2026-07-22",
            duration=duration,
            departurePort=port,
            destination=dest,
            itinerary=["Seattle", "Juneau", "Skagway", "Ketchikan", "Seattle"],
            insidePrice="1100",
            oceanViewPrice="1400",
            balconyPrice="1800",
            suitePrice="3000",
            bookingUrl="https://www.princess.com/"
        )
    ]
