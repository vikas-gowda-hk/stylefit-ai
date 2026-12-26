import { Search } from "lucide-react";
import type { ReactNode } from "react";

/** A table that scrolls sideways inside its own box on small screens. */
export function AdminTable({ head, children, label }: { head: string[]; children: ReactNode; label: string }) {
  return (
    <div className="relative overflow-x-auto border-y border-line" role="region" aria-label={label} tabIndex={0}>
      <table className="w-full min-w-[44rem] text-left text-[0.95rem]">
        <thead>
          <tr className="border-b border-line text-sm text-muted">
            {head.map((name) => (
              <th key={name} scope="col" className="px-3 py-2.5 font-medium first:pl-0">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="[&_td]:px-3 [&_td]:py-3 [&_td:first-child]:pl-0 [&_tr]:border-b [&_tr]:border-line [&_tr:last-child]:border-0">{children}</tbody>
      </table>
    </div>
  );
}

export function AdminSearch({ label, onSearch }: { label: string; onSearch: (text: string) => void }) {
  return (
    <form
      role="search"
      className="relative w-full max-w-sm"
      onSubmit={(event) => {
        event.preventDefault();
        onSearch(String(new FormData(event.currentTarget).get("q")).trim());
      }}
    >
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
      <input
        name="q"
        type="search"
        aria-label={label}
        placeholder={label}
        onChange={(event) => event.target.value === "" && onSearch("")}
        className="h-11 w-full rounded-md border border-field bg-paper pl-10 pr-3 text-base placeholder:text-muted"
      />
    </form>
  );
}
