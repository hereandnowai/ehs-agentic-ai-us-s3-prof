# Day 1: a chatbot WITH memory
# The screen is in ui.py. Run it from the course folder:  uv run day-01/03-chatbot-with-memory/ui.py

import os

from dotenv import load_dotenv
from openai import OpenAI

# Step 1: read your secret key from the .env file
load_dotenv()
api_key = os.getenv("OPENROUTER_API_KEY")

# Step 2: connect to OpenRouter
client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

# Step 3: tell the model who it is
SYSTEM_PROMPT = (
    "You are Vita, the friendly service assistant of Helix Medical Systems. Helix designs, builds, "
    "installs and services hospital equipment, with service sites in Bengaluru, Pune, Chennai, Dallas "
    "and Houston. The promise: critical equipment back in service within 24 hours, or the repair is free. "
    "Answer in at most three short, friendly, practical sentences. If a device failed during patient use, "
    "tell them to take it out of service and escalate. If you don't know something, say so and offer to "
    "connect a human."
)


# Step 4: answer one message. history = every earlier turn of this conversation
def chat(message, history):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for turn in history:  # the memory: send the whole conversation again, every time
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": message})

    response = client.chat.completions.create(
        model="nvidia/nemotron-3.5-lightning:free",
        messages=messages,
    )
    if response.usage:  # some providers don't report token counts
        print("Sent", len(messages), "messages =", response.usage.prompt_tokens, "prompt tokens")
    return response.choices[0].message.content
