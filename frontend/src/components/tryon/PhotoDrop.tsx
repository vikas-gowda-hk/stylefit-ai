import { ImageUp } from "lucide-react";
import { useId, useRef, useState } from "react";
import { cx } from "@/utils/format";
import { IMAGE_TYPES } from "@/utils/validation";

export function PhotoDrop({ onFile, hint, error }: { onFile: (file: File) => void; hint: string; error?: string | null }) {
  const [isOver, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const id = useId();
  const take = (files: FileList | null) => {
    const file = files?.[0];
    if (file) onFile(file);
    if (input.current) input.current.value = ""; // lets the same file be chosen again
  };
  return (
    <div>
      <label
        htmlFor={id}
        onDragOver={(event) => {
          event.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(event) => {
          event.preventDefault();
          setOver(false);
          take(event.dataTransfer.files);
        }}
        className={cx(
          "flex cursor-pointer flex-col items-center gap-2 rounded-md border-2 border-dashed px-5 py-9 text-center transition-colors has-focus-visible:outline-3 has-focus-visible:outline-ink",
          isOver ? "border-ink bg-try/20" : error ? "border-danger" : "border-field hover:border-ink hover:bg-surface",
        )}
      >
        <ImageUp className="size-8" strokeWidth={1.5} aria-hidden />
        <span className="font-semibold">Choose a photo or drop it here</span>
        <span className="text-sm text-muted">{hint}</span>
        <input ref={input} id={id} type="file" accept={IMAGE_TYPES.join(",")} aria-label="Your photo" aria-describedby={error ? `${id}-error` : undefined} className="sr-only" onChange={(event) => take(event.target.files)} />
      </label>
      {error && (
        <p id={`${id}-error`} role="alert" className="mt-2 text-sm text-danger">
          {error}
        </p>
      )}
    </div>
  );
}
