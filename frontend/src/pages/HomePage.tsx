import { useQuery } from "@tanstack/react-query";
import { Quote, Shirt, Upload } from "lucide-react";
import { Link } from "react-router-dom";
import { FittingRoom } from "@/components/layout/FittingRoom";
import { OutfitList } from "@/components/product/OutfitList";
import { ProductRail } from "@/components/product/ProductRail";
import { ButtonLink } from "@/components/ui";
import { usePageTitle } from "@/hooks/usePageTitle";
import { catalogueApi, recommendationApi } from "@/services/api";
import { assetUrl } from "@/services/http";
import { plural } from "@/utils/format";

const COLLECTIONS = [
  { to: "/shop/women", title: "Women", image: "women-temple-border-saree-teal", text: "Kurtis, sarees, dresses and denim" },
  { to: "/shop/men", title: "Men", image: "men-field-bomber-jacket-olive", text: "Shirts, jackets, kurtas and jeans" },
  { to: "/shop/unisex", title: "Unisex", image: "unisex-colour-block-hoodie-turmeric", text: "Heavy tees, hoodies and track pants" },
];

const STEPS = [
  ["Choose a piece", "Pick any product and press Try on."],
  ["Add your photo", "One clear, front-facing photo with your body in view."],
  ["Let the model work", "It redraws your photo with the garment on. This takes up to a few minutes."],
  ["Compare and decide", "Slide between before and after, then save, download or delete the result."],
];

const DEMO_QUOTES = [
  { text: "I could tell the longer kurti suited me better than the short one before I ordered.", who: "Demo shopper, college student" },
  { text: "Seeing the jacket with my own jeans settled it. I kept the olive and skipped the navy.", who: "Demo shopper, first job" },
  { text: "I deleted my photo right after. It took one tap.", who: "Demo shopper, careful with photos" },
];

export default function HomePage() {
  usePageTitle();
  const trending = useQuery({ queryKey: ["recommendations", "trending", 4], queryFn: () => recommendationApi.trending(4) });
  const brands = useQuery({ queryKey: ["brands"], queryFn: catalogueApi.brands });
  const fromActivity = trending.data?.basis === "activity";

  return (
    <>
      <section className="overflow-hidden bg-try text-on-try">
        <div className="shell grid items-center gap-x-12 gap-y-8 pb-8 pt-10 lg:grid-cols-[1.35fr_1fr] lg:pb-10 lg:pt-8">
          <div className="min-w-0">
            <h1 className="text-[clamp(1.4rem,7.75vw,3.6rem)] leading-[1.02] font-bold lg:text-[clamp(2.6rem,4.65vw,4.4rem)]">
              <span className="cut-wide block whitespace-nowrap">Try Before You Buy.</span>
              <span className="cut-narrow block whitespace-nowrap">Experience Fashion Differently.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg">
              Upload one photo and pick a piece. An AI try-on model redraws your picture with the garment on, so you can judge the cut and colour on your own body before you order.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink to="/try-on" size="lg" icon={Upload} className="bg-on-try! text-white! hover:bg-[#22305f]!">
                Upload your photo
              </ButtonLink>
              <ButtonLink to="/shop" size="lg" icon={Shirt} className="border-2 border-on-try bg-transparent! text-on-try! hover:bg-try-hover!">
                Explore collection
              </ButtonLink>
            </div>
          </div>
          <FittingRoom />
        </div>
      </section>

      <div className="shell space-y-24 pt-16">
        <ProductRail
          title={fromActivity ? "Trending now" : "New in the shop"}
          description={fromActivity ? "What shoppers viewed, saved and bought this month." : "Trending products appear here once shoppers start browsing."}
          items={trending.data?.items.map((product) => ({ product }))}
          isLoading={trending.isLoading}
          action={
            <Link to="/shop" className="link font-semibold">
              See all clothing
            </Link>
          }
        />

        <section aria-labelledby="collections">
          <h2 id="collections" className="text-2xl sm:text-3xl">
            Collections
          </h2>
          <div className="mt-6 grid gap-5 md:grid-cols-3">
            {COLLECTIONS.map((collection) => (
              <Link key={collection.to} to={collection.to} className="group flex items-end gap-4 overflow-hidden rounded-sm bg-tile text-[#161d3d] md:flex-col md:items-stretch md:gap-0">
                <img src={assetUrl(`/api/media/products/seed/${collection.image}-front.webp`)} alt="" loading="lazy" className="w-2/5 object-contain transition-transform duration-300 group-hover:scale-[1.03] md:order-first md:aspect-square md:w-full md:pt-6" />
                <span className="block grow self-center py-5 pr-5 md:self-auto md:px-6 md:pb-6 md:pt-2">
                  <span className="block text-3xl font-bold underline-offset-8 group-hover:underline" style={{ fontStretch: "118%" }}>
                    {collection.title}
                  </span>
                  <span className="mt-1 block">{collection.text}</span>
                </span>
              </Link>
            ))}
          </div>
        </section>

        <section aria-labelledby="how">
          <h2 id="how" className="text-2xl sm:text-3xl">
            How it works
          </h2>
          <ol className="mt-6 grid border-t-2 border-ink sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(([title, text], index) => (
              <li key={title} className="border-b border-line py-5 pr-6 lg:border-b-0">
                <span className="text-4xl font-bold tabular-nums" style={{ fontStretch: "75%" }} aria-hidden>
                  {index + 1}
                </span>
                <h3 className="mt-3 text-lg">{title}</h3>
                <p className="mt-1.5 text-muted">{text}</p>
              </li>
            ))}
          </ol>
        </section>

        <OutfitList title="Outfits that work together" />
      </div>

      <section className="mt-24 bg-[#22305f] text-white">
        <div className="shell grid gap-10 py-16 lg:grid-cols-2 lg:gap-20">
          <div>
            <h2 className="text-3xl sm:text-4xl">What the AI does, and what it does not</h2>
            <p className="mt-5 max-w-prose text-lg text-white/85">
              A diffusion model looks at your pose and at the garment, then generates a new picture where the two meet. It is good at drape, colour and overall proportion.
            </p>
            <p className="mt-4 max-w-prose text-lg text-white/85">It does not measure you. Choose your size from the fit notes on each product, and treat the picture as a preview, not a promise.</p>
          </div>
          <dl className="divide-y divide-white/20 border-y border-white/20">
            {[
              ["Your photo stays private", "Only your account can open it. It is never shown publicly and never used as a product image."],
              ["It leaves when you say so", "Delete a photo or result at any time. Unsaved ones are deleted automatically after 24 hours."],
              ["Every result is labelled", "Generated pictures are marked as AI previews. When no model is connected, we say so instead of faking one."],
            ].map(([title, text]) => (
              <div key={title} className="py-5">
                <dt className="text-lg font-semibold">{title}</dt>
                <dd className="mt-1 text-white/85">{text}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <div className="shell space-y-24 pt-20">
        {Boolean(brands.data?.length) && (
          <section aria-labelledby="brands">
            <h2 id="brands" className="text-2xl sm:text-3xl">
              Featured brands
            </h2>
            <ul className="mt-6 grid border-t border-line sm:grid-cols-2">
              {brands.data?.map((brand) => (
                <li key={brand.id} className="border-b border-line sm:odd:border-r sm:odd:pr-6 sm:even:pl-6">
                  <Link to={`/shop?brand=${brand.slug}`} className="group block py-4">
                    <span className="flex items-baseline justify-between gap-4">
                      <span className="text-xl font-bold underline-offset-4 group-hover:underline" style={{ fontStretch: "118%" }}>
                        {brand.name}
                      </span>
                      <span className="shrink-0 text-sm text-muted">{plural(brand.product_count, "product")}</span>
                    </span>
                    <span className="mt-0.5 block text-muted">{brand.description}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}

        <section aria-labelledby="quotes">
          <h2 id="quotes" className="text-2xl sm:text-3xl">
            What shoppers might say
          </h2>
          <p className="mt-2 inline-block rounded-md border border-field px-3 py-1.5 text-sm font-medium">Demo content: these quotes are written samples, not real customer reviews.</p>
          <div className="mt-6 grid gap-8 md:grid-cols-3">
            {DEMO_QUOTES.map((quote) => (
              <figure key={quote.text}>
                <Quote className="size-6 text-muted" strokeWidth={1.5} aria-hidden />
                <blockquote className="mt-3 text-lg">{quote.text}</blockquote>
                <figcaption className="mt-3 text-sm text-muted">{quote.who}</figcaption>
              </figure>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
