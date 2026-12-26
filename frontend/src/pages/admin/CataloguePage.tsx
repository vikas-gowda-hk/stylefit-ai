import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { Button, Dialog, PageHeader, SelectField, Spinner, TextField } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { adminApi, catalogueApi } from "@/services/api";
import type { Brand, Category, GarmentArea } from "@/types/api";
import { AREA_LABEL, plural, slugify } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

type Editing = { kind: "brand"; item?: Brand } | { kind: "category"; item?: Category };

function Row({ title, detail, onEdit, onDelete, busy, nested }: { title: ReactNode; detail: string; onEdit: () => void; onDelete: () => void; busy: boolean; nested?: boolean }) {
  return (
    <li className={`flex flex-wrap items-center justify-between gap-2 border-b border-line py-2 ${nested ? "pl-6" : ""}`}>
      <span>
        <span className={nested ? "" : "font-semibold"}>{title}</span> <span className="ml-1 text-sm text-muted">{detail}</span>
      </span>
      <span>
        <Button variant="quiet" size="sm" onClick={onEdit}>
          Edit
        </Button>
        <Button variant="quiet" size="sm" onClick={onDelete} disabled={busy}>
          Delete
        </Button>
      </span>
    </li>
  );
}

export default function CataloguePage() {
  usePageTitle("Categories and brands");
  const client = useQueryClient();
  const toast = useToast();
  const [editing, setEditing] = useState<Editing | null>(null);
  const [failure, setFailure] = useState<string>();
  const brands = useQuery({ queryKey: ["brands"], queryFn: catalogueApi.brands });
  const categories = useQuery({ queryKey: ["categories"], queryFn: catalogueApi.categories });
  const refresh = () => ["brands", "categories", "facets"].forEach((key) => void client.invalidateQueries({ queryKey: [key] }));
  const open = (next: Editing) => {
    setFailure(undefined);
    setEditing(next);
  };

  const save = useMutation<unknown, unknown, { target: Editing; data: FormData }>({
    mutationFn: ({ target, data }) => {
      const value = (name: string) => String(data.get(name) ?? "").trim();
      const slug = value("slug") || slugify(value("name"));
      if (target.kind === "brand") return adminApi.saveBrand({ name: value("name"), slug, description: value("description") }, target.item?.id);
      return adminApi.saveCategory(
        { name: value("name"), slug, parent_id: value("parent_id") || null, garment_area: (value("garment_area") || null) as GarmentArea | null, sort_order: Number(value("sort_order")) || 0 },
        target.item?.id,
      );
    },
    onSuccess: () => {
      refresh();
      setEditing(null);
      toast.success("Saved.");
    },
    onError: (error) => setFailure(errorMessage(error)),
  });
  const remove = useMutation({
    mutationFn: ({ kind, id }: { kind: Editing["kind"]; id: string }) => (kind === "brand" ? adminApi.deleteBrand(id) : adminApi.deleteCategory(id)),
    onSuccess: () => {
      refresh();
      toast.success("Deleted.");
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  if (!brands.data || !categories.data) return <Spinner label="Loading categories and brands" />;
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (editing) save.mutate({ target: editing, data: new FormData(event.currentTarget) });
  };
  const parentOf = (category?: Category) => categories.data.find((entry) => entry.children.some((child) => child.id === category?.id))?.id ?? "";

  return (
    <div>
      <PageHeader title="Categories and brands" />
      <div className="grid gap-14 xl:grid-cols-2">
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-2xl">Categories</h2>
            <Button variant="outline" size="sm" icon={Plus} onClick={() => open({ kind: "category" })}>
              Add category
            </Button>
          </div>
          <ul className="border-t border-line">
            {categories.data.flatMap((parent) => [parent, ...parent.children]).map((category) => (
              <Row
                key={category.id}
                nested={category.children.length === 0 && Boolean(parentOf(category))}
                title={category.name}
                detail={plural(category.product_count, "product")}
                busy={remove.isPending}
                onEdit={() => open({ kind: "category", item: category })}
                onDelete={() => remove.mutate({ kind: "category", id: category.id })}
              />
            ))}
          </ul>
        </section>
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-2xl">Brands</h2>
            <Button variant="outline" size="sm" icon={Plus} onClick={() => open({ kind: "brand" })}>
              Add brand
            </Button>
          </div>
          <ul className="border-t border-line">
            {brands.data.map((brand) => (
              <Row key={brand.id} title={brand.name} detail={plural(brand.product_count, "product")} busy={remove.isPending} onEdit={() => open({ kind: "brand", item: brand })} onDelete={() => remove.mutate({ kind: "brand", id: brand.id })} />
            ))}
          </ul>
        </section>
      </div>
      <Dialog open={editing !== null} onClose={() => setEditing(null)} title={`${editing?.item ? "Edit" : "Add"} ${editing?.kind ?? ""}`}>
        {editing && (
          <form onSubmit={submit} className="space-y-4">
            <TextField label="Name" name="name" required minLength={2} maxLength={80} defaultValue={editing.item?.name} error={failure} />
            <TextField label="Web address name" name="slug" optional pattern="[a-z0-9]+(-[a-z0-9]+)*" title="Lowercase letters, numbers and single hyphens" hint="Used in links. Leave it empty to create one from the name." defaultValue={editing.item?.slug} />
            {editing.kind === "brand" ? (
              <TextField label="Description" name="description" optional maxLength={300} defaultValue={editing.item?.description} />
            ) : (
              <>
                <SelectField label="Department" name="parent_id" defaultValue={parentOf(editing.item)} hint="Leave empty to create a new department.">
                  <option value="">None</option>
                  {categories.data.filter((entry) => entry.id !== editing.item?.id).map((entry) => (
                    <option key={entry.id} value={entry.id}>
                      {entry.name}
                    </option>
                  ))}
                </SelectField>
                <SelectField label="Try-on area" name="garment_area" defaultValue={editing.item?.garment_area ?? ""}>
                  <option value="">None</option>
                  {Object.entries(AREA_LABEL).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </SelectField>
                <TextField label="Position in the list" name="sort_order" type="number" min={0} max={1000} defaultValue={0} />
              </>
            )}
            <Button type="submit" loading={save.isPending}>
              Save
            </Button>
          </form>
        )}
      </Dialog>
    </div>
  );
}
