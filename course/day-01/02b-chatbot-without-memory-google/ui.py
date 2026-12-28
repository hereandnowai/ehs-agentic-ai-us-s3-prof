import gradio as gr

from chatbot import chat

demo = gr.ChatInterface(
    fn=chat,
    title="🩺 Vita · Helix Medical Systems Service Desk (no memory, Google AI Studio)",
    description="Tell Vita your name, then ask for it back. Watch the terminal too.",
    examples=[
        "Hi! I'm Priya, the biomed engineer at Riverbend Medical Center in Pune.",
        "What's my name, and which hospital do I work at?",
    ],
)

if __name__ == "__main__":
    demo.launch()  # then open http://127.0.0.1:7860
