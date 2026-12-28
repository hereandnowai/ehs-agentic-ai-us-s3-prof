# Day 10 · Control Room: Your Agent as a Graph

**Mon, 16 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 4 · Lab 4.1

> **Mission briefing:** The Day 8 field-service scout works, but nobody can see inside it. When it loops, burns tokens or stops early, the service control room is blind. Today you take it apart and rebuild it as a LangGraph graph you can see, count and control: every node and every edge.

## What you'll ship today

- `graph_agent.py`: the research agent as a `StateGraph` with typed state (`messages`, `sources`, `iterations`)
- A `ToolNode` with `tools_condition` routing, plus a hard iteration limit that hands over to a `finalize` node
- `graph.md`: a Mermaid diagram of your graph
- A side-by-side comparison with the Day 8 `create_agent` version

## Before the session

```bash
cd course
uv sync
cp day-10/starter/graph_agent.py day-10/my_graph_agent.py
# Missed Day 8? This is the agent you are rebuilding:
uv run day-10/catch_up/research_agent_day08.py "What are the most common causes of infusion pump occlusion alarms?"
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Draw the agent | Whole group, whiteboard |
| 0:10–0:30 | Mission 1: State and the agent node | Solo build |
| 0:30–0:55 | Mission 2: Wire the graph | Pairs (driver and navigator) |
| 0:55–1:15 | Mission 3: Agent race | Whole group |
| 1:15–1:20 | Boss level (optional) | Solo |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Draw the agent (10 min)

Open a shared whiteboard (Miro, Excalidraw or the meeting tool's whiteboard). The trainer runs the Day 8 catch-up agent live with one question while the group watches the log.

Everyone has 4 minutes to draw what happened as boxes and arrows: where does the model think, where do tools run, where does it stop? Then the trainer shows the real diagram from the solution's `graph.md`. One point for each box and arrow you got right. **Bonus point** for anyone who drew a way to stop an endless loop.

## Mission 1: State and the agent node (20 min)

1. In `ResearchState`, add:
   - `sources: Annotated[list[str], operator.add]`. The `operator.add` reducer means each node's new URLs are **added** to the list instead of replacing it.
   - `iterations: int`
2. Fill in the `agent` node: call `model_with_tools` with `[SYSTEM, *state["messages"]]` and return `{"messages": [reply], "iterations": state["iterations"] + 1}`.
3. Quick test of the reducer. Predict the output, post your prediction in the chat, then run:

```bash
uv run python -c "
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
class S(TypedDict):
    sources: Annotated[list[str], operator.add]
g = StateGraph(S)
g.add_node('a', lambda s: {'sources': ['who.int']})
g.add_node('b', lambda s: {'sources': ['iec.ch']})
g.add_edge(START, 'a'); g.add_edge('a', 'b'); g.add_edge('b', END)
print(g.compile().invoke({'sources': ['fda.gov']}))
"
```

Expected: `{'sources': ['fda.gov', 'who.int', 'iec.ch']}`. Now remove `Annotated[..., operator.add]` and run it again. What changes?

## Mission 2: Wire the graph (25 min)

Driver types, navigator reads the TODOs aloud. Swap after step 3.

1. Add four nodes: `agent`, `tools` (`ToolNode(TOOLS)`), `collect_sources` and `finalize`.
2. Add the edges:

```python
graph.add_edge(START, "agent")
graph.add_conditional_edges("agent", route, {"tools": "tools", "finalize": "finalize", END: END})
graph.add_edge("tools", "collect_sources")
graph.add_edge("collect_sources", "agent")
graph.add_edge("finalize", END)
```

3. Fill in `route`: if `state["iterations"] >= MAX_ITERATIONS` and the model still wants a tool, return `"finalize"`. Otherwise return `tools_condition(state)`.
4. Draw it:

```bash
uv run day-10/my_graph_agent.py --draw
```

Open `day-10/graph.md` in VS Code's Markdown preview. You should see `agent`, `tools`, `collect_sources` and `finalize`, with dotted lines for the conditional edges.

5. Run it for real:

```bash
uv run day-10/my_graph_agent.py "What are the most common causes of infusion pump occlusion alarms?"
```

Expected log:

```
agent iteration 1
collect_sources +3 URLs
agent iteration 2
──────────── Answer ────────────
...
──────────── Sources ────────────
- https://...
```

## Mission 3: Agent race (20 min)

The whole group runs the same three questions on both versions and fills in a shared sheet:

| Question | Day 8 version: tool calls | Graph version: tool calls | Graph version: iterations | Sources found |
|---|---|---|---|---|
| What are the most common causes of infusion pump occlusion alarms? | | | | |
| How often should an AED battery and pads be replaced? | | | | |
| Compare CT and MRI scanners for a hospital's preventive maintenance budget | | | | |

Then set `MAX_ITERATIONS = 1` and run the third question again. You should see `finalize iteration limit reached`. **Race:** who can find a question that makes the agent hit the limit even at `MAX_ITERATIONS = 3`? Post it in the chat.

## Boss level (optional)

Stream the graph instead of invoking it. Replace `app.invoke(...)` with:

```python
for update in app.stream(inputs, stream_mode="updates"):
    print(list(update.keys()))
```

You'll see each node's name as it runs. Then add a `stream_mode="messages"` loop that prints the answer token by token.

## Checkpoint

Show the trainer:

- [ ] `graph.md` with all four nodes and the conditional edges
- [ ] One full run with an answer and at least one source URL
- [ ] A run with `MAX_ITERATIONS = 1` that ends in `finalize`

## Trainer notes

- **Mission 1 answer:** without the reducer, each node **replaces** the list, so the output is `{'sources': ['iec.ch']}`.
- **Why `collect_sources` exists:** it shows that a graph can do deterministic work (parsing URLs) between model calls, which a black-box agent can't.
- **Common errors:**
  - `KeyError: 'iterations'`: the input to `invoke` must include `"iterations": 0` and `"sources": []`.
  - `ValueError: Found edge ending at unknown node`: a node name in `add_edge` doesn't match `add_node`.
  - `ERROR: search failed`: there's no internet access or DuckDuckGo is rate-limiting. The agent still answers, with fewer sources. Wait a minute and retry.
- **Timing:** a full run is 2 to 4 model calls (30 to 90 seconds on a local model). Use one question per pair in Mission 3, then share the results.
- Solution: `day-10/solution/graph_agent.py`. Catch-up kit: `day-10/catch_up/research_agent_day08.py`.
