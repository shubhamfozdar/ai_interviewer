from langgraph.graph import Graph, END
from app.interview.nodes import ask_question, follow_up

graph = Graph()

graph.add_node("ask", ask_question)
graph.add_node("follow_up", follow_up)

graph.set_entry_point("ask")

graph.add_edge("ask", "follow_up")
graph.add_edge("follow_up", END)

interview_graph = graph.compile()
