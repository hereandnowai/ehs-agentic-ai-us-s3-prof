# Day 1: a chatbot WITHOUT memory, using Google AI Studio instead of OpenRouter
# Same code and same openai library as 02-chatbot-without-memory. Only the key, the URL and the model change.
# The screen is in ui.py. Run it from the course folder:  uv run day-01/02b-chatbot-without-memory-google/ui.py

import os

from dotenv import load_dotenv
from openai import OpenAI

# Step 1: read your secret key from the .env file
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")  # get one at https://aistudio.google.com/apikey

# Step 2: connect to Google AI Studio (it speaks the same language as OpenAI)
client = OpenAI(base_url="https://generativelanguage.googleapis.com/v1beta/openai/", api_key=api_key)

# Step 3: tell the model who it is
SYSTEM_PROMPT = (
    "You are Vita, the friendly service assistant of Helix Medical Systems. Helix designs, builds, "
    "installs and services hospital equipment, with service sites in Bengaluru, Pune, Chennai, Dallas "
    "and Houston. The promise: critical equipment back in service within 24 hours, or the repair is free. "
    "Answer in at most three short, friendly, practical sentences. If a device failed during patient use, "
    "tell them to take it out of service and escalate. If you don't know something, say so and offer to "
    "connect a human."
)


# Step 4: answer one message. Gradio also gives us the history, but we ignore it: no memory!
def chat(message, history):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},  # only the newest message is sent
    ]
    response = client.chat.completions.create(
        model="gemma-4-26b-a4b-it",
        messages=messages,
    )
    if response.usage:  # some providers don't report token counts
        print("Sent", len(messages), "messages =", response.usage.prompt_tokens, "prompt tokens")
    return response.choices[0].message.content
