import { beforeEach, describe, expect, it } from "vitest";

import { useConversationStore } from "./conversation-store";

describe("useConversationStore", () => {
  beforeEach(() => {
    // Reset to a clean state before each test, including the new _userId field.
    useConversationStore.setState({
      turns: [],
      conversationId: crypto.randomUUID(),
      _userId: null,
    });
  });

  it("starts with no turns", () => {
    expect(useConversationStore.getState().turns).toEqual([]);
  });

  it("addTurn appends a turn", () => {
    useConversationStore
      .getState()
      .addTurn({ id: "1", role: "student", text: "hi", createdAt: new Date().toISOString() });

    expect(useConversationStore.getState().turns).toHaveLength(1);
    expect(useConversationStore.getState().turns[0]?.text).toBe("hi");
  });

  it("updateTurn patches only the matching turn", () => {
    const store = useConversationStore.getState();
    store.addTurn({ id: "1", role: "tutor", text: "", createdAt: new Date().toISOString() });
    store.addTurn({ id: "2", role: "student", text: "keep me", createdAt: new Date().toISOString() });

    useConversationStore.getState().updateTurn("1", { text: "updated" });

    const turns = useConversationStore.getState().turns;
    expect(turns.find((t) => t.id === "1")?.text).toBe("updated");
    expect(turns.find((t) => t.id === "2")?.text).toBe("keep me");
  });

  it("removeTurn removes only the matching turn", () => {
    const store = useConversationStore.getState();
    store.addTurn({ id: "1", role: "student", text: "a", createdAt: new Date().toISOString() });
    store.addTurn({ id: "2", role: "student", text: "b", createdAt: new Date().toISOString() });

    useConversationStore.getState().removeTurn("1");

    const turns = useConversationStore.getState().turns;
    expect(turns).toHaveLength(1);
    expect(turns[0]?.id).toBe("2");
  });

  it("clear empties turns and issues a new conversation id", () => {
    const before = useConversationStore.getState();
    before.addTurn({ id: "1", role: "student", text: "a", createdAt: new Date().toISOString() });
    const previousConversationId = useConversationStore.getState().conversationId;

    useConversationStore.getState().clear();

    expect(useConversationStore.getState().turns).toEqual([]);
    expect(useConversationStore.getState().conversationId).not.toBe(previousConversationId);
  });

  it("initForUser switches the _userId and resets to a fresh conversation", () => {
    // Seed some turns as user A
    useConversationStore.setState({ _userId: "user-a", turns: [
      { id: "1", role: "student", text: "user A message", createdAt: "" },
    ]});

    // Switch to user B — should get a clean slate (no localStorage in test env)
    useConversationStore.getState().initForUser("user-b");

    expect(useConversationStore.getState()._userId).toBe("user-b");
    expect(useConversationStore.getState().turns).toEqual([]);
  });

  it("initForUser is idempotent — re-calling with same userId does nothing", () => {
    useConversationStore.setState({ _userId: "user-a" });
    useConversationStore.getState().addTurn(
      { id: "1", role: "student", text: "keep me", createdAt: "" }
    );

    // Call again with the same user — turns must survive
    useConversationStore.getState().initForUser("user-a");

    expect(useConversationStore.getState().turns).toHaveLength(1);
    expect(useConversationStore.getState().turns[0]?.text).toBe("keep me");
  });
});
