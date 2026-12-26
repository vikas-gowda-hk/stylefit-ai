import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";

/** Turn a Blob or File into an object URL and release it when it is no longer shown. */
export function useObjectUrl(blob: Blob | null | undefined): string | null {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!blob) return;
    const created = URL.createObjectURL(blob);
    // The URL is an external resource tied to this effect's lifetime.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setUrl(created);
    return () => {
      URL.revokeObjectURL(created);
      setUrl(null);
    };
  }, [blob]);
  return url;
}

/** Personal images need the access token, so they are fetched instead of linked. */
export function usePrivateImage(key: readonly unknown[], load: (signal: AbortSignal) => Promise<Blob>, enabled = true) {
  const query = useQuery({ queryKey: ["private-image", ...key], queryFn: ({ signal }) => load(signal), enabled, staleTime: Infinity, gcTime: 60_000 });
  return { url: useObjectUrl(query.data), blob: query.data, isError: query.isError };
}
