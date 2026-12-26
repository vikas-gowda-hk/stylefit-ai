import { useMutation, useQuery } from "@tanstack/react-query";
import { CircleAlert, CircleCheck, LoaderCircle, PlugZap, RotateCcw, Shirt, Sparkles, UserRound } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link, useLocation, useSearchParams } from "react-router-dom";
import { ProductImage } from "@/components/product/ProductCard";
import { PhotoDrop } from "@/components/tryon/PhotoDrop";
import { ProductPicker } from "@/components/tryon/ProductPicker";
import { ResultView } from "@/components/tryon/ResultView";
import { Button, ButtonLink, Checkbox, Notice, PageHeader } from "@/components/ui";
import { useAuth } from "@/context/auth";
import { useToast } from "@/context/toast";
import { useObjectUrl } from "@/hooks/usePrivateImage";
import { usePageTitle } from "@/hooks/usePageTitle";
import { isRunning, useTryOn, useTryOnService } from "@/hooks/useTryOn";
import { catalogueApi, tryOnApi } from "@/services/api";
import type { GarmentArea } from "@/types/api";
import { AREA_LABEL, cx, formatPrice } from "@/utils/format";
import { checkImageFile, errorMessage } from "@/utils/validation";

const AREA_HELP: Record<GarmentArea, string> = {
  upper_body: "Tees, shirts, jackets, kurtis",
  lower_body: "Jeans, trousers, skirts",
  full_body: "Dresses and sarees",
};

function Step({ number, title, done, children }: { number: number; title: string; done: boolean; children: ReactNode }) {
  return (
    <li className="border-t border-line py-6 first:border-t-0 first:pt-0">
      <h2 className="flex items-center gap-3 text-lg">
        <span className={cx("grid size-7 shrink-0 place-items-center rounded-full text-sm font-bold", done ? "bg-primary text-on-primary" : "border-2 border-field")}>
          {done ? <CircleCheck className="size-4.5" aria-label="Done" /> : number}
        </span>
        {title}
      </h2>
      <div className="mt-4 sm:pl-10">{children}</div>
    </li>
  );
}

function Elapsed() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSeconds((value) => value + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  return <span className="tabular-nums">{seconds} seconds so far</span>;
}

export default function TryOnPage() {
  usePageTitle("Virtual try-on");
  const { user } = useAuth();
  const toast = useToast();
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const slug = params.get("product");
  const [picking, setPicking] = useState(false);
  const [photo, setPhoto] = useState<File | null>(null);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [chosenArea, setChosenArea] = useState<GarmentArea | null>(null);
  const [consent, setConsent] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const photoUrl = useObjectUrl(photo);

  const service = useTryOnService();
  const product = useQuery({ queryKey: ["product", slug], queryFn: () => catalogueApi.product(slug!), enabled: Boolean(slug) });
  const area = chosenArea ?? product.data?.garment_area ?? "upper_body";
  const session = useTryOn(sessionId);
  const running = isRunning(session.data);
  const maxMb = service.data?.max_upload_mb ?? 10;

  const checks = useQuery({
    queryKey: ["photo-check", photo?.name, photo?.size, photo?.lastModified, area],
    queryFn: () => tryOnApi.validatePhoto(photo!, area),
    enabled: Boolean(photo && user),
    retry: false,
    staleTime: Infinity,
  });
  const create = useMutation({
    mutationFn: () => tryOnApi.create({ photo: photo!, product_id: product.data!.id, garment_area: area }),
    onSuccess: (created) => setSessionId(created.id),
    onError: (error) => toast.error(errorMessage(error)),
  });

  const choosePhoto = (file: File) => {
    const problem = checkImageFile(file, maxMb);
    setPhotoError(problem);
    if (problem) return;
    setPhoto(file);
    setSessionId(null);
  };
  const pick = (next: string) => {
    setParams({ product: next }, { replace: true });
    setChosenArea(null);
    setSessionId(null);
    setPicking(false);
  };

  const configured = service.data?.configured ?? false;
  const photoOk = Boolean(photo) && checks.data?.ok !== false && !checks.isError;
  const waitingFor = !configured && service.data ? "The AI model is not connected, so previews cannot be generated yet." : !product.data ? "Choose a piece first." : !photo ? "Add your photo first." : !photoOk ? "Choose a different photo." : !consent ? "Agree to photo processing first." : null;

  return (
    <div className="shell py-8 sm:py-10">
      <PageHeader title="Virtual try-on">See a piece on your own photo. Choose the clothing, add one picture and compare the result.</PageHeader>
      {service.data && !configured && (
        <div className="mb-8">
          <Notice tone="try" icon={PlugZap}>
            <p className="font-semibold">{service.data.message}</p>
            <p className="mt-1">You can still pick a piece and check your photo. Everything else in the shop works as usual.</p>
          </Notice>
        </div>
      )}
      <div className="grid gap-x-14 gap-y-10 lg:grid-cols-[1fr_1.05fr]">
        <section aria-label="Preview" aria-live="polite" className="lg:sticky lg:top-24 lg:self-start">
          {session.data?.status === "completed" ? (
            <ResultView tryOn={session.data} onDeleted={() => setSessionId(null)} onTryAnother={() => setPicking(true)} />
          ) : (
            <div className={cx("relative flex aspect-3/4 max-h-[75dvh] w-full items-center justify-center overflow-hidden rounded-sm bg-tile text-[#161d3d]", !photoUrl && !running && "max-lg:hidden")}>
              {photoUrl ? (
                <img src={photoUrl} alt="Your photo" className={cx("size-full object-contain", running && "opacity-40")} />
              ) : (
                <div className="flex flex-col items-center gap-3 p-8 text-center">
                  <UserRound className="size-16" strokeWidth={1} aria-hidden />
                  <p className="max-w-60">Your photo appears here.</p>
                </div>
              )}
              {running && (
                <div role="status" className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center font-semibold">
                  <LoaderCircle className="size-9 animate-spin" aria-hidden />
                  <p>{session.data?.status === "queued" ? "Waiting for the model" : `Dressing you in the ${product.data?.name ?? "garment"}`}</p>
                  <p className="text-sm font-normal">
                    <Elapsed />. You can leave this page. The result will be in your history.
                  </p>
                </div>
              )}
            </div>
          )}
          {session.data?.status === "failed" && (
            <div className="mt-4">
              <Notice tone="danger" icon={CircleAlert}>
                <p className="font-semibold">The try-on did not finish</p>
                <p>{session.data.error_message}</p>
                <Button variant="outline" size="sm" icon={RotateCcw} className="mt-3" onClick={() => create.mutate()} loading={create.isPending} disabled={Boolean(waitingFor)}>
                  Try again
                </Button>
              </Notice>
            </div>
          )}
        </section>

        <ol>
          <Step number={1} title="Choose a piece" done={Boolean(product.data)}>
            {product.data ? (
              <div className="flex gap-4">
                <div className="aspect-3/4 w-24 shrink-0 rounded-sm bg-tile">
                  <ProductImage src={product.data.image} alt="" />
                </div>
                <div>
                  <p className="font-semibold">{product.data.name}</p>
                  <p className="text-sm text-muted">
                    {product.data.brand}, {product.data.colour.name}, {formatPrice(product.data.price)}
                  </p>
                  <Button variant="outline" size="sm" className="mt-3" onClick={() => setPicking(true)} disabled={running}>
                    Change piece
                  </Button>
                </div>
              </div>
            ) : (
              <>
                {product.isError && <p className="mb-3 text-danger">That product is no longer available. Choose another one.</p>}
                <Button variant="outline" icon={Shirt} onClick={() => setPicking(true)} loading={product.isLoading}>
                  Browse pieces
                </Button>
              </>
            )}
          </Step>

          <Step number={2} title="Add your photo" done={photoOk && Boolean(checks.data)}>
            {!user ? (
              <div>
                <p className="text-muted">Sign in first, so that only you can open your photo and results.</p>
                <div className="mt-3 flex flex-wrap gap-3">
                  <ButtonLink to="/login" state={{ from: location.pathname + location.search }}>
                    Sign in
                  </ButtonLink>
                  <ButtonLink to="/register" state={{ from: location.pathname + location.search }} variant="outline">
                    Create account
                  </ButtonLink>
                </div>
              </div>
            ) : (
              <>
                <PhotoDrop onFile={choosePhoto} error={photoError} hint={`JPG, PNG or WebP, up to ${maxMb} MB and at least ${service.data?.min_width ?? 384} x ${service.data?.min_height ?? 512} pixels`} />
                {photo && (
                  <div className="mt-3 text-sm" role="status">
                    {checks.isFetching && <p className="text-muted">Checking your photo</p>}
                    {checks.isError && <p className="flex gap-1.5 text-danger"><CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden /> {errorMessage(checks.error)}</p>}
                    {checks.data?.checks.length === 0 && <p className="flex gap-1.5 text-success"><CircleCheck className="mt-0.5 size-4 shrink-0" aria-hidden /> This photo looks good.</p>}
                    {checks.data?.checks.map((check) => (
                      <p key={check.code} className={cx("flex gap-1.5", check.blocking && "text-danger")}>
                        <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden /> {check.message}
                      </p>
                    ))}
                  </div>
                )}
                <details className="mt-3">
                  <summary className="font-medium">What makes a good photo?</summary>
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-muted">
                    <li>Stand facing the camera with your arms slightly away from your body.</li>
                    <li>Show the part you are dressing. For jeans, that means hips to ankles.</li>
                    <li>Use even light and a plain background, with no one else in the picture.</li>
                    <li>Wear fitted clothes. A loose coat hides your shape from the model.</li>
                  </ul>
                </details>
              </>
            )}
          </Step>

          <Step number={3} title="Confirm where it is worn" done={Boolean(product.data)}>
            <fieldset disabled={running}>
              <legend className="sr-only">Garment area</legend>
              <div className="grid gap-2.5 sm:grid-cols-3">
                {(Object.keys(AREA_LABEL) as GarmentArea[]).map((value) => (
                  <label key={value} className={cx("cursor-pointer rounded-md border p-3 has-focus-visible:outline-3 has-focus-visible:outline-ink", area === value ? "border-primary bg-surface ring-1 ring-primary" : "border-field hover:border-ink")}>
                    <input type="radio" name="area" value={value} checked={area === value} onChange={() => setChosenArea(value)} className="sr-only" />
                    <span className="block font-semibold">{AREA_LABEL[value]}</span>
                    <span className="block text-sm text-muted">{AREA_HELP[value]}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          </Step>

          <Step number={4} title="Create the preview" done={session.data?.status === "completed"}>
            <Checkbox checked={consent} onChange={(event) => setConsent(event.target.checked)} disabled={running}>
              I agree to my photo being processed {service.data?.model_name ? `by ${service.data.model_name}` : "by the AI try-on model"} to create this preview. It is of me, or I have permission to use it.
            </Checkbox>
            <p className="mt-2 pl-7.5 text-sm text-muted">
              Unsaved photos and results are deleted after {service.data?.unsaved_retention_hours ?? 24} hours.{" "}
              <Link to="/privacy" className="link">
                Read the photo policy
              </Link>
            </p>
            <Button variant="try" size="lg" icon={Sparkles} className="mt-5 w-full sm:w-auto" onClick={() => create.mutate()} disabled={Boolean(waitingFor) || running || !user} loading={create.isPending || running}>
              {running ? "Creating your preview" : "Create preview"}
            </Button>
            {user && waitingFor && <p className="mt-2.5 text-sm text-muted">{waitingFor}</p>}
            {service.data?.license_note && <p className="mt-4 text-sm text-muted">Model licence: {service.data.license_note}</p>}
          </Step>
        </ol>
      </div>
      <ProductPicker open={picking} onClose={() => setPicking(false)} onPick={(next) => pick(next.slug)} />
    </div>
  );
}
