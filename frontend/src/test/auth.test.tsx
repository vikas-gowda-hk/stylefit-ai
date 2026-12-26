import { screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import * as fixtures from "./fixtures";
import { currentPath, renderApp } from "./render";
import { fail, server } from "./server";

describe("sign in", () => {
  it("checks the form before calling the server", async () => {
    const user = renderApp("/login");
    await user.type(await screen.findByLabelText("Email"), "not-an-email");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Enter a valid email, like name@example.com.")).toBeVisible();
    expect(screen.getByText("Enter your password.")).toBeVisible();
    expect(screen.getByLabelText("Email")).toHaveAttribute("aria-invalid", "true");
  });

  it("shows the server's message when the password is wrong", async () => {
    server.use(http.post("/api/auth/login", () => fail(401, "invalid_credentials", "The email or password is incorrect.")));
    const user = renderApp("/login");
    await user.type(await screen.findByLabelText("Email"), "asha@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong-pass-1");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("The email or password is incorrect.");
    expect(currentPath()).toBe("/login");
  });

  it("returns to the page that asked for it", async () => {
    server.use(http.post("/api/auth/login", () => HttpResponse.json(fixtures.session)));
    const user = renderApp("/cart");
    await user.type(await screen.findByLabelText("Email"), "asha@example.com");
    await user.type(screen.getByLabelText("Password"), "Sunrise-2026");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("heading", { name: "Your cart is empty" })).toBeVisible();
    expect(currentPath()).toBe("/cart");
  });
});

describe("registration", () => {
  const fill = async (user: ReturnType<typeof renderApp>, confirm = "Monsoon-42") => {
    await user.type(await screen.findByLabelText("Full name"), "Ravi Kumar");
    await user.type(screen.getByLabelText("Email"), "ravi@example.com");
    await user.type(screen.getByLabelText("Password"), "Monsoon-42");
    await user.type(screen.getByLabelText("Confirm password"), confirm);
    await user.click(screen.getByRole("button", { name: "Create account" }));
  };

  it("rejects passwords that do not match", async () => {
    await fill(renderApp("/register"), "Monsoon-43");
    expect(await screen.findByText("The two passwords do not match.")).toBeVisible();
  });

  it("puts a server error next to its field", async () => {
    server.use(http.post("/api/auth/register", () => fail(409, "email_taken", "Taken.", { email: "This email is already registered." })));
    await fill(renderApp("/register"));
    expect(await screen.findByText("This email is already registered.")).toBeVisible();
    expect(screen.getByLabelText("Email")).toHaveAttribute("aria-invalid", "true");
  });

  it("opens the account and leaves out an empty phone number", async () => {
    let sent: unknown;
    server.use(
      http.post("/api/auth/register", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ message: "ok", session: { ...fixtures.session, user: { ...fixtures.user, full_name: "Ravi Kumar" } } }, { status: 201 });
      }),
    );
    await fill(renderApp("/register"));
    expect(await screen.findByRole("heading", { name: "Hello, Ravi" })).toBeVisible();
    expect(sent).not.toHaveProperty("phone");
  });
});

describe("protected pages", () => {
  it("send guests to sign in", async () => {
    renderApp("/orders");
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeVisible();
  });

  it("restore the session after a reload", async () => {
    renderApp("/account", { as: fixtures.user });
    expect(await screen.findByRole("heading", { name: "Hello, Asha" })).toBeVisible();
  });

  it("keep customers out of the admin area", async () => {
    renderApp("/admin", { as: fixtures.user });
    expect(await screen.findByRole("heading", { name: "This area is for store admins" })).toBeVisible();
  });

  it("forget the user when signing out", async () => {
    server.use(http.post("/api/auth/logout", () => HttpResponse.json({ message: "ok" })));
    const user = renderApp("/account", { as: fixtures.user });
    await user.click(await screen.findByRole("button", { name: "Sign out" }));
    await waitFor(() => expect(currentPath()).toBe("/"));
    expect(screen.getByRole("link", { name: "Sign in" })).toBeVisible();
    expect(localStorage.getItem("stylefit.signedIn")).toBeNull();
  });
});
