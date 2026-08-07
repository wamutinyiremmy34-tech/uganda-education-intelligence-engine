import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { BulkImportPanel } from "./bulk-import-panel";
import { useBulkImportStore } from "@/store/bulk-import-store";

const mutateMock = vi.fn();
const useBulkImportMock = vi.fn();

vi.mock("@/hooks/use-bulk-import", () => ({
  useBulkImport: () => useBulkImportMock(),
}));

describe("BulkImportPanel", () => {
  // beforeEach, not afterEach: see require-auth.test.tsx for why — resetting
  // state after a test can race with a still-mounted component from that
  // same test, whose effects then observe the reset mid-teardown.
  beforeEach(() => {
    useBulkImportStore.setState({ queue: [], history: [] });
    mutateMock.mockClear();
    useBulkImportMock.mockReset();
  });

  it("disables the import button until every staged file passes validation", () => {
    // Dropped via drag-and-drop, not the <input accept=".json,.zip">, since
    // userEvent.upload() respects the `accept` filter and would silently
    // refuse to attach a mismatched file before our own validation ever runs
    // — dropping bypasses that browser-level filter, exactly like a real
    // drag-and-drop of the wrong file type would.
    useBulkImportMock.mockReturnValue({ mutate: mutateMock, isPending: false });
    render(<BulkImportPanel />);
    const dropzone = screen.getByTestId("bulk-import-dropzone");
    const badFile = new File(["not json"], "notes.txt", { type: "text/plain" });

    fireEvent.drop(dropzone, { dataTransfer: { files: [badFile] } });

    expect(screen.getByText(/only \.json files/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^import/i })).toBeDisabled();
  });

  it("enables the import button once only valid files are staged", async () => {
    useBulkImportMock.mockReturnValue({ mutate: mutateMock, isPending: false });
    render(<BulkImportPanel />);
    const input = screen.getByLabelText(/upload json or zip files/i);
    const goodFile = new File(["{}"], "cko.json", { type: "application/json" });

    await userEvent.upload(input, goodFile);

    expect(screen.getByRole("button", { name: /^import 1 file/i })).toBeEnabled();
  });

  it("removes a staged file when its remove button is clicked", async () => {
    useBulkImportMock.mockReturnValue({ mutate: mutateMock, isPending: false });
    render(<BulkImportPanel />);
    const input = screen.getByLabelText(/upload json or zip files/i);
    const file = new File(["{}"], "cko.json", { type: "application/json" });
    await userEvent.upload(input, file);
    expect(screen.getByText("cko.json")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /remove cko\.json/i }));

    expect(screen.queryByText("cko.json")).not.toBeInTheDocument();
  });

  it("shows an indeterminate progress indicator while the import is pending, not a fake percentage", () => {
    // Fake timers: BulkImportPanel starts a real setInterval while pending
    // (to display elapsed time) — without fake timers, that interval can
    // still be scheduled when this test function returns and fire after
    // vi.restoreAllMocks() has cleared useBulkImportMock's return value in
    // afterEach, re-rendering with `bulkImport` undefined and crashing a
    // later test. Fake timers keep the whole lifecycle synchronous.
    vi.useFakeTimers();
    useBulkImportMock.mockReturnValue({ mutate: mutateMock, isPending: true });

    const { unmount } = render(<BulkImportPanel />);

    expect(screen.getByText(/per-file progress isn't available/i)).toBeInTheDocument();

    unmount();
    vi.clearAllTimers();
    vi.useRealTimers();
  });

  it("renders the import report summary after a completed run", () => {
    useBulkImportMock.mockReturnValue({ mutate: mutateMock, isPending: false });
    useBulkImportStore.getState().addHistoryEntry("cko.json", {
      success: true,
      total_files: 1,
      imported: 1,
      duplicates: 0,
      invalid: 0,
      embedding_failures: 0,
      indexing_failures: 0,
      database_failures: 0,
      duration_seconds: 1.5,
      average_processing_time_seconds: 1.5,
      imported_cko_ids: ["cko-1"],
      items: [{ source_name: "cko.json", cko_id: "cko-1", outcome: "imported", detail: null }],
    });

    render(<BulkImportPanel />);

    expect(screen.getByText("Import completed")).toBeInTheDocument();
    expect(screen.getByText("100%")).toBeInTheDocument(); // Success Rate
  });
});
