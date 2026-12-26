import { screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";
import * as fixtures from "./fixtures";
import { currentPath, renderApp } from "./render";
import { fail, server } from "./server";

describe("product card", () => {
  it("shows the details and actions from the brief", async () => {
    server.use(http.get("/api/products", () => HttpResponse.json(fixtures.page([fixtures.product({ rating: { average: 4.5, count: 2 } })]))));
    renderApp("/shop");
    const card = await screen.findByRole("article", { name: "Crew Tee, Navy" });
    expect(card).toHaveTextContent("₹1,599");
    expect(card).toHaveTextContent("Nool & Co, T-Shirts");
    expect(within(card).getByLabelText("Sizes: M, L sold out")).toBeInTheDocument();
    expect(within(card).getByLabelText("Rated 4.5 out of 5 from 2 reviews")).toBeInTheDocument();
    expect(within(card).getByRole("link", { name: "View product: Crew Tee" })).toHaveAttribute("href", "/products/crew-tee-navy");
    expect(within(card).getByRole("link", { name: "Virtual try-on: Crew Tee" })).toHaveAttribute("href", "/try-on?product=crew-tee-navy");
    expect(within(card).getByRole("button", { name: "Add to wishlist: Crew Tee" })).toBeEnabled();
  });

  it("leaves the rating out when there are no reviews", async () => {
    renderApp("/shop");
    await screen.findByRole("article", { name: "Crew Tee, Navy" });
    expect(screen.queryByLabelText(/^Rated/)).not.toBeInTheDocument();
  });
});

describe("filtering", () => {
  let requests: URL[];
  beforeEach(() => {
    requests = [];
    server.use(
      http.get("/api/products", ({ request }) => {
        requests.push(new URL(request.url));
        return HttpResponse.json({ ...fixtures.page([fixtures.product()]), total: 30, pages: 3 });
      }),
    );
  });
  const last = () => requests.at(-1)!.searchParams;

  it("sends each filter to the API and keeps it in the address", async () => {
    const user = renderApp("/shop/men");
    const panel = within(await screen.findByRole("complementary", { name: "Filters" }));
    await user.click(await panel.findByRole("checkbox", { name: /Nool & Co/ }));
    await user.click(panel.getByRole("checkbox", { name: /Sanje/ }));
    await user.click(panel.getByRole("button", { name: "M" }));
    await user.type(panel.getByLabelText("Highest price"), "1500");
    await user.click(panel.getByRole("button", { name: "Apply price" }));
    await waitFor(() => expect(last().get("max_price")).toBe("1500"));
    expect(last().get("category")).toBe("men");
    expect(last().getAll("brand")).toEqual(["nool", "sanje"]);
    expect(last().getAll("size")).toEqual(["M"]);
    expect(currentPath()).toBe("/shop/men?brand=nool&brand=sanje&size=M&max_price=1500");
  });

  it("restores filters from a shared link and clears them", async () => {
    const user = renderApp("/shop?q=tee&brand=nool&sort=price_asc");
    expect(await screen.findByRole("heading", { name: "Results for “tee”" })).toBeVisible();
    await waitFor(() => expect(last().get("sort")).toBe("price_asc"));
    await user.click(await screen.findByRole("button", { name: "Clear filters" }));
    expect(currentPath()).toBe("/shop?q=tee&sort=price_asc");
  });

  it("goes back to page one when a filter changes", async () => {
    const user = renderApp("/shop?page=3");
    await waitFor(() => expect(last().get("page")).toBe("3"));
    await user.selectOptions(await screen.findByLabelText("Sort by"), "newest");
    await waitFor(() => expect(last().get("sort")).toBe("newest"));
    expect(last().get("page")).toBe("1");
  });

  it("ignores nonsense in the address", async () => {
    renderApp("/shop?sort=evil&page=-4&min_price=abc");
    await waitFor(() => expect(requests.length).toBeGreaterThan(0));
    expect([last().get("sort"), last().get("page"), last().get("min_price")]).toEqual(["featured", "1", null]);
  });
});

describe("states", () => {
  it("offers a way out of an empty result", async () => {
    server.use(http.get("/api/products", () => HttpResponse.json(fixtures.page([]))));
    renderApp("/shop?q=spacesuit");
    expect(await screen.findByRole("heading", { name: "Nothing matches that" })).toBeVisible();
  });

  it("can retry after an error", async () => {
    server.use(http.get("/api/products", () => fail(500, "internal_error", "Something went wrong on our side."), { once: true }));
    const user = renderApp("/shop");
    await user.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("article", { name: "Crew Tee, Navy" })).toBeVisible();
  });

  it("shows a missing page for an unknown address", async () => {
    renderApp("/nowhere");
    expect(await screen.findByRole("heading", { name: "This page does not exist" })).toBeVisible();
  });
});

describe("cart and wishlist", () => {
  it("needs a size before adding, then adds it", async () => {
    let body: unknown;
    server.use(
      http.post("/api/cart", async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(fixtures.cart(1), { status: 201 });
      }),
    );
    const user = renderApp("/products/crew-tee-navy", { as: fixtures.user });
    await screen.findByRole("link", { name: "Your account" });
    await user.click(await screen.findByRole("button", { name: "Add to cart" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Choose a size first.");
    expect(screen.getByRole("button", { name: "L, sold out" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "M" }));
    await user.click(screen.getByRole("button", { name: "Add to cart" }));
    expect(await screen.findByText("Added to your cart.")).toBeVisible();
    expect(body).toEqual({ product_size_id: "s1", quantity: 1 });
    expect(screen.getByRole("link", { name: "Cart, 1" })).toBeVisible();
  });

  it("sends a guest to sign in", async () => {
    const user = renderApp("/products/crew-tee-navy");
    await user.click(await screen.findByRole("button", { name: "Save" }));
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeVisible();
  });

  it("changes the quantity and shows the new total", async () => {
    server.use(
      http.get("/api/cart", () => HttpResponse.json(fixtures.cart(1))),
      http.put("/api/cart/c1", async ({ request }) => HttpResponse.json(fixtures.cart(((await request.json()) as { quantity: number }).quantity))),
    );
    const user = renderApp("/cart", { as: fixtures.user });
    expect(await screen.findByRole("button", { name: "Decrease quantity" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Increase quantity" }));
    const summary = screen.getByRole("region", { name: "Order summary" });
    await waitFor(() => expect(summary).toHaveTextContent("Estimated total₹3,198"));
  });

  it("explains why checkout is blocked", async () => {
    const blocked = fixtures.cart(1);
    blocked.items[0]!.problem = "Size M is sold out. Choose another size or remove it.";
    server.use(http.get("/api/cart", () => HttpResponse.json({ ...blocked, can_checkout: false })));
    renderApp("/cart", { as: fixtures.user });
    expect(await screen.findByRole("alert")).toHaveTextContent("Size M is sold out.");
    expect(screen.queryByRole("link", { name: "Go to checkout" })).not.toBeInTheDocument();
  });
});
