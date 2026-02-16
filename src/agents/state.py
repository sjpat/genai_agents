from typing import List, Dict, Any
from typing_extensions import TypedDict

class AgentState(TypedDict):
    task: str
    research_summary: str
    react_steps: List[Dict[str, Any]]
    messages: List[Dict[str, Any]]