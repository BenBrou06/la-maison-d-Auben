import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import Header from "./Header";

global.IS_REACT_ACT_ENVIRONMENT = true;

jest.mock("@/components/Logo", () => ({
  Logo: () => <span>Logo</span>,
}));

jest.mock("@/lib/content", () => ({
  useContent: () => ({
    nav_home: "Accueil",
    nav_shop: "Boutique",
    nav_resources: "Ressources",
    nav_about: "À propos",
    nav_faq: "FAQ",
    nav_contact: "Contact",
    shop_cta: "Voir la boutique",
  }),
}));

describe("Header mobile navigation", () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement("div");
    container.id = "root";
    document.body.appendChild(container);
    root = createRoot(container);
    act(() => root.render(<MemoryRouter><Header /></MemoryRouter>));
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  test("opens as an accessible dialog, traps focus, and restores focus on Escape", () => {
    const trigger = container.querySelector('[data-testid="mobile-menu-open-btn"]');
    trigger.getClientRects = () => [{ width: 44, height: 44 }];
    trigger.focus();
    act(() => trigger.click());

    const dialog = document.querySelector('[data-testid="mobile-menu-panel"]');
    const menuRoot = document.querySelector('[data-testid="mobile-menu-root"]');
    const close = document.querySelector('[data-testid="mobile-menu-close-btn"]');
    const last = document.querySelector('[data-testid="mobile-menu-shop-btn"]');

    expect(trigger.getAttribute("aria-expanded")).toBe("true");
    expect(dialog.getAttribute("aria-modal")).toBe("true");
    expect(menuRoot.getAttribute("aria-hidden")).toBe("false");
    expect(container.getAttribute("aria-hidden")).toBe("true");
    expect(document.activeElement).toBe(close);

    last.focus();
    act(() => document.dispatchEvent(new KeyboardEvent("keydown", { key: "Tab", bubbles: true, cancelable: true })));
    expect(document.activeElement).toBe(close);

    act(() => document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true })));
    expect(trigger.getAttribute("aria-expanded")).toBe("false");
    expect(menuRoot.getAttribute("aria-hidden")).toBe("true");
    expect(container.hasAttribute("aria-hidden")).toBe(false);
    expect(document.activeElement).toBe(trigger);
  });
});
