import type * as T from "@/types/api";
import { request, requestBlob } from "./http";

const body = (method: string, data: unknown) => ({ method, body: data });

function form(fields: Record<string, string | Blob>): FormData {
  const data = new FormData();
  for (const [key, value] of Object.entries(fields)) data.append(key, value);
  return data;
}

export const authApi = {
  register: (data: { full_name: string; email: string; phone?: string; password: string; confirm_password: string }) =>
    request<{ message: string; session: T.Session | null }>("/auth/register", body("POST", data)),
  login: (data: { email: string; password: string }) => request<T.Session>("/auth/login", body("POST", data)),
  logout: () => request<{ message: string }>("/auth/logout", { method: "POST" }),
  forgotPassword: (email: string) => request<{ message: string }>("/auth/forgot-password", body("POST", { email })),
  resetPassword: (data: { token: string; password: string }) => request<{ message: string }>("/auth/reset-password", body("POST", data)),
  verifyEmail: (token: string) => request<{ message: string }>("/auth/verify-email", body("POST", { token })),
  resendVerification: (email: string) => request<{ message: string }>("/auth/resend-verification", body("POST", { email })),
  changePassword: (data: { current_password: string; new_password: string }) => request<T.Session>("/auth/change-password", body("POST", data)),
};

export type UserUpdate = Partial<Omit<T.Profile, "has_photo">> & { full_name?: string; phone?: string | null; email?: string; current_password?: string };

export const userApi = {
  update: (data: UserUpdate) => request<T.User>("/users/me", body("PUT", data)),
  remove: (password: string) => request<void>("/users/me", body("DELETE", { password })),
  dashboard: () => request<T.UserDashboard>("/users/me/dashboard"),
  preferences: () => request<T.Preferences>("/users/me/preferences"),
  savePreferences: (data: T.Preferences) => request<T.Preferences>("/users/me/preferences", body("PUT", data)),
  uploadPhoto: (photo: File) => request<T.User>("/users/me/photo", body("PUT", form({ photo }))),
  deletePhoto: () => request<T.User>("/users/me/photo", { method: "DELETE" }),
  addresses: () => request<T.Address[]>("/users/me/addresses"),
  addAddress: (data: T.AddressInput) => request<T.Address>("/users/me/addresses", body("POST", data)),
  updateAddress: (id: string, data: T.AddressInput) => request<T.Address>(`/users/me/addresses/${id}`, body("PUT", data)),
  deleteAddress: (id: string) => request<void>(`/users/me/addresses/${id}`, { method: "DELETE" }),
};

export const catalogueApi = {
  products: (query: T.ProductQuery, signal?: AbortSignal) => request<T.Page<T.ProductCard>>("/products", { query: { ...query }, signal }),
  facets: (query: Pick<T.ProductQuery, "q" | "category">) => request<T.Facets>("/products/facets", { query: { ...query } }),
  product: (ref: string) => request<T.ProductDetail>(`/products/${encodeURIComponent(ref)}`),
  categories: () => request<T.Category[]>("/categories"),
  brands: () => request<T.Brand[]>("/brands"),
  reviews: (ref: string) => request<T.Reviews>(`/products/${ref}/reviews`),
  saveReview: (ref: string, data: { rating: number; comment: string }) => request<T.Reviews>(`/products/${ref}/reviews`, body("PUT", data)),
  deleteReview: (ref: string) => request<T.Reviews>(`/products/${ref}/reviews`, { method: "DELETE" }),
};

export const recommendationApi = {
  forMe: (limit = 8) => request<T.Recommendations>("/recommendations", { query: { limit } }),
  trending: (limit = 8) => request<T.Trending>("/recommendations/trending", { query: { limit } }),
  outfits: () => request<T.Outfit[]>("/recommendations/outfits"),
  similar: (ref: string, limit = 4) => request<T.RecommendationItem[]>(`/recommendations/similar/${ref}`, { query: { limit } }),
};

export const cartApi = {
  get: () => request<T.Cart>("/cart"),
  add: (product_size_id: string, quantity = 1) => request<T.Cart>("/cart", body("POST", { product_size_id, quantity })),
  update: (id: string, data: { quantity?: number; product_size_id?: string }) => request<T.Cart>(`/cart/${id}`, body("PUT", data)),
  remove: (id: string) => request<T.Cart>(`/cart/${id}`, { method: "DELETE" }),
};

export const wishlistApi = {
  get: () => request<T.ProductCard[]>("/wishlist"),
  add: (product_id: string) => request<T.ProductCard[]>("/wishlist", body("POST", { product_id })),
  remove: (product_id: string) => request<T.ProductCard[]>(`/wishlist/${product_id}`, { method: "DELETE" }),
};

export const orderApi = {
  create: (data: T.OrderInput) => request<T.Order>("/orders", body("POST", data)),
  list: (page = 1) => request<T.Page<T.Order>>("/orders", { query: { page } }),
  get: (id: string) => request<T.Order>(`/orders/${id}`),
  cancel: (id: string) => request<T.Order>(`/orders/${id}/cancel`, { method: "POST" }),
};

export const tryOnApi = {
  service: () => request<T.TryOnService>("/tryon/status"),
  validatePhoto: (photo: File, garment_area: T.GarmentArea) => request<T.PhotoValidation>("/tryon/validate-photo", body("POST", form({ photo, garment_area }))),
  create: (data: { photo: File; product_id: string; garment_area: T.GarmentArea }) =>
    request<T.TryOn>("/tryon", body("POST", form({ ...data, consent: "true" }))),
  get: (id: string) => request<T.TryOn>(`/tryon/${id}`),
  history: (page = 1, saved = false) => request<T.Page<T.TryOn>>("/tryon/history", { query: { page, saved } }),
  setSaved: (id: string, saved: boolean) => request<T.TryOn>(`/tryon/${id}`, body("PATCH", { saved })),
  remove: (id: string) => request<void>(`/tryon/${id}`, { method: "DELETE" }),
  removeAll: () => request<{ message: string }>("/tryon/history", { method: "DELETE" }),
  image: (id: string, kind: "photo" | "result", signal?: AbortSignal) => requestBlob(`/tryon/${id}/${kind}`, signal),
};

export const adminApi = {
  dashboard: () => request<T.AdminDashboard>("/admin/dashboard"),
  users: (query: { q?: string; page?: number }) => request<T.Page<T.AdminUser>>("/admin/users", { query }),
  updateUser: (id: string, data: { is_active?: boolean; role?: T.AdminUser["role"] }) => request<T.AdminUser>(`/admin/users/${id}`, body("PATCH", data)),
  orders: (query: { q?: string; status?: string; page?: number }) => request<T.Page<T.Order>>("/admin/orders", { query }),
  updateOrder: (id: string, status: T.OrderStatus) => request<T.Order>(`/admin/orders/${id}`, body("PATCH", { status })),
  products: (query: { q?: string; page?: number }) => request<T.Page<T.ProductDetail>>("/admin/products", { query }),
  product: (id: string) => request<T.ProductDetail>(`/admin/products/${id}`),
  createProduct: (data: T.ProductInput) => request<T.ProductDetail>("/products", body("POST", data)),
  updateProduct: (id: string, data: T.ProductInput) => request<T.ProductDetail>(`/products/${id}`, body("PUT", data)),
  deleteProduct: (id: string) => request<void>(`/products/${id}`, { method: "DELETE" }),
  addImage: (id: string, image: File, alt: string) => request<T.ProductDetail>(`/products/${id}/images`, body("POST", form({ image, alt }))),
  deleteImage: (id: string, imageId: string) => request<T.ProductDetail>(`/products/${id}/images/${imageId}`, { method: "DELETE" }),
  saveBrand: (data: Pick<T.Brand, "name" | "slug" | "description">, id?: string) =>
    request<T.Brand>(id ? `/brands/${id}` : "/brands", body(id ? "PUT" : "POST", data)),
  deleteBrand: (id: string) => request<void>(`/brands/${id}`, { method: "DELETE" }),
  saveCategory: (data: { name: string; slug: string; parent_id: string | null; garment_area: T.GarmentArea | null; sort_order: number }, id?: string) =>
    request<T.Category[]>(id ? `/categories/${id}` : "/categories", body(id ? "PUT" : "POST", data)),
  deleteCategory: (id: string) => request<void>(`/categories/${id}`, { method: "DELETE" }),
};
