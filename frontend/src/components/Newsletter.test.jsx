import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { toast } from "sonner";
import { subscribeNewsletter } from "@/lib/api";
import { Newsletter } from "./Newsletter";

global.IS_REACT_ACT_ENVIRONMENT = true;
let mockReduceMotion = false;

jest.mock("@/lib/api", () => ({
  subscribeNewsletter: jest.fn(),
}));

jest.mock("sonner", () => ({
  toast: { success: jest.fn(), error: jest.fn() },
}));

jest.mock("framer-motion", () => ({
  useReducedMotion: () => mockReduceMotion,
}));

describe("Newsletter", () => {
  let container;
  let root;

  beforeEach(() => {
    mockReduceMotion = false;
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    jest.clearAllMocks();
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  const render = async (title) => {
    await act(async () => {
      root.render(<MemoryRouter><Newsletter title={title} /></MemoryRouter>);
    });
  };

  const fillEmail = () => {
    const input = container.querySelector('[data-testid="newsletter-email-input"]');
    const setter = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(input), "value").set;
    setter.call(input, "demo@example.test");
    act(() => input.dispatchEvent(new Event("input", { bubbles: true })));
  };

  const acceptConsent = () => {
    act(() => container.querySelector('[data-testid="newsletter-consent-checkbox"]').click());
  };

  const submit = () => act(() => {
    container.querySelector('[data-testid="newsletter-form"]').dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });

  test("shows a readable fallback instead of a raw translation key", async () => {
    await render(undefined);

    expect(container.textContent).toContain("Recevez nos nouveaux outils et ressources gratuitement.");
    expect(container.textContent).not.toContain("newsletter.title");
  });

  test("confirms only an API success or already-subscribed response", async () => {
    await render("Titre de test");
    fillEmail();
    acceptConsent();
    subscribeNewsletter.mockResolvedValue({
      status: "already",
      message: "Vous êtes déjà inscrit·e. Merci !",
    });

    await act(async () => {
      container.querySelector('[data-testid="newsletter-form"]').dispatchEvent(
        new Event("submit", { bubbles: true, cancelable: true }),
      );
    });

    expect(subscribeNewsletter).toHaveBeenCalledTimes(1);
    expect(container.querySelector('[data-testid="newsletter-send-icon"]').getAttribute("class")).toContain("opacity-0");
    expect(container.querySelector('[data-testid="newsletter-confirm-icon"]').getAttribute("class")).toContain("opacity-100");
    expect(container.querySelector('[data-testid="newsletter-success"]')).toBeNull();
    expect(toast.success).not.toHaveBeenCalled();

    await act(async () => new Promise((resolve) => setTimeout(resolve, 200)));
    expect(container.querySelector('[data-testid="newsletter-success"]').textContent).toContain("déjà inscrit·e");
    expect(toast.success).toHaveBeenCalledTimes(1);
  });

  test("keeps the form open after a server error or an unrecognized response", async () => {
    await render("Titre de test");
    fillEmail();
    acceptConsent();
    subscribeNewsletter.mockRejectedValueOnce(new Error("network"))
      .mockResolvedValueOnce({ status: "pending" });

    await act(async () => {
      container.querySelector('[data-testid="newsletter-form"]').dispatchEvent(
        new Event("submit", { bubbles: true, cancelable: true }),
      );
    });
    expect(container.querySelector('[data-testid="newsletter-success"]')).toBeNull();
    expect(toast.error).toHaveBeenCalledTimes(1);

    await act(async () => {
      container.querySelector('[data-testid="newsletter-form"]').dispatchEvent(
        new Event("submit", { bubbles: true, cancelable: true }),
      );
    });
    expect(container.querySelector('[data-testid="newsletter-success"]')).toBeNull();
    expect(toast.success).not.toHaveBeenCalled();
    expect(toast.error).toHaveBeenCalledTimes(2);
  });

  test("ignores duplicate submissions while waiting for a slow response", async () => {
    await render("Titre de test");
    fillEmail();
    acceptConsent();
    let resolveResponse;
    const pending = new Promise((resolve) => { resolveResponse = resolve; });
    subscribeNewsletter.mockReturnValue(pending);

    act(() => {
      const form = container.querySelector('[data-testid="newsletter-form"]');
      form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
      form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    });
    expect(subscribeNewsletter).toHaveBeenCalledTimes(1);
    expect(container.querySelector('[data-testid="newsletter-submit-btn"]').disabled).toBe(true);

    await act(async () => {
      resolveResponse({ status: "ok", message: "Merci pour votre inscription !" });
      await pending;
    });
    expect(container.querySelector('[data-testid="newsletter-success"]')).toBeNull();
    await act(async () => new Promise((resolve) => setTimeout(resolve, 200)));
    expect(container.querySelector('[data-testid="newsletter-success"]')).not.toBeNull();
  });

  test("shows confirmation immediately for reduced-motion users", async () => {
    mockReduceMotion = true;
    await render("Titre de test");
    fillEmail();
    acceptConsent();
    subscribeNewsletter.mockResolvedValue({ status: "ok", message: "Inscription confirmée." });

    await act(async () => {
      container.querySelector('[data-testid="newsletter-form"]').dispatchEvent(
        new Event("submit", { bubbles: true, cancelable: true }),
      );
    });

    expect(container.querySelector('[data-testid="newsletter-success"]').textContent).toContain("Inscription confirmée.");
    expect(toast.success).toHaveBeenCalledTimes(1);
  });
});
