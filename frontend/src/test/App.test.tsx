import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { ThemeProvider } from "../context/ThemeContext";
import { Login } from "../pages/Login";
import { AIChat } from "../pages/AIChat";
import { aiApi, authApi } from "../services/api";

vi.mock("../services/api", () => ({
  authApi: {
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    me: vi.fn(),
  },
  aiApi: {
    chat: vi.fn(),
    sessions: vi.fn().mockResolvedValue([]),
  },
}));

describe("HR Copilot Frontend Smoke Tests", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    vi.mocked(aiApi.sessions).mockResolvedValue([]);
  });

  it("renders login form and submits credentials via authApi", async () => {
    vi.mocked(authApi.login).mockResolvedValue({
      access_token: "acc-1",
      refresh_token: "ref-1",
      token_type: "bearer",
      user: {
        id: "u-1",
        email: "admin@hrcopilot.dev",
        role: "ADMIN",
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    render(
      <ThemeProvider>
        <AuthProvider>
          <MemoryRouter>
            <Login />
          </MemoryRouter>
        </AuthProvider>
      </ThemeProvider>
    );

    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith("admin@hrcopilot.dev", "Admin@123");
    });
    expect(localStorage.getItem("hr_access_token")).toBe("acc-1");
  });

  it("opens confirmation dialog on needs_confirmation and re-posts with confirmed=true", async () => {
    vi.mocked(aiApi.chat)
      .mockResolvedValueOnce({
        response: "Please confirm approval of leave request.",
        tool_results: [],
        needs_confirmation: true,
        pending_actions: [
          {
            id: "call_1",
            name: "approve_leave",
            arguments: { leave_id: "l-1", approver_id: "EMP002" },
          },
        ],
        session_id: "sess-1",
        suggested_questions: [],
      })
      .mockResolvedValueOnce({
        response: "Leave request approved.",
        tool_results: [{ tool_name: "approve_leave", arguments: {}, success: true, result: {} }],
        needs_confirmation: false,
        pending_actions: [],
        session_id: "sess-1",
        suggested_questions: [],
      });

    render(
      <ThemeProvider>
        <AuthProvider>
          <MemoryRouter>
            <AIChat />
          </MemoryRouter>
        </AuthProvider>
      </ThemeProvider>
    );

    const input = screen.getByPlaceholderText(/ask about headcount/i);
    fireEvent.change(input, { target: { value: "Approve leave l-1" } });
    fireEvent.submit(input.closest("form")!);

    await waitFor(() => {
      expect(screen.getByText(/confirm sensitive hr action/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /confirm & execute/i }));

    await waitFor(() => {
      expect(aiApi.chat).toHaveBeenNthCalledWith(
        2,
        expect.objectContaining({
          confirmed: true,
          session_id: "sess-1",
        })
      );
    });
  });
});
