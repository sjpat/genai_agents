import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from pydantic import BaseModel
from enum import Enum
import torch

from mcp_adapters.client import create_mcp_client
from util.logger import get_logger
from transformers import pipeline
from config import HUGGINGFACE_CONFIG

from core.invoke_model import invoke_model

logger = get_logger(__name__)

class decisionTypes(str, Enum):
    Conclude = "CONCLUDE"
    Continue = "CONTINUE"

class decisionOutputFormat(BaseModel):
    decision: decisionTypes
    resoning: str

@dataclass
class ReActStep:
    iteration: int
    thought: str
    action: str
    action_params: Dict[str, Any]
    action_results: Dict[str, Any]
    observation: str
    reflection: str
    timestamp: datetime = datetime.now()

@dataclass
class SearchResult:
    title: str
    snippet: str
    content: str = ""
    source_type: str
    extracted_at: datetime = datetime.now()

@dataclass
class ModelPrediction:
    prediction: Any
    confidence: float
    metadata: Dict[str, Any] = None

@dataclass
class RedditSearchResult:
    post_title: str
    post_url: str
    post_snippet: str
    post_content: str = ""
    retrieved_at: datetime = datetime.now()

class ResearchAgent:
    """
    Agent that performs ReAct loops to research a given matchup
    """

    def __init__(self):
        self.client = None
        self.max_iterations = 5
        self.is_initialized = False
        self.available_tools = [
            {
                "type": "function",
                "function": {
                    "name": "predict_over_under",
                    "description": "Predict the over/under for a given NBA matchup.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "input_data": {
                                "type": "array",
                                "description": "List of dictionaries where each row contains the features of a game",
                            }
                        },
                        "required": ["input_data"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_model_metadata",
                    "description": "Get metadata about the currently loaded NBA model.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            }
        ]

        logger.info("ResearchAgent initialized with available tools.")
    
    @classmethod
    async def create(cls) -> "ResearchAgent":
        agent = cls()
        await agent._initialize_mcp_connection()
        agent.is_initialized = True
        return agent
    
    async def _initialize_mcp_connection(self):
        try:
            self.mcp_client = create_mcp_client()
            await self.mcp_client._initialize_client("prediction-server")

            server_tools = [tool["name"] for tool in self.mcp_client.available_tools]
            expected_tools = [tool["function"]["name"] for tool in self.available_tools]

            for expected_tool in expected_tools:
                if expected_tool not in server_tools:
                    logger.warning(f"Expected tool '{expected_tool}' not available from MCP server.")


        except Exception as e:
            logger.error(f"Failed to connect with mcp client: {e}")
    
    async def research(self, task_query: str, context: List[Dict]=None) -> SearchResult:
        logger.info(f"Starting research for query: {task_query}")

        research_state = {
            "original_query": task_query,
            "context": context or [],
            "search_results": [],
            "key_findings": [],
            "model_predictions": [],
            "iteration": 0,
            "research_complete": False,
            "react_steps": []
        }

        while (research_state["iteration"] < self.max_iterations and not research_state["research_complete"]):

            research_state["iteration"] += 1
            logger.info(f"ReAct iteration {research_state['iteration']}")

            # Execute one complete ReAct cycle
            react_step = await self._execute_react_cycle(research_state)
            research_state["react_steps"].append(react_step)

            if react_step.reflection == "CONCLUDE":
                research_state["research_complete"] = True
                logger.info("Research concluded based on agent's reflection.")

        
        # Synthesize final results
        final_result = await self._synthesize_final_results(research_state)
        logger.info("Research completed.")
        return final_result

    async def _execute_react_cycle(self, research_state: Dict) -> ReActStep:
        """
        Execute one complete ReAct cycle:
        1. THOUGHT: Reason about current state and what to do next
        2. ACTION: Take a specific action based on the thought
        3. OBSERVATION: Process and understand the action results
        4. REFLECTION: Evaluate progress and plan next steps
        """

        # THOUGHT: Analyze current state and plan next action
        thought = await self._generate_thought(research_state)
        logger.info(f"Thought completed: {thought}")
        
        # ACTION: Execute the planned action
        action_result = await self._execute_action(thought, research_state)
        logger.info(f"ACTION: {action_result['action_name']} with params {action_result['params']}")
        
        # OBSERVATION: Process and understand the action results
        observation = await self._generate_observation(action_result, research_state)
        logger.info(f"Observation: {observation}")
        
        # REFLECTION: Evaluate progress and decide next steps
        reflection = await self._generate_reflection(thought, action_result, observation, research_state)
        logger.info(f"REFLECTION: {reflection}")
        
        # Create ReAct step record
        react_step = ReActStep(
            iteration=research_state["iteration"],
            thought=thought,
            action=f"{action_result['action_name']}({action_result['params']})",
            action_params=action_result['params'],
            action_results=action_result["result"],
            observation=observation,
            reflection=reflection
        )
        return react_step

    async def _generate_thought(self, research_state: Dict) -> str:

        state_summary = self._build_state_summary(research_state)

        thought_prompt = f"""
        You are in the THOUGHT phase of ReAct methodology. Analyze your current research state and reason about what to do next.
        
        Original Query: {research_state['original_query']}

        current research state: {state_summary}

        Your task in this THOUGHT phase:
        1. Analyze what information you currently have
        2. Identify what information is still missing or unclear
        3. Determine the most logical next step to advance your research
        
        Think step-by-step about your reasoning. What should you do next and why?
        Respond with your thought process in 2-3 sentences that clearly explain your reasoning.
        Make sure the current year is {datetime.today().year}."""

        try:
            messages = [
                {
                    "role": "system",
                    "content": "You are an expert researcher in the THOUGHT phase of ReAct. Provide clear, logical reasoning about what to do next."
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": thought_prompt
                        },
                    ],
                }
            ]

            response = invoke_model(messages)
            return response
    
        except Exception as e:
            logger.error(f"Error generating thought: {e}")
            return f"I need to gather more information about about {research_state['original_query']} to make progress."
        
    def _build_state_summary(self, research_state: Dict) -> str:
        summary_parts = []

        summary_parts.append(f"Iteration: {research_state['iteration']}/{self.max_iterations}")
        summary_parts.append(f"Search results found: {len(research_state['search_results'])}")
        summary_parts.append(f"Context analyzed: {len(research_state['context'])}")
        summary_parts.append(f"Key findings: {len(research_state['key_findings'])}")

        if research_state['key_findings']:
            summary_parts.append("Recent findings:")
            for finding in research_state["key_findings"][-5:]:
                summary_parts.append(f"  - {finding}")

        if research_state['react_steps']:
            last_step = research_state['react_steps'][-1]
            summary_parts.append(f"Last action: {last_step.action}")
            summary_parts.append(f"Last observation: {last_step.observation}")
        
        return "\n".join(summary_parts)
    
    async def _execute_action(self, thought: str, research_state: Dict) -> Dict[str, Any]:
        """
            ACTION phase: Execute a specific action based on the thought.
            The agent chooses and executes a tool based on its reasoning.
        """

        action_prompt = f"""
            You are in the ACTION phase of ReAct methodology. Based on your previous thought, choose and execute the most appropriate action.

            Your THOUGHT WAS: {thought}

            Available actions:
            1. predict_over_under(input_df) - Predict over/under for a given matchup with our cutom prediction model.
            
            Based on your thought, which action would you take? Choose the action that directly addresses your reasoning. 

            You must call exactly one function based on your thought. 
            make sure the current year is {datetime.today().year}
        """

        try:
            messages = [
                {"role": "system", "content": "You are in the ACTION phase. Choose and execute one tool based on your thought."},
                {"role": "user", "content": action_prompt}
            ]
            # TODO: Add tools to call
            response = invoke_model(messages)

            # TODO: add tool call 
            tool_call = response.tool_calls[0]
            action_name = tool_call.function.name
            action_params = json.loads(tool_call.function.arguments)

            if action_name == "predict_over_under":
                result = await self._execute_ou_prediction(action_params, research_state)
            
            else:
                result = {"error": f"Unknown action: {action_name}"}
            
            return {
                "action_name": action_name,
                "params": action_params,
                "result": result,
                "success": result.get("success", True)
            }
            
        except Exception as e:
            logger.error(f"Error executing action: {e}")
            return {
                "action_name": "error",
                "params": {},
                "result": {"error": str(e)},
                "success": False
            }