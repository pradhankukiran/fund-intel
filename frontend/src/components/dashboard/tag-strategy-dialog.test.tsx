import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api", () => ({
  tagStrategy: vi.fn(),
}));

import { tagStrategy } from "@/lib/api";

import { TagStrategyDialog } from "./tag-strategy-dialog";

const mockedTag = tagStrategy as unknown as ReturnType<typeof vi.fn>;

describe("TagStrategyDialog", () => {
  beforeEach(() => {
    mockedTag.mockReset();
  });

  it("does not render dialog content when closed", () => {
    render(
      <TagStrategyDialog open={false} onOpenChange={() => {}} tradeIds={[1, 2]} />,
    );
    expect(screen.queryByText("Tag strategy")).not.toBeInTheDocument();
  });

  it("submits the first common tag by default and calls onTagged", async () => {
    const user = userEvent.setup();
    const onOpenChange = vi.fn();
    const onTagged = vi.fn();
    mockedTag.mockResolvedValueOnce({ updated: 3 });

    render(
      <TagStrategyDialog
        open
        onOpenChange={onOpenChange}
        tradeIds={[7, 8, 9]}
        onTagged={onTagged}
      />,
    );

    await user.click(screen.getByRole("button", { name: /apply tag/i }));

    await waitFor(() => {
      expect(mockedTag).toHaveBeenCalledWith([7, 8, 9], "momentum");
    });
    expect(onTagged).toHaveBeenCalledWith(3, "momentum");
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("uses the custom tag when the user types one", async () => {
    const user = userEvent.setup();
    mockedTag.mockResolvedValueOnce({ updated: 1 });

    render(
      <TagStrategyDialog open onOpenChange={() => {}} tradeIds={[42]} />,
    );

    await user.type(screen.getByLabelText(/custom tag/i), "gamma-scalp");
    await user.click(screen.getByRole("button", { name: /apply tag/i }));

    await waitFor(() => {
      expect(mockedTag).toHaveBeenCalledWith([42], "gamma-scalp");
    });
  });

  it("surfaces an error message when the API rejects", async () => {
    const user = userEvent.setup();
    mockedTag.mockRejectedValueOnce(new Error("API 422: bad trade id"));

    render(
      <TagStrategyDialog open onOpenChange={() => {}} tradeIds={[1]} />,
    );

    await user.click(screen.getByRole("button", { name: /apply tag/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/bad trade id/i);
  });
});
