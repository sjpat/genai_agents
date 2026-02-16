import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from src.agents.research_agent import ResearchAgent
from src.agents.state import AgentState

@pytest.fixture
def agent_state() -> AgentState:
    """
    Provides a sample agent state for testing.
    """
    return {
        "task": "Research the matchup between the Lakers and the Celtics.",
        "messages": [
            {"role": "user", "content": "Research the matchup between the Lakers and the Celtics."}
        ]
    }

@pytest.mark.asyncio
async def test_research_agent_initialization():
    """
    Tests if the ResearchAgent initializes correctly.
    """
    with patch('src.agents.research_agent.create_mcp_client') as mock_create_mcp_client:
        # Mock the MCPClient and its methods
        mock_client = AsyncMock()
        mock_client.available_tools = [
            {'name': 'predict_over_under'},
            {'name': 'get_model_metadata'},
            {'name': 'get_input_schema'},
            {'name': 'get_key_features'},
            {'name': 'reddit_scraper'},
            {'name': 'news_api'}
        ]
        mock_create_mcp_client.return_value = mock_client

        # Create the agent
        agent = await ResearchAgent.create()

        # Assertions
        assert agent.is_initialized
        assert len(agent.clients) == 2 # prediction_server and web_server
        assert "prediction_server" in agent.clients
        assert "web_server" in agent.clients
        assert len(agent.tool_to_server) > 0

@pytest.mark.asyncio
async def test_research_agent_research_step(agent_state: AgentState):
    """
    Tests the research step of the agent.
    """
    with patch('src.agents.research_agent.invoke_model_with_tools') as mock_invoke_model:
        # Mock the model invocation
        mock_invoke_model.return_value = {
            "role": "assistant",
            "content": "Thinking...",
            "tool_calls": [
                {
                    "function": {
                        "name": "news_api",
                        "arguments": {"query": "Lakers vs Celtics"}
                    }
                }
            ]
        }
        
        agent = ResearchAgent()
        
        # Run the research step
        new_state = await agent.research(agent_state)

        # Assertions
        assert len(new_state['messages']) == 2
        last_message = new_state['messages'][-1]
        assert last_message['role'] == 'assistant'
        assert 'tool_calls' in last_message

@pytest.mark.asyncio
async def test_research_agent_run_tools_step(agent_state: AgentState):
    """
    Tests the run_tools step of the agent.
    """
    # Add a tool call to the state
    agent_state['messages'].append({
        "role": "assistant",
        "content": "Thinking...",
        "tool_calls": [
            {
                "function": {
                    "name": "news_api",
                    "arguments": {"query": "Lakers vs Celtics"}
                }
            }
        ]
    })

    with patch('src.agents.research_agent.create_mcp_client') as mock_create_mcp_client:
        # Mock the MCPClient and its methods
        mock_client = AsyncMock()
        mock_client.available_tools = [{'name': 'news_api'}]
        mock_client.call_tool.return_value = {"status": "success", "articles": []}
        mock_create_mcp_client.return_value = mock_client
        
        # Create and initialize the agent
        agent = await ResearchAgent.create()

        # Run the tools step
        new_state = await agent.run_tools(agent_state)

        # Assertions
        assert len(new_state['messages']) == 3
        last_message = new_state['messages'][-1]
        assert last_message['role'] == 'tool'
        assert last_message['name'] == 'news_api'
        assert 'content' in last_message

@pytest.mark.asyncio
async def test_research_agent_should_continue(agent_state: AgentState):
    """
    Tests the should_continue logic of the agent.
    """
    agent = ResearchAgent()

    # Case 1: No tool calls, should end
    assert agent.should_continue(agent_state) == "end"

    # Case 2: With tool calls, should continue
    agent_state['messages'].append({
        "role": "assistant",
        "content": "Thinking...",
        "tool_calls": [
            {
                "function": {
                    "name": "news_api",
                    "arguments": {"query": "Lakers vs Celtics"}
                }
            }
        ]
    })
    assert agent.should_continue(agent_state) == "continue"
