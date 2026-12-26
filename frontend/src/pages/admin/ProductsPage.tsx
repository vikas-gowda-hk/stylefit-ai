import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Boxes, Plus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { AdminSearch, AdminTable } from "@/components/admin/AdminTable";
import { ProductImage } from "@/components/product/ProductCard";
import { Button, ButtonLink, ConfirmDialog, EmptyState, ErrorState, PageHeader, Pagination, Spinner } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { adminApi } from "@/services/api";
import type { ProductDetail } from "@/types/api";
import { capitalise, formatPrice } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

export default function ProductsPage() {
  usePageTitle("Manage products");
  const client = useQueryClient();
  const toast = useToast();
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [deleting, setDeleting] = useState<ProductDetail | null>(null);
  const products = useQuery({ queryKey: ["admin", "products", q, page], queryFn: () => adminApi.products({ q, page }), placeholderData: keepPreviousData });
  const remove = useMutation({
    mutationFn: adminApi.deleteProduct,
    onSuccess: () => {
      toast.success(`${deleting?.name} is deleted.`);
      setDeleting(null);
      void client.invalidateQueries();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  return (
    <div>
      <PageHeader title="Products" action={<ButtonLink to="/admin/products/new" icon={Plus}>Add product</ButtonLink>} />
      <AdminSearch label="Search products" onSearch={(text) => { setQ(text); setPage(1); }} />
      <div className="mt-6">
        {products.isLoading ? (
          <Spinner label="Loading products" />
        ) : products.isError ? (
          <ErrorState message={errorMessage(products.error)} onRetry={() => void products.refetch()} />
        ) : products.data?.items.length ? (
          <>
            <AdminTable label="Products" head={["Product", "Category", "Price", "Stock", "Visibility", "Actions"]}>
              {products.data.items.map((product) => {
                const stock = product.sizes.reduce((sum, size) => sum + size.stock, 0);
                return (
                  <tr key={product.id}>
                    <td>
                      <Link to={`/admin/products/${product.id}`} className="flex items-center gap-3 underline-offset-4 hover:underline">
                        <span className="aspect-3/4 w-10 shrink-0 rounded-sm bg-tile">{product.image && <ProductImage src={product.image} alt="" />}</span>
                        <span>
                          <span className="block font-semibold">{product.name}</span>
                          <span className="block text-sm text-muted">
                            {product.brand}, {product.colour.name}
                          </span>
                        </span>
                      </Link>
                    </td>
                    <td>
                      {capitalise(product.category.audience)}, {product.category.name}
                    </td>
                    <td className="tabular-nums">{formatPrice(product.price)}</td>
                    <td className="tabular-nums">{stock || "Sold out"}</td>
                    <td>{product.is_active ? "On sale" : "Hidden"}</td>
                    <td className="whitespace-nowrap">
                      <ButtonLink to={`/admin/products/${product.id}`} variant="quiet" size="sm">
                        Edit
                      </ButtonLink>
                      <Button variant="quiet" size="sm" onClick={() => setDeleting(product)}>
                        Delete
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </AdminTable>
            <Pagination page={products.data.page} pages={products.data.pages} onChange={setPage} />
          </>
        ) : (
          <EmptyState icon={Boxes} title="No products found">Try another search, or add a product.</EmptyState>
        )}
      </div>
      <ConfirmDialog open={deleting !== null} title={`Delete ${deleting?.name}?`} confirmLabel="Delete product" onClose={() => setDeleting(null)} onConfirm={() => deleting && remove.mutate(deleting.id)} loading={remove.isPending}>
        It is removed from carts and wishlists. Past orders keep their details. To take it off sale without deleting it, edit it and turn off “On sale”.
      </ConfirmDialog>
    </div>
  );
}
