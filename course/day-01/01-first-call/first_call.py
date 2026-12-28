# Day 1: your first call to an AI model
# Run it from the course folder:  uv run day-01/01-first-call/first_call.py

import os

from dotenv import load_dotenv
from openai import OpenAI

# Step 1: read your secret key from the .env file
load_dotenv()
api_key = os.getenv("OPENROUTER_API_KEY")

# Step 2: connect to OpenRouter
client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

# Step 3: ask the model a question
question = "In one sentence, what is an LLM?"

response = client.chat.completions.create(
    model="nvidia/nemotron-3.5-lightning:free",
    messages=[{"role": "user", "content": question}],
)

# Step 4: print the answer
answer = response.choices[0].message.content
print("Question:", question)
print("Answer:", answer)
