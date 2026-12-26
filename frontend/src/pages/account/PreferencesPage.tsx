import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { Button, Chip, ErrorState, PageHeader, Spinner } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { catalogueApi, userApi } from "@/services/api";
import type { Preferences } from "@/types/api";
import { capitalise } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

const STYLES = ["casual", "minimal", "classic", "smart", "formal", "street", "sport", "outdoor", "festive", "party", "resort"];

function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="border-t border-line py-6">
      <legend className="float-left mb-3 w-full text-lg font-semibold">{title}</legend>
      <div className="clear-both flex flex-wrap gap-2">{children}</div>
    </fieldset>
  );
}

export default function PreferencesPage() {
  usePageTitle("Preferences");
  const client = useQueryClient();
  const toast = useToast();
  const saved = useQuery({ queryKey: ["preferences"], queryFn: userApi.preferences });
  const brands = useQuery({ queryKey: ["brands"], queryFn: catalogueApi.brands });
  const categories = useQuery({ queryKey: ["categories"], queryFn: catalogueApi.categories });
  const facets = useQuery({ queryKey: ["facets", undefined, undefined], queryFn: () => catalogueApi.facets({}) });
  const [draft, setDraft] = useState<Preferences | null>(null);
  const current = draft ?? saved.data;
  const save = useMutation({
    mutationFn: userApi.savePreferences,
    onSuccess: (data) => {
      client.setQueryData(["preferences"], data);
      setDraft(null);
      void client.invalidateQueries({ queryKey: ["recommendations"] });
      toast.success("Preferences saved.", { label: "See your picks", to: "/account" });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  if (saved.isError) return <ErrorState message={errorMessage(saved.error)} onRetry={() => void saved.refetch()} />;
  if (!current || !brands.data || !categories.data || !facets.data) return <Spinner label="Loading your preferences" />;

  const chip = (key: keyof Preferences, value: string, label: ReactNode) => {
    const pressed = current[key].includes(value);
    return (
      <Chip key={value} pressed={pressed} onClick={() => setDraft({ ...current, [key]: pressed ? current[key].filter((entry) => entry !== value) : [...current[key], value] })}>
        {label}
      </Chip>
    );
  };
  return (
    <div className="max-w-3xl">
      <PageHeader title="Preferences">Choose what you like. Skip anything you have no opinion on.</PageHeader>
      <Group title="Style">{STYLES.map((style) => chip("styles", style, capitalise(style)))}</Group>
      <Group title="Colours">
        {facets.data.colours.map((colour) =>
          chip("colours", colour.value, <><span className="size-3.5 rounded-full border border-black/20" style={{ backgroundColor: colour.hex ?? undefined }} aria-hidden /> {colour.label}</>),
        )}
      </Group>
      <Group title="Brands">{brands.data.map((brand) => chip("brands", brand.slug, brand.name))}</Group>
      {categories.data.map((audience) => (
        <Group key={audience.slug} title={`${audience.name} categories`}>
          {audience.children.map((category) => chip("categories", category.slug, category.name))}
        </Group>
      ))}
      <div className="sticky bottom-0 flex gap-3 border-t border-line bg-paper py-4">
        <Button onClick={() => save.mutate(current)} disabled={!draft} loading={save.isPending}>
          Save preferences
        </Button>
        {draft && (
          <Button variant="quiet" onClick={() => setDraft(null)}>
            Undo changes
          </Button>
        )}
      </div>
    </div>
  );
}
