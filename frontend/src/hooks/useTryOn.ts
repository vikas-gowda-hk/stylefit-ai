import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { tryOnApi } from "@/services/api";
import type { TryOn } from "@/types/api";

export const isRunning = (tryOn: Pick<TryOn, "status"> | undefined): boolean => tryOn?.status === "queued" || tryOn?.status === "processing";

export const useTryOnService = () => useQuery({ queryKey: ["tryon-service"], queryFn: tryOnApi.service, staleTime: 60_000 });

/** Follow one try-on, asking again every two seconds until it completes or fails. */
export function useTryOn(id: string | null) {
  const client = useQueryClient();
  const query = useQuery({
    queryKey: ["tryon", id],
    queryFn: () => tryOnApi.get(id!),
    enabled: Boolean(id),
    refetchInterval: ({ state }) => (isRunning(state.data) ? 2000 : false),
  });
  const finished = Boolean(query.data) && !isRunning(query.data);
  useEffect(() => {
    if (finished) void client.invalidateQueries({ queryKey: ["tryon-history"] });
  }, [finished, client]);
  return query;
}
