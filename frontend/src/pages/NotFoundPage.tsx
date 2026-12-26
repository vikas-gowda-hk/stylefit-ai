import { MapPinOff } from "lucide-react";
import { ButtonLink, EmptyState } from "@/components/ui";
import { usePageTitle } from "@/hooks/usePageTitle";

export default function NotFoundPage() {
  usePageTitle("Page not found");
  return (
    <div className="shell py-10">
      <EmptyState icon={MapPinOff} title="This page does not exist" action={<><ButtonLink to="/shop">Browse clothing</ButtonLink><ButtonLink to="/" variant="outline">Go home</ButtonLink></>}>
        The link may be old, or the address may have a typo.
      </EmptyState>
    </div>
  );
}
