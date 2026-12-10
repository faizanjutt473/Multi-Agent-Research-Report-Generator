"""Terminal version: pehle isi se test karein."""
import uuid

from langgraph.types import Command

from graph import build_graph, initial_state, is_waiting_for_review, run_stream


def main():
    graph = build_graph()
    topic = input("Research topic: ").strip()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    payload = initial_state(topic)

    while True:
        for node, _ in run_stream(graph, payload, config):
            print(f"[done] {node}")

        if not is_waiting_for_review(graph, config):
            break

        print("\n" + "=" * 60)
        print(graph.get_state(config).values["draft_report"])
        print("=" * 60)
        ans = input("\nApprove karna hai? (y = approve, ya changes likhein): ").strip()
        if ans.lower() in ("y", "yes"):
            payload = Command(resume={"approved": True, "feedback": ""})
        else:
            payload = Command(resume={"approved": False, "feedback": ans})

    values = graph.get_state(config).values
    print("\nPDF saved:", values.get("pdf_path"))


if __name__ == "__main__":
    main()
