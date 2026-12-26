import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ImageUp, Plus, Trash2 } from "lucide-react";
import { useFieldArray, useForm } from "react-hook-form";
import { Link, useNavigate, useParams } from "react-router-dom";
import { z } from "zod";
import { ProductImage } from "@/components/product/ProductCard";
import { Button, Checkbox, ErrorState, PageHeader, SelectField, Spinner, TextArea, TextField } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { adminApi, catalogueApi } from "@/services/api";
import type { Brand, Category, ProductDetail } from "@/types/api";
import { AREA_LABEL } from "@/utils/format";
import { IMAGE_TYPES, applyServerErrors, checkImageFile, errorMessage } from "@/utils/validation";

const text = (message: string, max: number) => z.string().trim().min(1, message).max(max, `Use at most ${max} characters.`);
const schema = z.object({
  name: text("Enter a name.", 140),
  brand_id: z.string().min(1, "Choose a brand."),
  category_id: z.string().min(1, "Choose a category."),
  price: z.string().refine((value) => Number(value) > 0 && Number(value) <= 1_000_000, "Enter a price above 0."),
  colour_name: text("Enter a colour name.", 40),
  colour_hex: z.string().regex(/^#[0-9a-f]{6}$/i, "Choose a colour."),
  material: text("Enter the material.", 160),
  fit: text("Enter the fit, for example Regular.", 40),
  care: z.string().trim().max(300, "Use at most 300 characters."),
  description: z.string().trim().min(10, "Write at least 10 characters.").max(4000),
  styles: z.string(),
  style_code: z.string().trim().max(40),
  garment_area: z.enum(["upper_body", "lower_body", "full_body"]),
  is_featured: z.boolean(),
  is_active: z.boolean(),
  sizes: z
    .array(z.object({ size: text("Enter a size.", 16), stock: z.string().regex(/^\d{1,6}$/, "Enter a whole number.") }))
    .min(1, "Add at least one size.")
    .refine((sizes) => new Set(sizes.map((entry) => entry.size.toLowerCase())).size === sizes.length, "Each size can appear only once."),
});
type ProductForm = z.infer<typeof schema>;
const SERVER_FIELDS = ["name", "brand_id", "category_id", "price", "colour_name", "colour_hex", "material", "fit", "care", "description", "style_code", "garment_area"] as const;

function toForm(product: ProductDetail | null, brands: Brand[], categories: Category[]): ProductForm {
  if (!product)
    return {
      name: "", brand_id: "", category_id: "", price: "", colour_name: "", colour_hex: "#22305f", material: "", fit: "Regular", care: "", description: "", styles: "", style_code: "",
      garment_area: "upper_body", is_featured: false, is_active: true, sizes: ["S", "M", "L", "XL"].map((size) => ({ size, stock: "0" })),
    };
  return {
    name: product.name,
    brand_id: brands.find((brand) => brand.slug === product.brand_slug)?.id ?? "",
    category_id: categories.flatMap((entry) => entry.children).find((entry) => entry.slug === product.category.slug)?.id ?? "",
    price: String(product.price),
    colour_name: product.colour.name,
    colour_hex: product.colour.hex,
    material: product.material,
    fit: product.fit,
    care: product.care,
    description: product.description,
    styles: product.styles.join(", "),
    style_code: product.style_code ?? "",
    garment_area: product.garment_area,
    is_featured: product.is_featured,
    is_active: product.is_active,
    sizes: product.sizes.map(({ size, stock }) => ({ size, stock: String(stock) })),
  };
}

function Images({ product }: { product: ProductDetail }) {
  const client = useQueryClient();
  const toast = useToast();
  const refresh = (updated: ProductDetail) => {
    client.setQueryData(["admin", "product", product.id], updated);
    for (const key of ["products", "product", "recommendations"]) void client.invalidateQueries({ queryKey: [key] });
  };
  const onError = (error: unknown) => toast.error(errorMessage(error));
  const add = useMutation({ mutationFn: (file: File) => adminApi.addImage(product.id, file, `${product.name} in ${product.colour.name}`), onSuccess: refresh, onError });
  const remove = useMutation({ mutationFn: (id: string) => adminApi.deleteImage(product.id, id), onSuccess: refresh, onError });
  return (
    <section className="mb-10">
      <h2 className="text-xl">Images</h2>
      <p className="mt-1 text-muted">The first image is used on cards and for virtual try-on. Upload only pictures you have the right to use, at least 450 x 600 pixels.</p>
      <ul className="mt-4 flex flex-wrap gap-3">
        {product.images.map((image) => (
          <li key={image.id} className="relative aspect-3/4 w-28 rounded-sm bg-tile">
            <ProductImage src={image.url} alt={image.alt} />
            <button type="button" onClick={() => remove.mutate(image.id)} disabled={remove.isPending} aria-label={`Delete image: ${image.alt}`} className="absolute right-1 top-1 rounded-full bg-white p-1.5 text-[#161d3d]">
              <Trash2 className="size-4" />
            </button>
          </li>
        ))}
        <li>
          <label className="flex aspect-3/4 w-28 cursor-pointer flex-col items-center justify-center gap-2 rounded-sm border-2 border-dashed border-field text-sm hover:border-ink has-focus-visible:outline-3 has-focus-visible:outline-ink">
            <ImageUp className="size-6" aria-hidden /> {add.isPending ? "Uploading" : "Add image"}
            <input
              type="file"
              accept={IMAGE_TYPES.join(",")}
              className="sr-only"
              disabled={add.isPending}
              onChange={(event) => {
                const file = event.target.files?.[0];
                event.target.value = "";
                if (!file) return;
                const problem = checkImageFile(file, 10);
                if (problem) toast.error(problem);
                else add.mutate(file);
              }}
            />
          </label>
        </li>
      </ul>
    </section>
  );
}

function Editor({ product, brands, categories }: { product: ProductDetail | null; brands: Brand[]; categories: Category[] }) {
  const client = useQueryClient();
  const navigate = useNavigate();
  const toast = useToast();
  const { register, handleSubmit, control, setError, setValue, formState: { errors, isSubmitting } } = useForm<ProductForm>({ resolver: zodResolver(schema), defaultValues: toForm(product, brands, categories) });
  const sizes = useFieldArray({ control, name: "sizes" });
  const categoryField = register("category_id");
  const submit = handleSubmit(async (data) => {
    const body = {
      ...data,
      price: Number(data.price),
      style_code: data.style_code || null,
      styles: data.styles.split(",").map((style) => style.trim().toLowerCase()).filter(Boolean),
      sizes: data.sizes.map(({ size, stock }) => ({ size, stock: Number(stock) })),
    };
    try {
      const saved = await (product ? adminApi.updateProduct(product.id, body) : adminApi.createProduct(body));
      client.setQueryData(["admin", "product", saved.id], saved);
      for (const key of [["admin"], ["products"], ["product"], ["facets"], ["categories"], ["brands"], ["recommendations"]]) void client.invalidateQueries({ queryKey: key });
      toast.success(product ? "Product saved." : "Product added. Now upload its images.");
      if (!product) navigate(`/admin/products/${saved.id}`, { replace: true });
    } catch (error) {
      const message = applyServerErrors(error, setError, SERVER_FIELDS);
      if (message) toast.error(message);
    }
  });
  return (
    <form onSubmit={submit} noValidate className="grid gap-5 sm:grid-cols-2">
      <TextField label="Name" className="sm:col-span-2" error={errors.name?.message} {...register("name")} />
      <SelectField label="Brand" error={errors.brand_id?.message} {...register("brand_id")}>
        <option value="">Choose a brand</option>
        {brands.map((brand) => (
          <option key={brand.id} value={brand.id}>
            {brand.name}
          </option>
        ))}
      </SelectField>
      <SelectField
        label="Category"
        error={errors.category_id?.message}
        {...categoryField}
        onChange={(event) => {
          void categoryField.onChange(event);
          const area = categories.flatMap((entry) => entry.children).find((entry) => entry.id === event.target.value)?.garment_area;
          if (area) setValue("garment_area", area);
        }}
      >
        <option value="">Choose a category</option>
        {categories.map((audience) => (
          <optgroup key={audience.id} label={audience.name}>
            {audience.children.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </optgroup>
        ))}
      </SelectField>
      <TextField label="Price in ₹" type="number" min={1} step="0.01" error={errors.price?.message} {...register("price")} />
      <SelectField label="Try-on area" error={errors.garment_area?.message} {...register("garment_area")}>
        {Object.entries(AREA_LABEL).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </SelectField>
      <TextField label="Colour name" error={errors.colour_name?.message} {...register("colour_name")} />
      <TextField label="Colour" type="color" error={errors.colour_hex?.message} {...register("colour_hex")} />
      <TextField label="Material" error={errors.material?.message} {...register("material")} />
      <TextField label="Fit" error={errors.fit?.message} {...register("fit")} />
      <TextArea label="Description" className="sm:col-span-2" error={errors.description?.message} {...register("description")} />
      <TextField label="Care" optional className="sm:col-span-2" error={errors.care?.message} {...register("care")} />
      <TextField label="Styles" optional hint="Separate with commas, for example casual, minimal. Used for recommendations." error={errors.styles?.message} {...register("styles")} />
      <TextField label="Style code" optional hint="Products with the same code are shown as colours of one another." error={errors.style_code?.message} {...register("style_code")} />
      <fieldset className="sm:col-span-2">
        <legend className="mb-2 font-semibold">Sizes and stock</legend>
        <div className="space-y-3">
          {sizes.fields.map((field, index) => (
            <div key={field.id} className="flex items-start gap-3">
              <TextField label={`Size ${index + 1}`} className="w-28" error={errors.sizes?.[index]?.size?.message} {...register(`sizes.${index}.size`)} />
              <TextField label="In stock" inputMode="numeric" className="w-32" error={errors.sizes?.[index]?.stock?.message} {...register(`sizes.${index}.stock`)} />
              <button type="button" onClick={() => sizes.remove(index)} aria-label={`Remove size ${index + 1}`} className="mt-7 rounded-md p-3 hover:bg-surface">
                <Trash2 className="size-4" />
              </button>
            </div>
          ))}
        </div>
        {(errors.sizes?.message ?? errors.sizes?.root?.message) && (
          <p role="alert" className="mt-2 text-sm text-danger">
            {errors.sizes?.message ?? errors.sizes?.root?.message}
          </p>
        )}
        <Button variant="outline" size="sm" icon={Plus} className="mt-3" onClick={() => sizes.append({ size: "", stock: "0" })}>
          Add size
        </Button>
      </fieldset>
      <div className="space-y-3 sm:col-span-2">
        <Checkbox {...register("is_active")}>On sale. Turn this off to hide the product from the shop.</Checkbox>
        <Checkbox {...register("is_featured")}>Featured. Shown first in the shop.</Checkbox>
      </div>
      <div className="sm:col-span-2">
        <Button type="submit" loading={isSubmitting}>
          {product ? "Save product" : "Add product"}
        </Button>
      </div>
    </form>
  );
}

export default function ProductEditorPage() {
  const { id } = useParams();
  usePageTitle(id ? "Edit product" : "Add product");
  const brands = useQuery({ queryKey: ["brands"], queryFn: catalogueApi.brands });
  const categories = useQuery({ queryKey: ["categories"], queryFn: catalogueApi.categories });
  const product = useQuery({ queryKey: ["admin", "product", id], queryFn: () => adminApi.product(id!), enabled: Boolean(id) });
  const failure = brands.error ?? categories.error ?? product.error;
  if (failure) return <ErrorState message={errorMessage(failure)} />;
  if (!brands.data || !categories.data || (id && !product.data)) return <Spinner label="Loading the editor" />;
  return (
    <div className="max-w-3xl">
      <Link to="/admin/products" className="link text-muted">
        Back to products
      </Link>
      <div className="mt-3">
        <PageHeader title={product.data ? product.data.name : "Add product"} action={product.data?.is_active && <Link to={`/products/${product.data.slug}`} className="link font-semibold">View in shop</Link>} />
      </div>
      {product.data && <Images product={product.data} />}
      <Editor key={id ?? "new"} product={product.data ?? null} brands={brands.data} categories={categories.data} />
    </div>
  );
}
