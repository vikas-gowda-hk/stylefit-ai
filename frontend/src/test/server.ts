import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import * as fixtures from "./fixtures";

/** Default answers. Tests override the ones they care about with `server.use`. */
export const server = setupServer(
  http.post("/api/auth/refresh", () => fail(401, "session_expired", "Your session expired. Sign in again.")),
  http.get("/api/cart", () => HttpResponse.json(fixtures.cart(0))),
  http.get("/api/wishlist", () => HttpResponse.json([])),
  http.get("/api/categories", () => HttpResponse.json([])),
  http.get("/api/brands", () => HttpResponse.json([])),
  http.get("/api/products/facets", () => HttpResponse.json(fixtures.facets)),
  http.get("/api/products", () => HttpResponse.json(fixtures.page([fixtures.product()]))),
  http.get("/api/products/:ref", () => HttpResponse.json(fixtures.detail)),
  http.get("/api/products/:ref/reviews", () => HttpResponse.json({ items: [], rating: null, can_review: false })),
  http.get("/api/recommendations", () => HttpResponse.json({ personalised: false, items: [] })),
  http.get("/api/recommendations/trending", () => HttpResponse.json({ basis: "newest", items: [] })),
  http.get("/api/recommendations/outfits", () => HttpResponse.json([])),
  http.get("/api/recommendations/similar/:ref", () => HttpResponse.json([])),
  http.get("/api/tryon/status", () => HttpResponse.json(fixtures.service)),
  http.get("/api/tryon/history", () => HttpResponse.json(fixtures.page([]))),
  http.get("/api/users/me/dashboard", () =>
    HttpResponse.json({ order_count: 0, wishlist_count: 0, saved_tryon_count: 0, cart_count: 0, recent_orders: [], recent_tryons: [], activity: [] }),
  ),
);

export function fail(status: number, code: string, message: string, fields?: Record<string, string>) {
  return HttpResponse.json({ error: { code, message, ...(fields ? { fields } : {}) } }, { status });
}
