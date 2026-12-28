"""Warm-up: which of these five snippets leak a secret? (All keys below are fake.)"""

import os

# Snippet 1
client_config = {"api_key": "sk-proj-Q7f3kLm9XpT2vB8nR4wZ6yH1cJ5dA0eG"}

# Snippet 2
api_key = os.environ["LLM_API_KEY"]

# Snippet 3
print(f"Debug: calling the model with key {os.environ.get('LLM_API_KEY')}")

# Snippet 4 (from .env.example)
EXAMPLE_LINE = "LLM_API_KEY=paste-your-key-here"

# Snippet 5
AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
