from dotenv import load_dotenv
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers.string import StrOutputParser
from typing import List, Dict, Any

_ = load_dotenv()

def invoke_model_with_tools(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]):
    """
    Invokes the specified model with the given messages and tools.
    """
    google_api_key = os.getenv("GOOGLE_API_KEY")
    if not google_api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment variables.")
    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-lite-001", temperature=0.7, google_api_key=google_api_key)
    return model.invoke(messages, tools=tools)

def invoke_model(prompt: str):
    """
    Invokes the specified model with the given prompt.
    """
    google_api_key = os.getenv("GOOGLE_API_KEY")
    if not google_api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment variables.")
    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-lite-001", temperature=0.7, google_api_key=google_api_key)
    prompt_template = ChatPromptTemplate.from_messages(
        [
            ("system", "You are a helpful assistant."),
            ("human", "{prompt}"),
        ]
    )

    chain = prompt_template | model | StrOutputParser()
    
    return chain.invoke({"prompt": prompt})


if __name__ == "__main__":
    prompt = "What is the meaning of life?"
    response = invoke_model(prompt)
    print(response)