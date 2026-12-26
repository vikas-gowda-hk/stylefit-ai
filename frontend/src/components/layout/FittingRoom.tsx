import { useState } from "react";
import { cx } from "@/utils/format";

const RAIL = [
  { file: "kurti", name: "Buti border kurti" },
  { file: "bomber", name: "Field bomber jacket" },
  { file: "dress", name: "Tiered maxi dress" },
  { file: "denim", name: "Trucker denim jacket" },
  { file: "stripe", name: "Harbour stripe tee" },
  { file: "blazer", name: "Two-button blazer" },
];

/** The landing page's tailor's form. Pick something off the rail and the form wears it. */
export function FittingRoom() {
  const [worn, setWorn] = useState(RAIL[0]!);
  return (
    <figure className="relative mx-auto w-full max-w-md lg:max-w-none">
      <div className="relative mx-auto aspect-3/4 max-h-[33rem] lg:max-h-[min(36rem,66dvh)]">
        <img src="/fitting-room/mannequin.webp" alt="" className="absolute inset-0 size-full object-contain" />
        <img key={worn.file} src={`/fitting-room/${worn.file}.webp`} alt={`Tailor's form wearing a ${worn.name.toLowerCase()}`} className="absolute inset-0 size-full animate-[dress_.35s_cubic-bezier(.2,.8,.3,1)] object-contain" />
      </div>
      <div role="group" aria-label="Dress the form" className="relative mt-1 flex justify-between border-t-4 border-on-try">
        {RAIL.map((item) => (
          <button
            key={item.file}
            type="button"
            onClick={() => setWorn(item)}
            aria-pressed={worn.file === item.file}
            aria-label={item.name}
            className={cx("w-1/6 px-0.5 pb-1 transition-transform duration-200", worn.file === item.file ? "translate-y-0 opacity-35" : "hover:translate-y-1.5")}
          >
            <span className="mx-auto block h-3 w-1 rounded-b bg-on-try" aria-hidden />
            <img src={`/fitting-room/${item.file}.webp`} alt="" className="aspect-3/4 w-full scale-125 object-contain" />
          </button>
        ))}
      </div>
      <figcaption className="mt-2 text-sm">Illustration. Your own try-on uses your photo.</figcaption>
    </figure>
  );
}
