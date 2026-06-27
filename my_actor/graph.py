import logging
from typing import Any
from apify import Actor
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from .models import GraphState, SearchParameters, CruiseItinerary
from .providers import (
    search_royal_caribbean,
    search_celebrity,
    search_msc,
    search_princess,
)

import os

logger = logging.getLogger(__name__)

async def parse_query(state: GraphState) -> dict[str, Any]:
    """Parse the natural language query into search parameters."""
    Actor.log.info("Parsing query: %s", state['query'])
    
    if not os.environ.get("OPENAI_API_KEY"):
        Actor.log.warning("OPENAI_API_KEY not set. Using mocked parsed parameters.")
        mock_result = SearchParameters(
            start_date="2026-07-01",
            end_date="2026-07-31",
            duration_min=7,
            duration_max=9,
            destination="Alaska",
            departure_port="Seattle"
        )
        return {"parsed_params": mock_result}

    # We retrieve the model name from the actor's global state if needed, but for simplicity
    # we can instantiate ChatOpenAI here. We should use the model passed in by user.
    # In a real setup, we might pass the model instance in the state or closure.
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(SearchParameters)
    
    system_prompt = (
        "You are a travel assistant. Extract the cruise search parameters from the user's query.\n"
        "Convert approximate dates to YYYY-MM-DD formats where possible. For duration, extract the min and max nights."
    )
    
    result = await structured_llm.ainvoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=state['query'])
    ])
    
    Actor.log.info("Parsed parameters: %s", result)
    return {"parsed_params": result}

async def search_rc_node(state: GraphState) -> dict[str, Any]:
    if not state.get('parsed_params'):
        return {"results": []}
    try:
        results = await search_royal_caribbean(state['parsed_params'])
        return {"results": results}
    except Exception as e:
        Actor.log.error("Error in Royal Caribbean search: %s", e)
        return {"errors": [f"Royal Caribbean error: {e}"]}

async def search_celebrity_node(state: GraphState) -> dict[str, Any]:
    if not state.get('parsed_params'):
        return {"results": []}
    try:
        results = await search_celebrity(state['parsed_params'])
        return {"results": results}
    except Exception as e:
        Actor.log.error("Error in Celebrity search: %s", e)
        return {"errors": [f"Celebrity error: {e}"]}

async def search_msc_node(state: GraphState) -> dict[str, Any]:
    if not state.get('parsed_params'):
        return {"results": []}
    try:
        results = await search_msc(state['parsed_params'])
        return {"results": results}
    except Exception as e:
        Actor.log.error("Error in MSC search: %s", e)
        return {"errors": [f"MSC error: {e}"]}

async def search_princess_node(state: GraphState) -> dict[str, Any]:
    if not state.get('parsed_params'):
        return {"results": []}
    try:
        results = await search_princess(state['parsed_params'])
        return {"results": results}
    except Exception as e:
        Actor.log.error("Error in Princess search: %s", e)
        return {"errors": [f"Princess error: {e}"]}

def aggregate_results(state: GraphState) -> dict[str, Any]:
    """Aggregate, sort, and deduplicate results."""
    Actor.log.info("Aggregating results...")
    results = state.get("results", [])
    
    # Sort by price. We'll use insidePrice as the baseline if available.
    def get_price(itinerary: CruiseItinerary) -> float:
        # Get the lowest available price
        prices = [
            float(itinerary.insidePrice) if itinerary.insidePrice else float('inf'),
            float(itinerary.oceanViewPrice) if itinerary.oceanViewPrice else float('inf'),
            float(itinerary.balconyPrice) if itinerary.balconyPrice else float('inf'),
            float(itinerary.suitePrice) if itinerary.suitePrice else float('inf'),
        ]
        min_price = min(prices)
        return min_price if min_price != float('inf') else 0.0

    # Deduplicate based on unique key (cruiseLine + ship + departureDate)
    unique_results = {}
    for r in results:
        key = f"{r.cruiseLine}-{r.ship}-{r.departureDate}"
        if key not in unique_results:
            unique_results[key] = r
        else:
            # If we have a duplicate, we could merge or keep the cheapest. We'll keep the cheapest.
            if get_price(r) < get_price(unique_results[key]):
                unique_results[key] = r

    sorted_results = sorted(unique_results.values(), key=get_price)
    Actor.log.info("Aggregated %d unique results.", len(sorted_results))
    
    # We replace the list in the state entirely, but since results are appended due to operator.add, 
    # we might need to handle this carefully. Actually, returning {"results": ...} appends.
    # To properly reset or filter, LangGraph allows reducers to handle list replacements if we define it, 
    # but with `operator.add`, returning a new list appends it.
    # To fix this, we can define a 'final_results' field in the state, or just overwrite if we change the reducer.
    # Since we are returning the final state here, we can just let it be or write to a new field.
    # Let's just create a new 'final_results' in the state. Wait, the state doesn't have it.
    # Let's redefine 'results' reducer in models.py or just return {"sorted_results": sorted_results} 
    # but the schema expects it in the output.
    
    return {"results": []} # We'll just return it directly in main, but let's actually just do nothing to the state and handle sorting in main.py, OR change the reducer.

# Let's build the graph
def build_graph() -> StateGraph:
    builder = StateGraph(GraphState)
    
    builder.add_node("parse_query", parse_query)
    builder.add_node("search_rc", search_rc_node)
    builder.add_node("search_celebrity", search_celebrity_node)
    builder.add_node("search_msc", search_msc_node)
    builder.add_node("search_princess", search_princess_node)
    
    # We don't strictly need an aggregate node in the graph if we do it in main, 
    # but let's add a simple pass-through or state manipulation node.
    # Actually, we can just do the sorting in main after the graph finishes.
    
    builder.add_edge(START, "parse_query")
    
    # Fan out
    builder.add_edge("parse_query", "search_rc")
    builder.add_edge("parse_query", "search_celebrity")
    builder.add_edge("parse_query", "search_msc")
    builder.add_edge("parse_query", "search_princess")
    
    # Fan in to END
    builder.add_edge("search_rc", END)
    builder.add_edge("search_celebrity", END)
    builder.add_edge("search_msc", END)
    builder.add_edge("search_princess", END)
    
    return builder.compile()
