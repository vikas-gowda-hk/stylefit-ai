import type { Cart, Facets, Page, ProductCard, ProductDetail, Session, TryOn, TryOnService, User } from "@/types/api";

export const user: User = {
  id: "u1",
  email: "asha@example.com",
  full_name: "Asha Rao",
  phone: null,
  role: "customer",
  email_verified: true,
  created_at: "2026-01-01T00:00:00Z",
  profile: { shopping_for: null, height_cm: null, weight_kg: null, preferred_size: null, location: null, has_photo: false },
};
export const session: Session = { access_token: "token-1", expires_in: 900, user };

export function product(overrides: Partial<ProductCard> = {}): ProductCard {
  return {
    id: "p1",
    slug: "crew-tee-navy",
    name: "Crew Tee",
    brand: "Nool & Co",
    brand_slug: "nool",
    category: { slug: "men-t-shirts", name: "T-Shirts", audience: "men" },
    price: 1599,
    colour: { name: "Navy", hex: "#22305f" },
    sizes: [
      { id: "s1", size: "M", stock: 4 },
      { id: "s2", size: "L", stock: 0 },
    ],
    in_stock: true,
    garment_area: "upper_body",
    image: "/api/media/tee.webp",
    hover_image: null,
    rating: null,
    ...overrides,
  };
}

export const detail: ProductDetail = {
  ...product(),
  description: "A soft tee.",
  material: "Cotton",
  fit: "Regular",
  care: "Machine wash",
  styles: ["casual"],
  style_code: null,
  images: [{ id: "i1", url: "/api/media/tee.webp", alt: "Crew Tee in Navy" }],
  variants: [],
  is_active: true,
  is_featured: false,
};

export const page = <T>(items: T[]): Page<T> => ({ items, total: items.length, page: 1, page_size: 12, pages: 1 });

export const facets: Facets = {
  brands: [
    { value: "nool", label: "Nool & Co", count: 2, hex: null },
    { value: "sanje", label: "Sanje", count: 1, hex: null },
  ],
  sizes: [{ value: "M", label: "M", count: 3, hex: null }],
  colours: [{ value: "Navy", label: "Navy", count: 1, hex: "#22305f" }],
  min_price: 599,
  max_price: 1999,
};

export function cart(quantity: number): Cart {
  const items = quantity ? [{ id: "c1", product: product(), product_size_id: "s1", size: "M", quantity, available: 4, line_total: 1599 * quantity, problem: null }] : [];
  return { items, item_count: quantity, subtotal: 1599 * quantity, shipping_fee: 0, total: 1599 * quantity, free_shipping_threshold: 1499, can_checkout: quantity > 0 };
}

export const service: TryOnService = {
  configured: true,
  message: "AI Virtual Try-On is ready.",
  provider: "self_hosted",
  model_name: "FASHN VTON v1.5",
  license_note: null,
  unsaved_retention_hours: 24,
  saved_retention_days: 180,
  max_upload_mb: 10,
  min_width: 384,
  min_height: 512,
};

export function tryOn(overrides: Partial<TryOn> = {}): TryOn {
  return {
    id: "t1",
    status: "completed",
    garment_area: "upper_body",
    provider: "self_hosted",
    model_name: "FASHN VTON v1.5",
    product: product(),
    has_result: true,
    result_width: 576,
    result_height: 864,
    duration_ms: 9000,
    error_message: null,
    is_saved: false,
    expires_at: "2026-12-31T00:00:00Z",
    created_at: "2026-12-30T00:00:00Z",
    ...overrides,
  };
}
