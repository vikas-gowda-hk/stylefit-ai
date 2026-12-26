import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterAll, afterEach, beforeAll, vi } from "vitest";
import { setAccessToken } from "@/services/http";
import { server } from "./server";

// jsdom has no layout engine, so these browser features need simple stand-ins.
window.scrollTo = vi.fn() as unknown as typeof window.scrollTo;
HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
  this.open = true;
};
HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) {
  this.open = false;
};
URL.createObjectURL = () => "blob:test";
URL.revokeObjectURL = () => undefined;

beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  cleanup();
  server.resetHandlers();
  setAccessToken(null);
  localStorage.clear();
});
afterAll(() => server.close());
