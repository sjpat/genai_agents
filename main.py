import asyncio
from src.graph import graph
from src.agents.state import AgentState

async def main():
    initial_state: AgentState = {
        "task": "Predict the over/under for a given NBA matchup between the Lakers and the Warriors.",
        "research_summary": "",
        "react_steps": [],
        "messages": [{"role": "user", "content": "Predict the over/under for a given NBA matchup between the Lakers and the Warriors."}]
    }
    
    final_state = await graph.ainvoke(initial_state)
    
    print(final_state['messages'][-1])

if __name__ == "__main__":
    asyncio.run(main())