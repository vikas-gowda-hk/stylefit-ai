/** Response and request shapes of the StyleFit AI API. Keep in step with backend/app/schemas. */

export type Audience = "men" | "women" | "unisex";
export type GarmentArea = "upper_body" | "lower_body" | "full_body";
export type SortKey = "featured" | "newest" | "price_asc" | "price_desc" | "name";
export type OrderStatus = "placed" | "packed" | "shipped" | "delivered" | "cancelled";
export type PaymentMethod = "mock_card" | "cash_on_delivery";
export type TryOnStatus = "queued" | "processing" | "completed" | "failed";

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Profile {
  shopping_for: Audience | null;
  height_cm: number | null;
  weight_kg: number | null;
  preferred_size: string | null;
  location: string | null;
  has_photo: boolean;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  role: "customer" | "admin";
  email_verified: boolean;
  created_at: string;
  profile: Profile;
}

export interface Session {
  access_token: string;
  expires_in: number;
  user: User;
}

export interface Preferences {
  styles: string[];
  colours: string[];
  brands: string[];
  categories: string[];
}

export interface AddressInput {
  full_name: string;
  phone: string;
  line1: string;
  line2?: string | null;
  city: string;
  state: string;
  pincode: string;
  is_default?: boolean;
}
export interface Address extends AddressInput {
  id: string;
  is_default: boolean;
}

export interface Brand {
  id: string;
  slug: string;
  name: string;
  description: string;
  product_count: number;
}

export interface Category {
  id: string;
  slug: string;
  name: string;
  garment_area: GarmentArea | null;
  product_count: number;
  children: Category[];
}

export interface Colour {
  name: string;
  hex: string;
}
export interface ProductSize {
  id: string;
  size: string;
  stock: number;
}
export interface Rating {
  average: number;
  count: number;
}

export interface ProductCard {
  id: string;
  slug: string;
  name: string;
  brand: string;
  brand_slug: string;
  category: { slug: string; name: string; audience: string };
  price: number;
  colour: Colour;
  sizes: ProductSize[];
  in_stock: boolean;
  garment_area: GarmentArea;
  image: string | null;
  hover_image: string | null;
  rating: Rating | null;
}

export interface ProductDetail extends ProductCard {
  description: string;
  material: string;
  fit: string;
  care: string;
  styles: string[];
  style_code: string | null;
  images: { id: string; url: string; alt: string }[];
  variants: { slug: string; colour: Colour; image: string | null; in_stock: boolean }[];
  is_active: boolean;
  is_featured: boolean;
}

export interface ProductInput {
  name: string;
  brand_id: string;
  category_id: string;
  price: number;
  colour_name: string;
  colour_hex: string;
  material: string;
  fit: string;
  care: string;
  description: string;
  styles: string[];
  style_code: string | null;
  garment_area: GarmentArea;
  is_featured: boolean;
  is_active: boolean;
  sizes: { size: string; stock: number }[];
}

export interface Facet {
  value: string;
  label: string;
  count: number;
  hex: string | null;
}
export interface Facets {
  brands: Facet[];
  sizes: Facet[];
  colours: Facet[];
  min_price: number;
  max_price: number;
}

export interface ProductQuery {
  q?: string;
  category?: string;
  brand?: string[];
  size?: string[];
  colour?: string[];
  min_price?: number;
  max_price?: number;
  in_stock?: boolean;
  sort?: SortKey;
  page?: number;
  page_size?: number;
}

export interface Reviews {
  items: { id: string; author: string; rating: number; comment: string; created_at: string; is_mine: boolean }[];
  rating: Rating | null;
  can_review: boolean;
}

export interface RecommendationItem {
  product: ProductCard;
  reason: string;
}
export interface Recommendations {
  personalised: boolean;
  items: RecommendationItem[];
}
export interface Trending {
  basis: "activity" | "newest";
  items: ProductCard[];
}
export interface Outfit {
  title: string;
  reason: string;
  items: ProductCard[];
  total: number;
}

export interface CartItem {
  id: string;
  product: ProductCard;
  product_size_id: string;
  size: string;
  quantity: number;
  available: number;
  line_total: number;
  problem: string | null;
}
export interface Cart {
  items: CartItem[];
  item_count: number;
  subtotal: number;
  shipping_fee: number;
  total: number;
  free_shipping_threshold: number;
  can_checkout: boolean;
}

export interface OrderInput {
  address_id?: string;
  address?: AddressInput;
  save_address?: boolean;
  payment_method: PaymentMethod;
  mock_payment_token?: "mock_approve" | "mock_decline";
}
export interface Order {
  id: string;
  number: string;
  status: OrderStatus;
  payment_method: PaymentMethod;
  payment_status: "pending" | "paid" | "refunded" | "void";
  payment_reference: string | null;
  is_mock_payment: boolean;
  subtotal: number;
  shipping_fee: number;
  total: number;
  item_count: number;
  address: Omit<Address, "id" | "is_default">;
  items: {
    id: string;
    product_id: string | null;
    product_name: string;
    brand_name: string;
    colour_name: string;
    size: string;
    image: string | null;
    unit_price: number;
    quantity: number;
    line_total: number;
  }[];
  can_cancel: boolean;
  next_statuses: OrderStatus[];
  created_at: string;
  updated_at: string;
  customer_email: string | null;
}

export interface TryOnService {
  configured: boolean;
  message: string;
  provider: string | null;
  model_name: string | null;
  license_note: string | null;
  unsaved_retention_hours: number;
  saved_retention_days: number;
  max_upload_mb: number;
  min_width: number;
  min_height: number;
}
export interface PhotoValidation {
  ok: boolean;
  width: number;
  height: number;
  checks: { code: string; message: string; blocking: boolean }[];
}
export interface TryOn {
  id: string;
  status: TryOnStatus;
  garment_area: GarmentArea;
  provider: string;
  model_name: string | null;
  product: ProductCard | null;
  has_result: boolean;
  result_width: number | null;
  result_height: number | null;
  duration_ms: number | null;
  error_message: string | null;
  is_saved: boolean;
  expires_at: string;
  created_at: string;
}

export interface UserDashboard {
  order_count: number;
  wishlist_count: number;
  saved_tryon_count: number;
  cart_count: number;
  recent_orders: Order[];
  recent_tryons: TryOn[];
  activity: { kind: "order" | "wishlist" | "view" | "tryon"; text: string; link: string | null; at: string }[];
}

export interface AdminDashboard {
  revenue: number;
  orders_total: number;
  orders_open: number;
  customers: number;
  active_products: number;
  daily: { day: string; orders: number; revenue: number; tryons: number }[];
  low_stock: { product_id: string; name: string; colour: string; size: string; stock: number }[];
  recent_orders: Order[];
  tryon: {
    configured: boolean;
    message: string;
    total: number;
    completed: number;
    failed: number;
    average_seconds: number | null;
    top_products: { name: string; count: number }[];
  };
}
export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  role: "customer" | "admin";
  is_active: boolean;
  email_verified: boolean;
  order_count: number;
  created_at: string;
  last_login_at: string | null;
}
