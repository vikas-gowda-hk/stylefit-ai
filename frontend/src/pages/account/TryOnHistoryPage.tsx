import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Images, Trash2 } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ResultView } from "@/components/tryon/ResultView";
import { TryOnThumb } from "@/components/tryon/TryOnThumb";
import { Button, ButtonLink, Chip, ConfirmDialog, Dialog, EmptyState, ErrorState, PageHeader, Pagination, Spinner } from "@/components/ui";
import { useToast } from "@/context/toast";
import { usePageTitle } from "@/hooks/usePageTitle";
import { isRunning, useTryOn } from "@/hooks/useTryOn";
import { tryOnApi } from "@/services/api";
import { formatDateTime } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

export default function TryOnHistoryPage() {
  usePageTitle("Your try-ons");
  const client = useQueryClient();
  const toast = useToast();
  const [params, setParams] = useSearchParams();
  const openId = params.get("open");
  const [savedOnly, setSavedOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [confirming, setConfirming] = useState(false);
  const history = useQuery({
    queryKey: ["tryon-history", page, savedOnly],
    queryFn: () => tryOnApi.history(page, savedOnly),
    refetchInterval: ({ state }) => (state.data?.items.some(isRunning) ? 3000 : false),
  });
  const opened = useTryOn(openId);
  const close = () => setParams({}, { replace: true });
  const refresh = () => {
    void client.invalidateQueries({ queryKey: ["tryon-history"] });
    void client.invalidateQueries({ queryKey: ["dashboard"] });
  };
  const removeOne = useMutation({ mutationFn: tryOnApi.remove, onSuccess: refresh, onError: (error) => toast.error(errorMessage(error)) });
  const removeAll = useMutation({
    mutationFn: tryOnApi.removeAll,
    onSuccess: ({ message }) => {
      client.removeQueries({ queryKey: ["private-image", "tryon"] });
      refresh();
      setConfirming(false);
      setPage(1);
      toast.success(message);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  if (history.isLoading) return <Spinner label="Loading your try-ons" />;
  const items = history.data?.items ?? [];

  return (
    <div>
      <PageHeader title="Your try-ons" action={items.length > 0 && <Button variant="danger" icon={Trash2} onClick={() => setConfirming(true)}>Delete all</Button>}>
        Only you can see these. Unsaved ones are deleted automatically.
      </PageHeader>
      <div className="mb-6 flex gap-2">
        <Chip pressed={!savedOnly} onClick={() => { setSavedOnly(false); setPage(1); }}>All</Chip>
        <Chip pressed={savedOnly} onClick={() => { setSavedOnly(true); setPage(1); }}><Bookmark className="size-4" aria-hidden /> Saved</Chip>
      </div>
      {history.isError ? (
        <ErrorState message={errorMessage(history.error)} onRetry={() => void history.refetch()} />
      ) : items.length ? (
        <>
          <ul className="grid grid-cols-2 gap-x-4 gap-y-8 md:grid-cols-3 xl:grid-cols-4">
            {items.map((tryOn) => (
              <li key={tryOn.id}>
                <button type="button" disabled={!tryOn.has_result} onClick={() => setParams({ open: tryOn.id })} aria-label={`Open try-on of ${tryOn.product?.name ?? "a removed product"}`} className="block aspect-3/4 w-full overflow-hidden rounded-sm bg-tile text-[#161d3d]">
                  <TryOnThumb tryOn={tryOn} />
                </button>
                <div className="mt-2 flex items-start justify-between gap-2">
                  <div>
                    <p className="font-semibold leading-snug">{tryOn.product?.name ?? "Removed product"}</p>
                    <p className="text-sm text-muted">
                      {formatDateTime(tryOn.created_at)}
                      {tryOn.is_saved && ", saved"}
                    </p>
                  </div>
                  {!tryOn.has_result && (
                    <button type="button" onClick={() => removeOne.mutate(tryOn.id)} aria-label="Delete this try-on" className="rounded-md p-1.5 hover:bg-surface">
                      <Trash2 className="size-4" />
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
          {history.data && <Pagination page={history.data.page} pages={history.data.pages} onChange={setPage} />}
        </>
      ) : (
        <EmptyState icon={Images} title={savedOnly ? "Nothing saved" : "No try-ons yet"} action={<ButtonLink to="/try-on" variant="try">Virtual try-on</ButtonLink>}>
          {savedOnly ? "Open a try-on and press Save to history to keep it longer." : "Your previews appear here after your first try-on."}
        </EmptyState>
      )}
      <Dialog open={Boolean(openId)} onClose={close} title={opened.data?.product?.name ?? "Try-on"}>
        {opened.data?.has_result ? <ResultView tryOn={opened.data} onDeleted={close} /> : opened.isError ? <p>{errorMessage(opened.error)}</p> : <Spinner />}
      </Dialog>
      <ConfirmDialog open={confirming} title="Delete every try-on?" confirmLabel="Delete all" onClose={() => setConfirming(false)} onConfirm={() => removeAll.mutate()} loading={removeAll.isPending}>
        All your uploaded photos and generated pictures will be removed permanently, including saved ones.
      </ConfirmDialog>
    </div>
  );
}
