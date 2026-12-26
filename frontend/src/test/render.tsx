import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { MemoryRouter, useLocation } from "react-router-dom";
import App from "@/App";
import { AuthProvider } from "@/context/auth";
import { ToastProvider } from "@/context/toast";
import type { User } from "@/types/api";
import * as fixtures from "./fixtures";
import { server } from "./server";

function CurrentPath() {
  const { pathname, search } = useLocation();
  return <output data-testid="path">{pathname + search}</output>;
}

/** Render the whole app at a path. Pass a user to start signed in, through the real refresh flow. */
export function renderApp(path: string, { as }: { as?: User } = {}) {
  if (as) {
    localStorage.setItem("stylefit.signedIn", "1");
    server.use(http.post("/api/auth/refresh", () => HttpResponse.json({ ...fixtures.session, user: as })));
  }
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <ToastProvider>
          <AuthProvider>
            <App />
          </AuthProvider>
        </ToastProvider>
        <CurrentPath />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return userEvent.setup();
}

export const currentPath = () => screen.getByTestId("path").textContent;
