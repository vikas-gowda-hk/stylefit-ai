import { useEffect } from "react";

export function usePageTitle(title?: string): void {
  useEffect(() => {
    document.title = title ? `${title} | StyleFit AI` : "StyleFit AI: try clothes on before you buy";
  }, [title]);
}
