import { MoveHorizontal } from "lucide-react";
import { useState } from "react";

interface Props {
  before: string;
  after: string;
  /** width / height of the generated image */
  ratio: number;
}

/** Drag, or use the arrow keys, to reveal the original photo under the generated one. */
export function CompareSlider({ before, after, ratio }: Props) {
  const [position, setPosition] = useState(50);
  return (
    <div className="relative mx-auto max-h-[75dvh] overflow-hidden rounded-sm bg-tile select-none has-focus-visible:ring-3 has-focus-visible:ring-ink" style={{ aspectRatio: ratio, maxWidth: `calc(75dvh * ${ratio})` }}>
      <img src={after} alt="AI preview of you wearing the garment" className="absolute inset-0 size-full object-cover" draggable={false} />
      <img src={before} alt="Your original photo" className="absolute inset-0 size-full object-cover" style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }} draggable={false} />
      <span className="absolute left-3 top-3 rounded-md bg-[#161d3d] px-2.5 py-1 text-sm font-semibold text-white">Original</span>
      <span className="absolute right-3 top-3 rounded-md bg-try px-2.5 py-1 text-sm font-semibold text-on-try">AI preview</span>
      <div className="pointer-events-none absolute inset-y-0 w-0.5 bg-white" style={{ left: `${position}%` }} aria-hidden>
        <span className="absolute left-1/2 top-1/2 grid size-11 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-white text-[#161d3d] shadow-lg">
          <MoveHorizontal className="size-5" />
        </span>
      </div>
      <input
        type="range"
        min={0}
        max={100}
        value={position}
        onChange={(event) => setPosition(Number(event.target.value))}
        aria-label="Compare the original photo with the AI preview"
        aria-valuetext={`${position}% original`}
        className="absolute inset-0 size-full cursor-ew-resize touch-pan-y opacity-0"
      />
    </div>
  );
}
