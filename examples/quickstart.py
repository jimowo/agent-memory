"""Run from the project root with python -m examples.quickstart."""
from memo_field import Field


def main():
    memory = Field(":memory:", "demo", "project")
    try:
        first = memory.remember("线上推理使用 vLLM 0.9", key="runtime",
                                kind="dynamic", source="deploy.md")
        update = memory.remember("线上推理使用 vLLM 0.17", key="runtime",
                                 kind="dynamic", source="upgrade.md")
        print("待确认", update["status"])
        print("确认前", memory.recall("线上推理")["hits"][0]["body"])

        # In an agent, confirm this change with the user before accepting it.
        memory.resolve(update["id"], accept=True)
        current = memory.recall("线上推理")
        print("确认后", current["hits"][0]["body"])
        past = memory.recall("线上推理", as_of=first["start"])
        print("历史值", past["hits"][0]["body"])
    finally:
        memory.db.close()


if __name__ == "__main__":
    main()
