import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { Reveal } from "./Reveal";

global.IS_REACT_ACT_ENVIRONMENT = true;
let mockReduceMotion = false;

jest.mock("framer-motion", () => {
  const React = require("react");
  return {
    useReducedMotion: () => mockReduceMotion,
    motion: {
      div: ({ children, className, onAnimationComplete }) => (
        <div className={className} data-testid="motion-reveal" onAnimationEnd={onAnimationComplete}>
          {children}
        </div>
      ),
    },
  };
});

describe("Reveal", () => {
  let container;
  let root;

  beforeEach(() => {
    mockReduceMotion = false;
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    jest.clearAllMocks();
  });

  test("reports a completed reveal once so a remounted item can skip it", () => {
    const revealed = new Set();
    const onReveal = () => revealed.add("product");
    act(() => root.render(<Reveal onReveal={onReveal}>Produit</Reveal>));

    const animated = container.querySelector('[data-testid="motion-reveal"]');
    expect(animated).not.toBeNull();
    act(() => {
      animated.dispatchEvent(new Event("animationend", { bubbles: true }));
      animated.dispatchEvent(new Event("animationend", { bubbles: true }));
    });
    expect(revealed.has("product")).toBe(true);

    act(() => root.render(<Reveal skipAnimation={revealed.has("product")}>Produit</Reveal>));
    expect(container.querySelector('[data-testid="motion-reveal"]')).toBeNull();
    expect(container.textContent).toBe("Produit");
  });

  test("renders without motion when reduced motion is requested", () => {
    mockReduceMotion = true;
    act(() => root.render(<Reveal onReveal={jest.fn()}>Produit</Reveal>));

    expect(container.querySelector('[data-testid="motion-reveal"]')).toBeNull();
    expect(container.textContent).toBe("Produit");
  });
});
