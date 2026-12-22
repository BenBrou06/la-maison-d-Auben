import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { BeforeYouBuy, accessOf } from "./ProductSections";

global.IS_REACT_ACT_ENVIRONMENT = true;

jest.mock("@/components/Reveal", () => ({
  Reveal: ({ children }) => <div>{children}</div>,
}));

describe("BeforeYouBuy", () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  const render = async (product, purchasable = product.purchasable !== false) => {
    await act(async () => {
      root.render(
        <MemoryRouter>
          <BeforeYouBuy product={product} purchasable={purchasable} />
        </MemoryRouter>,
      );
    });
  };

  test("hides delivery and download promises for an unavailable product", async () => {
    const product = {
      purchasable: false,
      download_filename: "demo.xlsx",
      contents: ["Fichier de démonstration"],
      compatibility: ["Données fictives"],
      practical: { access: "Accès immédiat fictif" },
    };

    await render(product, false);

    expect(container.textContent).not.toContain("Ce que vous recevez");
    expect(container.textContent).not.toContain("Format fourni");
    expect(container.textContent).not.toContain("Accès après achat");
    expect(container.textContent).not.toContain("Accès immédiat fictif");
    expect(container.textContent).toContain("Compatibilité");
    expect(container.textContent).toContain("Produit numérique, sans envoi physique.");
    expect(accessOf(product)).toBe("");
  });

  test("preserves receipt, format and access information for an available product", async () => {
    const product = {
      purchasable: true,
      download_filename: "modele.xlsx",
      download_terms: { days: 7, limit: 3 },
      contents: ["Tableau de suivi"],
      compatibility: ["Excel"],
      practical: { level: "Débutant" },
    };

    await render(product, true);

    expect(container.textContent).toContain("Ce que vous recevez");
    expect(container.textContent).toContain("Tableau de suivi");
    expect(container.textContent).toContain("Classeur Excel (.xlsx)");
    expect(container.textContent).toContain("7 jours (3 téléchargements)");
    expect(container.querySelector('[data-testid="buy-now-btn"]')).toBeNull();
  });

  test("tolerates missing optional product details without rendering empty cards", async () => {
    await render({ purchasable: true }, true);

    expect(container.querySelector('[data-testid="before-you-buy"]')).not.toBeNull();
    expect(container.querySelector('[data-testid="practical-info"]')).not.toBeNull();
    expect(container.textContent).not.toContain("Compatibilité");
    expect(container.textContent).not.toContain("Ce que vous recevez");
  });
});
