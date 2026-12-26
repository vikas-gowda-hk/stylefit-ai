import { useState } from "react";

interface Point {
  day: string;
  value: number;
}

const shortDay = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", timeZone: "UTC" });
const label = (day: string) => shortDay.format(new Date(`${day}T00:00:00Z`));

/** The next round number at or above the largest value, so the axis reads cleanly. */
function axisMax(values: number[]): number {
  const top = Math.max(...values, 0);
  if (top <= 4) return 4;
  const power = 10 ** Math.floor(Math.log10(top));
  return [1, 2, 2.5, 4, 5, 10].map((step) => step * power).find((candidate) => candidate >= top) ?? top;
}

/** One series of daily totals. Each bar can be hovered or focused, and the same data is available as a table. */
export function DailyBars({ title, points, format }: { title: string; points: Point[]; format: (value: number) => string }) {
  const [active, setActive] = useState<number | null>(null);
  const max = axisMax(points.map((point) => point.value));
  const shown = active === null ? null : points[active];
  return (
    <figure>
      <figcaption className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="font-semibold">{title}</span>
        <span className="text-sm text-muted" aria-live="polite">
          {shown ? `${label(shown.day)}: ${format(shown.value)}` : "Last 14 days"}
        </span>
      </figcaption>
      <div className="mt-4 grid grid-cols-[auto_1fr] gap-x-3 text-xs text-muted tabular-nums">
        <div className="flex h-44 flex-col justify-between text-right" aria-hidden>
          {[max, max / 2, 0].map((tick) => (
            <span key={tick} className="-translate-y-1/2">
              {format(tick)}
            </span>
          ))}
        </div>
        <div className="relative h-44 border-b border-field" onMouseLeave={() => setActive(null)}>
          <div className="absolute inset-x-0 top-0 border-t border-line" />
          <div className="absolute inset-x-0 top-1/2 border-t border-line" />
          <ul className="absolute inset-0 flex">
            {points.map((point, index) => (
              <li key={point.day} className="flex h-full grow basis-0">
                <button
                  type="button"
                  className="flex h-full w-full cursor-default items-end justify-center px-px"
                  aria-label={`${label(point.day)}: ${format(point.value)}`}
                  onMouseEnter={() => setActive(index)}
                  onFocus={() => setActive(index)}
                  onBlur={() => setActive(null)}
                >
                  <span
                    className="block w-full max-w-5 rounded-t bg-[#3a4f96] dark:bg-[#8fa3dc]"
                    style={{ height: `${(point.value / max) * 100}%`, minHeight: point.value ? 3 : 0, opacity: active === null || active === index ? 1 : 0.45 }}
                  />
                </button>
              </li>
            ))}
          </ul>
        </div>
        <span />
        <div className="mt-1.5 flex justify-between" aria-hidden>
          {[0, Math.floor((points.length - 1) / 2), points.length - 1].map((index) => (
            <span key={index}>{points[index] && label(points[index].day)}</span>
          ))}
        </div>
      </div>
      <details className="mt-3 text-sm">
        <summary className="text-muted">Show as a table</summary>
        <table className="mt-2 w-full max-w-xs tabular-nums">
          <tbody>
            {points.map((point) => (
              <tr key={point.day} className="border-b border-line">
                <th scope="row" className="py-1 text-left font-normal">
                  {label(point.day)}
                </th>
                <td className="text-right">{format(point.value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
