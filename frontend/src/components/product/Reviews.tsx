import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Star } from "lucide-react";
import { useState } from "react";
import { Button, TextArea } from "@/components/ui";
import { useToast } from "@/context/toast";
import { catalogueApi } from "@/services/api";
import { cx, formatDate, plural } from "@/utils/format";
import { errorMessage } from "@/utils/validation";

function Stars({ value }: { value: number }) {
  return (
    <span className="flex" role="img" aria-label={`${value} out of 5`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <Star key={n} className={cx("size-4", n <= value ? "fill-current" : "text-field")} aria-hidden />
      ))}
    </span>
  );
}

export function Reviews({ slug }: { slug: string }) {
  const client = useQueryClient();
  const toast = useToast();
  const reviews = useQuery({ queryKey: ["reviews", slug], queryFn: () => catalogueApi.reviews(slug) });
  const mine = reviews.data?.items.find((review) => review.is_mine);
  const [rating, setRating] = useState<number | null>(null);
  const [comment, setComment] = useState<string | null>(null);
  const chosen = rating ?? mine?.rating ?? 0;
  const onSuccess = (data: Awaited<ReturnType<typeof catalogueApi.reviews>>, text: string) => {
    client.setQueryData(["reviews", slug], data);
    void client.invalidateQueries({ queryKey: ["product", slug] });
    setRating(null);
    setComment(null);
    toast.success(text);
  };
  const save = useMutation({
    mutationFn: () => catalogueApi.saveReview(slug, { rating: chosen, comment: comment ?? mine?.comment ?? "" }),
    onSuccess: (data) => onSuccess(data, "Review published."),
    onError: (error) => toast.error(errorMessage(error)),
  });
  const remove = useMutation({
    mutationFn: () => catalogueApi.deleteReview(slug),
    onSuccess: (data) => onSuccess(data, "Review deleted."),
    onError: (error) => toast.error(errorMessage(error)),
  });
  if (!reviews.data) return null;
  const { items, rating: summary, can_review } = reviews.data;

  return (
    <section aria-labelledby="reviews">
      <h2 id="reviews" className="text-2xl sm:text-3xl">
        Reviews
      </h2>
      <p className="mt-1.5 text-muted">
        {summary ? `${summary.average.toFixed(1)} out of 5 from ${plural(summary.count, "review")} by verified buyers.` : "No reviews yet. Buyers can write one after delivery."}
      </p>
      {can_review && (
        <form
          className="mt-6 max-w-xl rounded-md bg-surface p-5"
          onSubmit={(event) => {
            event.preventDefault();
            if (chosen) save.mutate();
          }}
        >
          <fieldset>
            <legend className="font-semibold">{mine ? "Edit your review" : "Rate this product"}</legend>
            <div className="mt-2 flex gap-1">
              {[1, 2, 3, 4, 5].map((n) => (
                <button key={n} type="button" onClick={() => setRating(n)} aria-label={plural(n, "star")} aria-pressed={chosen === n} className="p-1">
                  <Star className={cx("size-7", n <= chosen ? "fill-current" : "text-field")} aria-hidden />
                </button>
              ))}
            </div>
          </fieldset>
          <TextArea label="Your review" optional maxLength={1000} className="mt-4" value={comment ?? mine?.comment ?? ""} onChange={(event) => setComment(event.target.value)} />
          <div className="mt-4 flex gap-3">
            <Button type="submit" disabled={!chosen} loading={save.isPending}>
              Publish review
            </Button>
            {mine && (
              <Button variant="quiet" onClick={() => remove.mutate()} loading={remove.isPending}>
                Delete review
              </Button>
            )}
          </div>
        </form>
      )}
      {items.length > 0 && (
        <ul className="mt-6 max-w-3xl divide-y divide-line border-y border-line">
          {items.map((review) => (
            <li key={review.id} className="py-5">
              <div className="flex flex-wrap items-center gap-3">
                <Stars value={review.rating} />
                <span className="font-semibold">{review.is_mine ? "You" : review.author}</span>
                <span className="text-sm text-muted">{formatDate(review.created_at)}</span>
              </div>
              {review.comment && <p className="mt-2 whitespace-pre-line">{review.comment}</p>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
