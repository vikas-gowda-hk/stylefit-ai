import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { CompareSlider } from "@/components/tryon/CompareSlider";
import { checkImageFile } from "@/utils/validation";
import * as fixtures from "./fixtures";
import { renderApp } from "./render";
import { fail, server } from "./server";

const PATH = "/try-on?product=crew-tee-navy";
const NOT_CONFIGURED = "AI Virtual Try-On is not configured. Please configure the inference provider.";
const photo = () => new File(["pixels"], "me.jpg", { type: "image/jpeg" });
const goodPhoto = http.post("/api/tryon/validate-photo", () => HttpResponse.json({ ok: true, width: 768, height: 1024, checks: [] }));

async function prepare(user: ReturnType<typeof renderApp>) {
  await screen.findByRole("link", { name: "Your account" });
  await user.upload(await screen.findByLabelText("Your photo"), photo());
  await screen.findByText("This photo looks good.");
  await user.click(screen.getByRole("checkbox", { name: /I agree to my photo being processed/ }));
}

describe("virtual try-on page", () => {
  it("says so when no provider is configured, and blocks the button", async () => {
    server.use(goodPhoto, http.get("/api/tryon/status", () => HttpResponse.json({ ...fixtures.service, configured: false, message: NOT_CONFIGURED, model_name: null })));
    const user = renderApp(PATH, { as: fixtures.user });
    expect(await screen.findByText(NOT_CONFIGURED)).toBeVisible();
    await prepare(user);
    expect(screen.getByRole("button", { name: "Create preview" })).toBeDisabled();
  });

  it("asks guests to sign in before they add a photo", async () => {
    renderApp(PATH);
    expect(await screen.findByText(/so that only you can open your photo/)).toBeVisible();
    expect(screen.queryByLabelText("Your photo")).not.toBeInTheDocument();
  });

  it("needs consent, then uploads, waits and shows the comparison", async () => {
    let sent: FormData | undefined;
    server.use(
      goodPhoto,
      http.post("/api/tryon", async ({ request }) => {
        sent = await request.formData();
        return HttpResponse.json(fixtures.tryOn({ status: "queued", has_result: false }), { status: 202 });
      }),
      http.get("/api/tryon/t1", () => HttpResponse.json(fixtures.tryOn())),
      http.get("/api/tryon/t1/:kind", () => new HttpResponse("image bytes", { headers: { "Content-Type": "image/jpeg" } })),
    );
    const user = renderApp(PATH, { as: fixtures.user });
    await screen.findByRole("link", { name: "Your account" });
    await user.upload(await screen.findByLabelText("Your photo"), photo());
    await screen.findByText("This photo looks good.");
    expect(screen.getByRole("button", { name: "Create preview" })).toBeDisabled();
    await user.click(screen.getByRole("checkbox", { name: /I agree/ }));
    await user.click(screen.getByRole("button", { name: "Create preview" }));
    expect(await screen.findByLabelText("Compare the original photo with the AI preview")).toBeInTheDocument();
    expect([sent?.get("product_id"), sent?.get("garment_area"), sent?.get("consent")]).toEqual(["p1", "upper_body", "true"]);
    expect(screen.getByRole("link", { name: "Download" })).toHaveAttribute("download", "stylefit-crew-tee-navy.jpg");
    expect(screen.getByText(/AI-generated preview by FASHN VTON v1.5/)).toBeVisible();
  });

  it("explains a failed generation and offers another try", async () => {
    server.use(
      goodPhoto,
      http.post("/api/tryon", () => HttpResponse.json(fixtures.tryOn({ status: "queued", has_result: false }), { status: 202 })),
      http.get("/api/tryon/t1", () => HttpResponse.json(fixtures.tryOn({ status: "failed", has_result: false, error_message: "The try-on service is busy right now." }))),
    );
    const user = renderApp(PATH, { as: fixtures.user });
    await prepare(user);
    await user.click(screen.getByRole("button", { name: "Create preview" }));
    expect(await screen.findByText("The try-on service is busy right now.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Try again" })).toBeEnabled();
  });

  it("blocks a photo the server rejects", async () => {
    server.use(http.post("/api/tryon/validate-photo", () => fail(422, "image_too_small", "This image is 200 x 300 pixels.")));
    const user = renderApp(PATH, { as: fixtures.user });
    await screen.findByRole("link", { name: "Your account" });
    await user.upload(await screen.findByLabelText("Your photo"), photo());
    expect(await screen.findByText("This image is 200 x 300 pixels.")).toBeVisible();
    await user.click(screen.getByRole("checkbox", { name: /I agree/ }));
    expect(screen.getByText("Choose a different photo.")).toBeVisible();
  });
});

describe("compare slider", () => {
  it("reveals more of the original as it moves", async () => {
    render(<CompareSlider before="before.jpg" after="after.jpg" ratio={0.75} />);
    fireEvent.change(screen.getByRole("slider"), { target: { value: "80" } });
    await waitFor(() => expect(screen.getByAltText("Your original photo")).toHaveStyle({ clipPath: "inset(0 20% 0 0)" }));
  });
});

describe("local file check", () => {
  it.each([
    [new File(["x"], "a.jpg", { type: "image/jpeg" }), null],
    [new File(["x"], "a.gif", { type: "image/gif" }), "Choose a JPG, PNG or WebP image."],
    [new File([], "a.png", { type: "image/png" }), "This file is empty. Choose another one."],
    [new File([new Uint8Array(3 * 1024 * 1024)], "a.png", { type: "image/png" }), "This image is 3.0 MB. The limit is 2 MB."],
  ])("checks %o", (file, message) => expect(checkImageFile(file, 2)).toBe(message));
});
