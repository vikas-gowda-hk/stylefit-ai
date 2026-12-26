import { CircleAlert, LoaderCircle } from "lucide-react";
import { Skeleton } from "@/components/ui";
import { usePrivateImage } from "@/hooks/usePrivateImage";
import { isRunning } from "@/hooks/useTryOn";
import { tryOnApi } from "@/services/api";
import type { TryOn } from "@/types/api";

export function TryOnThumb({ tryOn }: { tryOn: TryOn }) {
  const image = usePrivateImage(["tryon", tryOn.id, "result"], (signal) => tryOnApi.image(tryOn.id, "result", signal), tryOn.has_result);
  if (image.url) return <img src={image.url} alt={`AI preview of ${tryOn.product?.name ?? "a removed product"}`} className="size-full object-cover" />;
  if (isRunning(tryOn))
    return (
      <span className="grid size-full place-items-center">
        <LoaderCircle className="size-6 animate-spin" aria-label="In progress" />
      </span>
    );
  if (tryOn.status === "failed" || image.isError)
    return (
      <span className="flex size-full flex-col items-center justify-center gap-2 p-3 text-center text-sm">
        <CircleAlert className="size-6" aria-hidden /> {tryOn.error_message ?? "This image could not be loaded."}
      </span>
    );
  return <Skeleton className="size-full" />;
}
