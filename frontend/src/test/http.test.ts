import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { ApiError, queryString, request, setAccessToken, setSessionLostHandler } from "@/services/http";
import * as fixtures from "./fixtures";
import { fail, server } from "./server";

describe("API client", () => {
  it("refreshes an expired token once, even for parallel requests, then retries", async () => {
    let refreshes = 0;
    server.use(
      http.post("/api/auth/refresh", () => {
        refreshes += 1;
        return HttpResponse.json({ ...fixtures.session, access_token: "fresh" });
      }),
      http.get("/api/cart", ({ request: r }) => (r.headers.get("authorization") === "Bearer fresh" ? HttpResponse.json(fixtures.cart(1)) : fail(401, "token_expired", "Expired"))),
    );
    setAccessToken("stale");
    const results = await Promise.all([request("/cart"), request("/cart"), request("/cart")]);
    expect(results).toHaveLength(3);
    expect(refreshes).toBe(1);
  });

  it("reports a lost session when the refresh is refused", async () => {
    server.use(http.get("/api/cart", () => fail(401, "token_expired", "Expired")));
    const lost = vi.fn();
    setSessionLostHandler(lost);
    setAccessToken("stale");
    await expect(request("/cart")).rejects.toMatchObject({ status: 401 });
    expect(lost).toHaveBeenCalledOnce();
  });

  it("does not sign people out when the server is briefly unavailable", async () => {
    server.use(
      http.get("/api/cart", () => fail(401, "token_expired", "Expired")),
      http.post("/api/auth/refresh", () => new HttpResponse(null, { status: 503 })),
    );
    const lost = vi.fn();
    setSessionLostHandler(lost);
    setAccessToken("stale");
    await expect(request("/cart")).rejects.toBeInstanceOf(ApiError);
    expect(lost).not.toHaveBeenCalled();
  });

  it("explains network failures and unreadable answers in plain words", async () => {
    server.use(http.get("/api/cart", () => HttpResponse.error()));
    await expect(request("/cart")).rejects.toThrow("We could not reach the server.");
    server.use(http.get("/api/cart", () => new HttpResponse("<html>Bad gateway</html>", { status: 502 })));
    await expect(request("/cart")).rejects.toThrow("The server is not responding properly.");
  });

  it("builds query strings with repeated keys and without empty values", () => {
    expect(queryString({ q: "red & blue", brand: ["a", "b"], page: 2, in_stock: false, sort: "", max: undefined })).toBe("?q=red+%26+blue&brand=a&brand=b&page=2");
    expect(queryString({})).toBe("");
  });
});
