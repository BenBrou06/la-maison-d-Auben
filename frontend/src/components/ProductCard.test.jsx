import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { getProduct } from "@/lib/api";
import { ProductCard } from "./ProductCard";

global.IS_REACT_ACT_ENVIRONMENT = true;
let mockReduceMotion = false;

jest.mock("@/lib/api", () => ({
  getProduct: jest.fn(),
  mediaUrl: (path) => path,
}));

jest.mock("framer-motion", () => ({
  useReducedMotion: () => mockReduceMotion,
}));

jest.mock("@/components/Screenshot", () => ({
  Screenshot: ({ url, caption, onImageLoad, onImageError, viewTransitionName }) => (
    <div data-testid="product-screenshot" data-view-transition-name={viewTransitionName}>
      {url && <img src={url} alt={caption} onLoad={onImageLoad} onError={onImageError} />}
    </div>
  ),
}));

describe("ProductCard view transition fallback", () => {
  let container;
  let root;
  let queryClient;
  let originalStartViewTransition;

  beforeEach(() => {
    mockReduceMotion = false;
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    originalStartViewTransition = document.startViewTransition;
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: undefined,
    });
  });

  afterEach(() => {
    act(() => root.unmount());
    queryClient.clear();
    container.remove();
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: originalStartViewTransition,
    });
    jest.clearAllMocks();
  });

  test("the product image navigates immediately when View Transitions are unavailable", async () => {
    const product = {
      slug: "demo-produit",
      name: "Produit démo",
      main_image: "/images/demo.jpg",
      purchasable: false,
      pricing: { active: false },
      short_description: "Description de test",
    };
    queryClient.setQueryData(["product", product.slug], product);
    getProduct.mockResolvedValue(product);

    await act(async () => {
      root.render(
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={["/boutique"]}>
            <Routes>
              <Route path="/boutique" element={<ProductCard product={product} />} />
              <Route path="/boutique/:slug" element={<p data-testid="product-detail">Fiche produit</p>} />
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>,
      );
    });

    const card = container.querySelector('[data-testid="product-card-demo-produit"]');
    const image = container.querySelector("img");
    act(() => image.dispatchEvent(new Event("load", { bubbles: false })));
    expect(card.tagName).toBe("A");
    expect(card.getAttribute("href")).toBe("/boutique/demo-produit");

    act(() => image.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, button: 0, detail: 1 })));

    expect(container.querySelector('[data-testid="product-detail"]')).not.toBeNull();
  });

  test("uses a product-specific transition when the product and image are ready", async () => {
    const product = {
      slug: "demo-produit",
      name: "Produit démo",
      main_image: "/images/demo.jpg",
      purchasable: false,
      pricing: { active: false },
      short_description: "Description de test",
    };
    const transitionError = new DOMException("Transition aborted", "InvalidStateError");
    const warn = jest.spyOn(console, "warn").mockImplementation(() => {});
    const startViewTransition = jest.fn((callback) => {
      callback();
      return { ready: Promise.reject(transitionError), finished: Promise.resolve() };
    });
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: startViewTransition,
    });
    queryClient.setQueryData(["product", product.slug], product);

    await act(async () => {
      root.render(
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={["/boutique"]}>
            <Routes>
              <Route path="/boutique" element={<ProductCard product={product} />} />
              <Route path="/boutique/:slug" element={<p data-testid="product-detail">Fiche produit</p>} />
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>,
      );
    });

    const image = container.querySelector("img");
    expect(container.querySelector('[data-testid="product-screenshot"]').getAttribute("data-view-transition-name")).toBeNull();
    act(() => image.dispatchEvent(new Event("load")));
    expect(container.querySelector('[data-testid="product-screenshot"]').dataset.viewTransitionName)
      .toBe("product-image-demo-produit");

    act(() => image.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, button: 0, detail: 1 })));
    await act(async () => Promise.resolve());

    expect(startViewTransition).toHaveBeenCalledTimes(1);
    expect(warn).toHaveBeenCalledWith(
      "[view-transition] Native transition skipped; navigation continued.",
      transitionError,
    );
    expect(container.querySelector('[data-testid="product-detail"]')).not.toBeNull();
    warn.mockRestore();
  });

  test("does not start a shared transition when the product has no image", async () => {
    const product = {
      slug: "sans-image",
      name: "Produit sans image",
      main_image: "",
      purchasable: false,
      pricing: { active: false },
      short_description: "Description de test",
    };
    const startViewTransition = jest.fn();
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: startViewTransition,
    });
    queryClient.setQueryData(["product", product.slug], product);

    await act(async () => {
      root.render(
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={["/boutique"]}>
            <Routes>
              <Route path="/boutique" element={<ProductCard product={product} />} />
              <Route path="/boutique/:slug" element={<p data-testid="product-detail">Fiche produit</p>} />
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>,
      );
    });

    const link = container.querySelector('[data-testid="product-cta-sans-image"]');
    act(() => link.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, button: 0, detail: 1 })));

    expect(startViewTransition).not.toHaveBeenCalled();
    expect(container.querySelector('[data-testid="product-detail"]')).not.toBeNull();
  });

  test("uses normal navigation with reduced motion enabled", async () => {
    mockReduceMotion = true;
    const product = {
      slug: "mouvement-reduit",
      name: "Produit",
      main_image: "/images/demo.jpg",
      purchasable: false,
      pricing: { active: false },
      short_description: "Description de test",
    };
    const startViewTransition = jest.fn();
    Object.defineProperty(document, "startViewTransition", {
      configurable: true,
      value: startViewTransition,
    });
    queryClient.setQueryData(["product", product.slug], product);

    await act(async () => {
      root.render(
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={["/boutique"]}>
            <Routes>
              <Route path="/boutique" element={<ProductCard product={product} />} />
              <Route path="/boutique/:slug" element={<p data-testid="product-detail">Fiche produit</p>} />
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>,
      );
    });
    act(() => container.querySelector("img").dispatchEvent(new Event("load")));
    const link = container.querySelector('[data-testid="product-cta-mouvement-reduit"]');
    act(() => link.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, button: 0, detail: 1 })));

    expect(startViewTransition).not.toHaveBeenCalled();
    expect(container.querySelector('[data-testid="product-detail"]')).not.toBeNull();
  });
});
