import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from dotenv import load_dotenv
import os
import sys

_ = load_dotenv()

access_token = os.getenv("hf_access_token")
MODEL_ID = os.getenv("MODEL_ID")

if not access_token:
    print(f"Did not find HF access token in .env")
    sys.exit()

def invoke_model(messages):

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, cache_dir="./tmp/models", token=access_token)
    model = AutoModelForCausalLM.from_pretrained(MODEL_ID, cache_dir="./tmp/tokenizer", token=access_token)
    # messages = [
    #     {"role": "user", "content": prompt},
    # ]
    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)

    outputs = model.generate(**inputs, max_new_tokens=40)

    return tokenizer.decode(outputs[0][inputs["input_ids"].shape[-1]:])


if __name__ == "__main__":
    prompt = "What is the meaning of life?"
    response = invoke_model(prompt)
    print(response)