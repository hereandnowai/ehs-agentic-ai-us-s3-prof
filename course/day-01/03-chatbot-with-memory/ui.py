import gradio as gr

from chatbot import chat

demo = gr.ChatInterface(
    fn=chat,
    title="🩺 Vita · Helix Medical Systems Service Desk (with memory)",
    description="Same test: tell Vita your name, then ask for it back. Watch the token count grow.",
    examples=[
        "Hi! I'm Priya, the biomed engineer at Riverbend Medical Center in Pune.",
        "What's my name, and which hospital do I work at?",
    ],
)

if __name__ == "__main__":
    demo.launch()  # then open http://127.0.0.1:7860
