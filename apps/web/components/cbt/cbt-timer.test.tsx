import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { CBTTimer } from "./cbt-timer";

describe("CBTTimer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders the initial time as minutes:seconds", () => {
    render(<CBTTimer totalSeconds={125} onExpire={vi.fn()} />);
    expect(screen.getByText("2:05")).toBeInTheDocument();
  });

  it("counts down by one second per tick", () => {
    render(<CBTTimer totalSeconds={10} onExpire={vi.fn()} />);

    act(() => {
      vi.advanceTimersByTime(3000);
    });

    expect(screen.getByText("0:07")).toBeInTheDocument();
  });

  it("calls onExpire when the countdown reaches zero", () => {
    const onExpire = vi.fn();
    render(<CBTTimer totalSeconds={2} onExpire={onExpire} />);

    act(() => {
      vi.advanceTimersByTime(2000);
    });

    expect(onExpire).toHaveBeenCalled();
  });
});
