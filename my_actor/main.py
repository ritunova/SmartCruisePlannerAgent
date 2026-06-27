"""Module defines the main entry point for the Apify Actor."""

from __future__ import annotations

import logging

from apify import Actor
from .graph import build_graph
from .models import CruiseItinerary


async def main() -> None:
    """Define a main entry point for the Apify Actor."""
    async with Actor:
        await Actor.charge('actor-start')

        actor_input = await Actor.get_input() or {}
        query = actor_input.get('query')
        if not query:
            msg = 'Missing "query" attribute in input!'
            raise ValueError(msg)

        if actor_input.get('debug', False):
            Actor.log.setLevel(logging.DEBUG)

        Actor.log.info('Starting cruise planner for query: %s', query)

        graph = build_graph()
        
        inputs = {
            "query": query,
            "parsed_params": None,
            "results": [],
            "errors": []
        }
        
        final_state = await graph.ainvoke(inputs)

        results: list[CruiseItinerary] = final_state.get('results', [])
        
        if not results:
            Actor.log.warning('No results found for the given query.')
        
        def get_price(itinerary: CruiseItinerary) -> float:
            prices = [
                float(itinerary.insidePrice) if itinerary.insidePrice else float('inf'),
                float(itinerary.oceanViewPrice) if itinerary.oceanViewPrice else float('inf'),
                float(itinerary.balconyPrice) if itinerary.balconyPrice else float('inf'),
                float(itinerary.suitePrice) if itinerary.suitePrice else float('inf'),
            ]
            min_price = min(prices)
            return min_price if min_price != float('inf') else 0.0

        unique_results = {}
        for r in results:
            key = f"{r.cruiseLine}-{r.ship}-{r.departureDate}"
            if key not in unique_results:
                unique_results[key] = r
            else:
                if get_price(r) < get_price(unique_results[key]):
                    unique_results[key] = r

        sorted_results = sorted(unique_results.values(), key=get_price)
        Actor.log.info("Aggregated %d unique results.", len(sorted_results))

        await Actor.charge('task-completed')

        if sorted_results:
            await Actor.push_data([res.model_dump() for res in sorted_results])
            Actor.log.info('Pushed %d itineraries into the dataset!', len(sorted_results))
        else:
            Actor.log.info('No itineraries to push.')
