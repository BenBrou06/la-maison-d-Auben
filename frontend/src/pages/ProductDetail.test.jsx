import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { useQuery } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { getCategories, getProduct } from "@/lib/api";
import ProductDetail from "./ProductDetail";

global.IS_REACT_ACT_ENVIRONMENT = true;

jest.mock("@/lib/api", () => ({
  getCategories: jest.fn(),
  getProduct: jest.fn(),
  createCheckout: jest.fn(),
  mediaUrl: (path) => path,
}));

jest.mock("@tanstack/react-query", () => ({
  ...jest.requireActual("@tanstack/react-query"),
  useQuery: jest.fn(),
}));

jest.mock("@/components/Seo", () => ({ Seo: () => null }));
jest.mock("@/components/Reveal", () => ({
  Reveal: ({ children, skipAnimation }) => <div data-testid="product-reveal" data-skip-animation={Boolean(skipAnimation)}>{children}</div>,
}));
jest.mock("@/components/MediaCarousel", () => ({
  MediaCarousel: ({ sharedElementName }) => <div data-testid="product-gallery" data-shared-name={sharedElementName} />,
  playableMedia: (media) => media.filter((item) => item.url || item.storage_path),
}));
jest.mock("@/components/Screenshot", () => ({ HeroVisual: () => <div /> }));
jest.mock("@/components/Testimonials", () => ({ Testimonials: () => null }));
jest.mock("@/lib/content", () => ({
  useContent: () => ({ product_link: "Déposer un avis" }),
}));

describe("ProductDetail purchase availability", () => {
  let container;
  let root;
  let originalStartViewTransition;

  beforeEach(() => {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    getCategories.mockResolvedValue([]);
    originalStartViewTransition = document.startViewTransition;
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: originalStartViewTransition,
    });
    jest.clearAllMocks();
  });

  const render = (product, locationState) => {
    useQuery.mockImplementation(({ queryKey }) => ({
      data: queryKey[0] === "product" ? product : [],
      isLoading: false,
      isError: false,
    }));
    getProduct.mockResolvedValue(product);
    act(() => {
      root.render(
        <MemoryRouter initialEntries={[{ pathname: `/boutique/${product.slug}`, state: locationState }]}>
          <Routes>
            <Route path="/boutique" element={<p data-testid="shop-route">Boutique</p>} />
            <Route path="/boutique/:slug" element={<ProductDetail />} />
          </Routes>
        </MemoryRouter>,
      );
    });
  };

  const product = (overrides = {}) => ({
    slug: "demo-produit",
    name: "Produit de test",
    purchasable: true,
    price: 12,
    currency: "eur",
    pricing: { final: 12, base: 12, active: false },
    short_description: "Description courte.",
    description: "Présentation éditoriale.",
    benefits: [],
    features: [],
    faq: [],
    reassurance: [],
    ...overrides,
  });

  test("does not render purchase, receipt, format or download access for coming-soon products", async () => {
    render(product({
      purchasable: false,
      download_filename: "demo.xlsx",
      contents: ["Fichier fictif"],
      compatibility: ["Exemple seulement"],
      practical: { access: "Accès fictif après paiement" },
    }));

    expect(container.querySelector('[data-testid="buy-now-btn"]')).toBeNull();
    expect(container.querySelector('[data-testid="buy-now-btn-final"]')).toBeNull();
    expect(container.textContent).not.toContain("Ce que vous recevez");
    expect(container.textContent).not.toContain("Format fourni");
    expect(container.textContent).not.toContain("Accès après achat");
    expect(container.textContent).not.toContain("Accès fictif après paiement");
    expect(container.querySelector('[data-testid="before-you-buy"]')).not.toBeNull();
  });

  test("preserves the purchase flow and download details for an available product", async () => {
    render(product({
      download_filename: "modele.xlsx",
      contents: ["Fichier Excel"],
      compatibility: ["Excel"],
    }));

    expect(container.querySelector('[data-testid="buy-now-btn"]')).not.toBeNull();
    expect(container.querySelector('[data-testid="buy-now-btn-final"]')).not.toBeNull();
    expect(container.textContent).toContain("Ce que vous recevez");
    expect(container.textContent).toContain("Classeur Excel (.xlsx)");
    expect(container.textContent).toContain("Accès après achat");
  });

  test("renders an available product when optional editorial data is absent", async () => {
    render(product({
      benefits: undefined,
      features: undefined,
      faq: undefined,
      contents: undefined,
      compatibility: undefined,
      practical: undefined,
      reassurance: undefined,
    }));

    expect(container.querySelector('[data-testid="buy-now-btn"]')).not.toBeNull();
    expect(container.querySelector('[data-testid="benefits-section"]')).toBeNull();
    expect(container.querySelector('[data-testid="before-you-buy"]')).not.toBeNull();
    expect(container.textContent).not.toContain("Ce que vous recevez");
    expect(container.textContent).not.toContain("Compatibilité");
  });

  test("shares the matching image and skips Reveal only for card-origin transitions", () => {
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: jest.fn(),
    });
    render(product({ main_image: "/mock-product-image.jpg" }), { sharedProductSlug: "demo-produit" });

    expect(container.querySelector('[data-testid="product-gallery"]').getAttribute("data-shared-name"))
      .toBe("product-image-demo-produit");
    expect(container.querySelector('[data-testid="product-reveal"]').getAttribute("data-skip-animation")).toBe("true");
  });

  test("keeps the normal Reveal when opening a product directly", () => {
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: jest.fn(),
    });
    render(product({ main_image: "/mock-product-image.jpg" }));

    expect(container.querySelector('[data-testid="product-reveal"]').getAttribute("data-skip-animation")).toBe("false");
  });

  test("returns to the boutique without waiting when the back link is activated", () => {
    const startViewTransition = jest.fn((callback) => {
      callback();
      return { finished: Promise.resolve() };
    });
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: startViewTransition,
    });
    render(product({ main_image: "/mock-product-image.jpg" }), { sharedProductSlug: "demo-produit" });

    act(() => container.querySelector('[data-testid="back-to-shop"]').dispatchEvent(
      new MouseEvent("click", { bubbles: true, cancelable: true, button: 0, detail: 1 }),
    ));

    expect(startViewTransition).toHaveBeenCalledTimes(1);
    expect(container.querySelector('[data-testid="shop-route"]')).not.toBeNull();
  });
});
