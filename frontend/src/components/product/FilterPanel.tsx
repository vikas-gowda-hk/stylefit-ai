import type { FormEvent } from "react";
import { Button, Checkbox, Chip } from "@/components/ui";
import type { useProductFilters } from "@/hooks/useProductFilters";
import type { Facets } from "@/types/api";

type Controls = ReturnType<typeof useProductFilters>;

export function FilterPanel({ facets, controls }: { facets: Facets; controls: Controls }) {
  const { filters, toggle, set, setPrice } = controls;
  const applyPrice = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setPrice(String(data.get("min") ?? ""), String(data.get("max") ?? ""));
  };
  const priceInput = "h-10 w-full rounded-md border border-field bg-paper px-2.5 text-base placeholder:text-muted";

  return (
    <div className="space-y-7">
      <Checkbox checked={Boolean(filters.in_stock)} onChange={(event) => set("in_stock", event.target.checked ? "1" : null)}>
        In stock only
      </Checkbox>
      <fieldset>
        <legend className="mb-2.5 font-semibold">Brand</legend>
        <div className="space-y-2">
          {facets.brands.map((brand) => (
            <Checkbox key={brand.value} checked={filters.brand?.includes(brand.value) ?? false} onChange={() => toggle("brand", brand.value)}>
              {brand.label} <span className="text-muted">({brand.count})</span>
            </Checkbox>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend className="mb-2.5 font-semibold">Size</legend>
        <div className="flex flex-wrap gap-2">
          {facets.sizes.map((size) => (
            <Chip key={size.value} pressed={filters.size?.includes(size.value) ?? false} onClick={() => toggle("size", size.value)}>
              {size.label}
            </Chip>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend className="mb-2.5 font-semibold">Colour</legend>
        <div className="flex flex-wrap gap-2">
          {facets.colours.map((colour) => (
            <Chip key={colour.value} pressed={filters.colour?.includes(colour.value) ?? false} onClick={() => toggle("colour", colour.value)}>
              <span className="size-3.5 rounded-full border border-black/20" style={{ backgroundColor: colour.hex ?? undefined }} aria-hidden />
              {colour.label}
            </Chip>
          ))}
        </div>
      </fieldset>
      <form onSubmit={applyPrice} key={`${filters.min_price}-${filters.max_price}`}>
        <fieldset>
          <legend className="mb-2.5 font-semibold">Price in ₹</legend>
          <div className="flex items-center gap-2">
            <input name="min" type="number" min={0} inputMode="numeric" aria-label="Lowest price" placeholder={String(facets.min_price)} defaultValue={filters.min_price} className={priceInput} />
            <span aria-hidden>to</span>
            <input name="max" type="number" min={0} inputMode="numeric" aria-label="Highest price" placeholder={String(facets.max_price)} defaultValue={filters.max_price} className={priceInput} />
          </div>
          <Button type="submit" variant="outline" size="sm" className="mt-3">
            Apply price
          </Button>
        </fieldset>
      </form>
    </div>
  );
}
