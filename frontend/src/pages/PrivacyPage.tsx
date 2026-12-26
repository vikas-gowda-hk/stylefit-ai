import { Link } from "react-router-dom";
import { PageHeader } from "@/components/ui";
import { usePageTitle } from "@/hooks/usePageTitle";
import { useTryOnService } from "@/hooks/useTryOn";

export default function PrivacyPage() {
  usePageTitle("Photo privacy");
  const { data } = useTryOnService();
  const hours = data?.unsaved_retention_hours ?? 24;
  const days = data?.saved_retention_days ?? 180;
  const processor = !data?.configured
    ? "No AI model is connected at the moment, so no photo is sent anywhere."
    : data.provider === "self_hosted"
      ? "The model runs on our own GPU server. It handles your photo in memory and stores nothing."
      : `Your photo is sent over an encrypted connection to the company that runs ${data.model_name}. They process it under their own terms.`;
  const sections = [
    ["What we collect", "For a try-on, one photo that you choose. We re-encode it on arrival, which removes hidden details such as the location where it was taken."],
    ["Why we use it", "Only to create the preview you asked for. We do not use it for advertising, for training models or to identify you."],
    ["When processing starts", "Only after you tick the consent box, each time. Checking a photo before that keeps nothing."],
    ["Who processes it", processor],
    ["Who can see it", "Only you. Photos and results have no public link. Every request for one is checked against your account."],
    ["How long we keep it", `Unsaved photos and results are deleted after ${hours} hours. If you save a result, it and its photo are kept for up to ${days} days. We keep an anonymous count of try-ons, with no photo and no link to you.`],
  ];
  return (
    <div className="shell max-w-3xl! py-8 sm:py-10">
      <PageHeader title="Photo privacy">What happens to the pictures you upload.</PageHeader>
      <dl>
        {sections.map(([title, text]) => (
          <div key={title} className="border-t border-line py-5">
            <dt className="text-lg font-semibold">{title}</dt>
            <dd className="mt-1 text-muted">{text}</dd>
          </div>
        ))}
        <div className="border-y border-line py-5">
          <dt className="text-lg font-semibold">How to delete it sooner</dt>
          <dd className="mt-1 text-muted">
            Open{" "}
            <Link to="/account/try-ons" className="link">
              your try-ons
            </Link>{" "}
            and delete one, or all of them. Deleting your account in{" "}
            <Link to="/account/settings" className="link">
              security settings
            </Link>{" "}
            removes every photo at once.
          </dd>
        </div>
      </dl>
    </div>
  );
}
