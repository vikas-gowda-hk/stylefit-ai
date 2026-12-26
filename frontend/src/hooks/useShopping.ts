import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { cartApi, wishlistApi } from "@/services/api";
import type { Cart, ProductCard } from "@/types/api";
import { errorMessage } from "@/utils/validation";

/** Returns a guard that sends guests to sign in, then brings them back to this page. */
export function useRequireSignIn(): () => boolean {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const toast = useToast();
  return () => {
    if (user) return true;
    toast.success("Sign in to continue. We will bring you straight back.");
    navigate("/login", { state: { from: location.pathname + location.search } });
    return false;
  };
}

export function useCart() {
  const { user } = useAuth();
  const client = useQueryClient();
  const toast = useToast();
  const requireSignIn = useRequireSignIn();
  const query = useQuery({ queryKey: ["cart"], queryFn: cartApi.get, enabled: Boolean(user) });
  const store = (cart: Cart) => client.setQueryData(["cart"], cart);
  const onError = (error: unknown) => {
    toast.error(errorMessage(error));
    void client.invalidateQueries({ queryKey: ["cart"] });
  };

  const add = useMutation({
    mutationFn: ({ sizeId, quantity = 1 }: { sizeId: string; quantity?: number }) => cartApi.add(sizeId, quantity),
    onSuccess: (cart) => {
      store(cart);
      toast.success("Added to your cart.", { label: "View cart", to: "/cart" });
    },
    onError,
  });
  const update = useMutation({
    mutationFn: ({ id, ...data }: { id: string; quantity?: number; product_size_id?: string }) => cartApi.update(id, data),
    onSuccess: store,
    onError,
  });
  const remove = useMutation({ mutationFn: cartApi.remove, onSuccess: store, onError });

  return {
    ...query,
    cart: user ? query.data : undefined,
    count: user ? (query.data?.item_count ?? 0) : 0,
    add: (sizeId: string, quantity?: number) => requireSignIn() && add.mutate({ sizeId, quantity }),
    addAsync: add.mutateAsync,
    isAdding: add.isPending,
    update: update.mutate,
    remove: remove.mutate,
    isChanging: update.isPending || remove.isPending,
  };
}

export function useWishlist() {
  const { user } = useAuth();
  const client = useQueryClient();
  const toast = useToast();
  const requireSignIn = useRequireSignIn();
  const query = useQuery({ queryKey: ["wishlist"], queryFn: wishlistApi.get, enabled: Boolean(user) });
  const items = user ? (query.data ?? []) : [];

  const toggle = useMutation({
    mutationFn: ({ product, saved }: { product: ProductCard; saved: boolean }) => (saved ? wishlistApi.remove(product.id) : wishlistApi.add(product.id)),
    onSuccess: (list, { saved }) => {
      client.setQueryData(["wishlist"], list);
      void client.invalidateQueries({ queryKey: ["recommendations"] });
      if (saved) toast.success("Removed from your wishlist.");
      else toast.success("Saved to your wishlist.", { label: "View wishlist", to: "/wishlist" });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return {
    ...query,
    items,
    has: (id: string) => items.some((item) => item.id === id),
    toggle: (product: ProductCard) => requireSignIn() && toggle.mutate({ product, saved: items.some((item) => item.id === product.id) }),
    isChanging: toggle.isPending,
  };
}
