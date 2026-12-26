const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2, minimumFractionDigits: 0 });
const dates = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" });
const dateTimes = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });

export const formatPrice = (amount: number): string => rupees.format(amount);
export const formatDate = (iso: string): string => dates.format(new Date(iso));
export const formatDateTime = (iso: string): string => dateTimes.format(new Date(iso));
export const plural = (count: number, one: string, many = `${one}s`): string => `${count.toLocaleString("en-IN")} ${count === 1 ? one : many}`;
export const capitalise = (text: string): string => text.charAt(0).toUpperCase() + text.slice(1);
export const slugify = (text: string): string =>
  text.toLowerCase().replace(/&/g, " and ").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

/** Join class names, skipping falsy ones. */
export const cx = (...names: (string | false | null | undefined)[]): string => names.filter(Boolean).join(" ");

export const AREA_LABEL = { upper_body: "Upper body", lower_body: "Lower body", full_body: "Full body" } as const;
