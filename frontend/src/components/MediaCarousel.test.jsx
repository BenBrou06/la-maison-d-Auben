import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MediaCarousel } from "./MediaCarousel";

global.IS_REACT_ACT_ENVIRONMENT = true;

jest.mock("embla-carousel-react", () => () => [() => {}, null]);

describe("MediaCarousel lightbox", () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement("div");
    container.id = "root";
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  test("supports keyboard navigation, Escape, and trigger focus restoration", () => {
    const media = [
      { key: "first", type: "image", url: "/first.png", caption: "Première image" },
      { key: "second", type: "image", url: "/second.png", caption: "Deuxième image" },
    ];
    act(() => root.render(<MediaCarousel media={media} />));

    const trigger = container.querySelector('[data-testid="carousel-image-btn-0"]');
    trigger.focus();
    act(() => trigger.click());

    const dialog = document.querySelector('[data-testid="lightbox"]');
    const close = document.querySelector('[data-testid="lightbox-close-btn"]');
    expect(dialog.getAttribute("aria-modal")).toBe("true");
    expect(container.getAttribute("aria-hidden")).toBe("true");
    expect(document.activeElement).toBe(close);

    act(() => window.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true, cancelable: true })));
    expect(dialog.getAttribute("aria-label")).toBe("Deuxième image");

    act(() => window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true })));
    expect(document.querySelector('[data-testid="lightbox"]')).toBeNull();
    expect(container.hasAttribute("aria-hidden")).toBe(false);
    expect(document.activeElement).toBe(trigger);
  });
});
