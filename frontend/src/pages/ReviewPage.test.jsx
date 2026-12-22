import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { getProducts } from "@/lib/api";
import ReviewPage from "./ReviewPage";

global.IS_REACT_ACT_ENVIRONMENT = true;
let mockReduceMotion = false;

jest.mock("@/lib/api", () => ({
  getProducts: jest.fn(),
  getReviewInvitation: jest.fn(),
  submitReview: jest.fn(),
}));

jest.mock("@/components/Seo", () => ({ Seo: () => null }));
jest.mock("@/components/Reveal", () => ({ Reveal: ({ children }) => <div>{children}</div> }));
jest.mock("@/lib/content", () => ({
  useContent: () => ({
    seo_title: "Avis",
    seo_description: "Déposer un avis",
    eyebrow: "Votre avis",
    title: "Donner mon avis",
    intro: "Partagez votre expérience.",
    product_label: "Avis sur un produit",
    product_text: "Votre expérience produit.",
    brand_label: "Avis sur la marque",
    brand_text: "Votre expérience de marque.",
    consent_label: "J'autorise la publication de mon témoignage.",
    submit_label: "Envoyer mon avis",
    privacy_note: "Votre e-mail reste privé.",
    success_title: "Merci",
    success_text: "Votre avis a été reçu.",
    product_link: "Déposer un avis",
  }),
  InlineText: ({ text }) => <>{text}</>,
}));
jest.mock("framer-motion", () => ({
  useReducedMotion: () => mockReduceMotion,
}));

describe("ReviewPage keyboard accessibility", () => {
  let container;
  let root;
  let queryClient;
  let originalAnimateDescriptor;
  let animateSpy;
  let animateContexts;

  beforeEach(() => {
    mockReduceMotion = false;
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    getProducts.mockResolvedValue([]);
    originalAnimateDescriptor = Object.getOwnPropertyDescriptor(HTMLElement.prototype, "animate");
    animateContexts = [];
    animateSpy = jest.fn(function animate() {
      animateContexts.push(this);
      return { id: "", cancel: jest.fn() };
    });
    Object.defineProperty(HTMLElement.prototype, "animate", {
      configurable: true,
      value: animateSpy,
    });
  });

  afterEach(() => {
    act(() => root.unmount());
    queryClient.clear();
    container.remove();
    if (originalAnimateDescriptor) Object.defineProperty(HTMLElement.prototype, "animate", originalAnimateDescriptor);
    else delete HTMLElement.prototype.animate;
    jest.restoreAllMocks();
    jest.clearAllMocks();
  });

  const render = async () => {
    await act(async () => {
      root.render(
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={["/donner-mon-avis"]}>
            <ReviewPage />
          </MemoryRouter>
        </QueryClientProvider>,
      );
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  };

  const submit = () => act(() => {
    container.querySelector('[data-testid="review-form"]').dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });

  test("moves through rating choices with arrow keys", async () => {
    await render();
    const first = container.querySelector('[data-testid="review-star-1"]');
    const second = container.querySelector('[data-testid="review-star-2"]');
    first.focus();

    act(() => first.dispatchEvent(new KeyboardEvent("keydown", {
      key: "ArrowRight",
      bubbles: true,
      cancelable: true,
    })));

    expect(document.activeElement).toBe(second);
    expect(second.getAttribute("aria-checked")).toBe("true");
  });

  test("associates client validation errors and focuses the invalid field", async () => {
    await render();
    submit();

    const category = container.querySelector('[role="radiogroup"][aria-label="Catégorie du témoignage"]');
    expect(document.activeElement).toBe(category);
    expect(category.getAttribute("aria-describedby")).toBe("review-error");
    expect(container.querySelector('[data-testid="review-error"]').getAttribute("role")).toBe("alert");

    act(() => container.querySelector('[data-testid="review-kind-brand"]').click());
    submit();

    const name = container.querySelector('[data-testid="review-name"]');
    expect(document.activeElement).toBe(name);
    expect(name.getAttribute("aria-invalid")).toBe("true");
    expect(name.getAttribute("aria-describedby")).toBe("review-error");
  });

  test("shakes only the invalid field and continues smoothly after another attempt", async () => {
    await render();
    submit();

    const category = container.querySelector('[role="radiogroup"][aria-label="Catégorie du témoignage"]');
    expect(animateSpy).toHaveBeenCalledTimes(1);
    expect(animateContexts[0]).toBe(category);
    expect(animateSpy.mock.calls[0][1].duration).toBe(220);
    expect(document.activeElement).toBe(category);
    expect(category.classList.contains("review-invalid-field")).toBe(true);

    const runningAnimation = { id: "review-invalid-field", cancel: jest.fn() };
    category.getAnimations = jest.fn(() => [runningAnimation]);
    jest.spyOn(window, "getComputedStyle").mockReturnValue({ transform: "matrix(1, 0, 0, 1, 1, 0)" });
    submit();

    expect(runningAnimation.cancel).toHaveBeenCalledTimes(1);
    expect(animateSpy).toHaveBeenCalledTimes(2);
    expect(animateSpy.mock.calls[1][0][0].transform).toBe("matrix(1, 0, 0, 1, 1, 0)");
  });

  test("keeps static invalid feedback without motion when reduced motion is enabled", async () => {
    mockReduceMotion = true;
    await render();
    submit();

    const category = container.querySelector('[role="radiogroup"][aria-label="Catégorie du témoignage"]');
    expect(animateSpy).not.toHaveBeenCalled();
    expect(category.getAttribute("aria-invalid")).toBe("true");
    expect(category.classList.contains("review-invalid-field")).toBe(true);
    expect(document.activeElement).toBe(category);
  });
});
