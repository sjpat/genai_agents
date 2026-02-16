from dotenv import load_dotenv
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers.string import StrOutputParser

_ = load_dotenv()

def invoke_model(prompt: str):
    """
    Invokes the specified model with the given prompt.
    """
    model_name = os.getenv("MODEL_NAME", "gemini-2.0-flash-lite-001") # Default to gemini-1.5-flash
    
    if "gemini" in model_name:
        model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-lite-001", temperature=0.7)
    elif "gemma" in model_name:
        # Assuming gemma is used through a similar interface or a different one
        # For now, let's use the same as Gemini, but this can be changed
        model = ChatGoogleGenerativeAI(model="gemma-7b-it", temperature=0.7) # Example, might need adjustment
    else:
        raise ValueError(f"Unsupported model: {model_name}")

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