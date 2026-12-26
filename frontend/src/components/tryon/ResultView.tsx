import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Bookmark, BookmarkCheck, Download, Shirt, ShoppingBag, Trash2 } from "lucide-react";
import { useState } from "react";
import { Button, ButtonLink, ConfirmDialog, Skeleton } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePrivateImage } from "@/hooks/usePrivateImage";
import { tryOnApi } from "@/services/api";
import type { TryOn } from "@/types/api";
import { formatDate } from "@/utils/format";
import { errorMessage } from "@/utils/validation";
import { CompareSlider } from "./CompareSlider";

interface Props {
  tryOn: TryOn;
  onDeleted: () => void;
  onTryAnother?: () => void;
}

/** A finished try-on: compare, download, save or delete. */
export function ResultView({ tryOn, onDeleted, onTryAnother }: Props) {
  const client = useQueryClient();
  const toast = useToast();
  const [confirming, setConfirming] = useState(false);
  const photo = usePrivateImage(["tryon", tryOn.id, "photo"], (signal) => tryOnApi.image(tryOn.id, "photo", signal));
  const result = usePrivateImage(["tryon", tryOn.id, "result"], (signal) => tryOnApi.image(tryOn.id, "result", signal));
  const ratio = (tryOn.result_width ?? 3) / (tryOn.result_height ?? 4);

  const save = useMutation({
    mutationFn: () => tryOnApi.setSaved(tryOn.id, !tryOn.is_saved),
    onSuccess: (updated) => {
      client.setQueryData(["tryon", tryOn.id], updated);
      void client.invalidateQueries({ queryKey: ["tryon-history"] });
      void client.invalidateQueries({ queryKey: ["dashboard"] });
      if (updated.is_saved) toast.success("Saved to your history.", { label: "View history", to: "/account/try-ons" });
      else toast.success(`No longer saved. It will be deleted on ${formatDate(updated.expires_at)}.`);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  const remove = useMutation({
    mutationFn: () => tryOnApi.remove(tryOn.id),
    onSuccess: () => {
      client.removeQueries({ queryKey: ["tryon", tryOn.id] });
      client.removeQueries({ queryKey: ["private-image", "tryon", tryOn.id] });
      void client.invalidateQueries({ queryKey: ["tryon-history"] });
      void client.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Photo and result deleted.");
      onDeleted();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  const failed = photo.isError || result.isError;

  return (
    <div>
      {failed ? (
        <p role="alert" className="grid aspect-3/4 place-items-center rounded-sm bg-surface p-6 text-center">
          The images could not be loaded. Refresh the page to try again.
        </p>
      ) : photo.url && result.url ? (
        <CompareSlider before={photo.url} after={result.url} ratio={ratio} />
      ) : (
        <Skeleton className="aspect-3/4" />
      )}
      <p className="mt-3 text-sm text-muted">
        AI-generated preview by {tryOn.model_name}. Real fit and colour can differ. {tryOn.is_saved ? "Saved until" : "Deleted automatically on"} {formatDate(tryOn.expires_at)}.
      </p>
      <div className="mt-4 flex flex-wrap gap-2.5">
        {result.url && (
          <a href={result.url} download={`stylefit-${tryOn.product?.slug ?? "try-on"}.jpg`} className="inline-flex min-h-11 items-center gap-2 rounded-md bg-primary px-5 font-semibold text-on-primary hover:bg-primary-hover">
            <Download className="size-4" aria-hidden /> Download
          </a>
        )}
        <Button variant="outline" icon={tryOn.is_saved ? BookmarkCheck : Bookmark} onClick={() => save.mutate()} loading={save.isPending}>
          {tryOn.is_saved ? "Saved" : "Save to history"}
        </Button>
        {tryOn.product && (
          <ButtonLink to={`/products/${tryOn.product.slug}`} variant="outline" icon={ShoppingBag}>
            View product
          </ButtonLink>
        )}
        {onTryAnother && (
          <Button variant="outline" icon={Shirt} onClick={onTryAnother}>
            Try another product
          </Button>
        )}
        <Button variant="danger" icon={Trash2} onClick={() => setConfirming(true)}>
          Delete
        </Button>
      </div>
      <ConfirmDialog open={confirming} title="Delete this try-on?" confirmLabel="Delete try-on" onClose={() => setConfirming(false)} onConfirm={() => remove.mutate()} loading={remove.isPending}>
        Your photo and the generated picture will be removed permanently.
      </ConfirmDialog>
    </div>
  );
}
