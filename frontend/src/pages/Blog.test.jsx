import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { getArticles } from "@/lib/api";
import Blog from "./Blog";

global.IS_REACT_ACT_ENVIRONMENT = true;
let mockReduceMotion = false;
let mockMotionSet;

jest.mock("@/lib/api", () => ({
  getArticles: jest.fn(),
  mediaUrl: (path) => path,
}));

jest.mock("@/components/Seo", () => ({ Seo: () => null }));
jest.mock("@/components/Reveal", () => ({
  Reveal: ({ children }) => <div>{children}</div>,
}));
jest.mock("@/lib/content", () => ({
  useContent: () => ({
    seo_title: "Ressources",
    seo_description: "Articles",
    eyebrow: "Nos ressources",
    title: "Ressources",
    intro: "Conseils pratiques.",
    read_more: "Lire la suite",
  }),
}));
jest.mock("framer-motion", () => {
  const React = require("react");
  return {
    motion: {
      div: ({ className, style, ...props }) => {
        const { x, y, ...domStyle } = style;
        return <div {...props} className={className} style={{ ...domStyle, transform: `translate(${x.get()}px, ${y.get()}px)` }} />;
      },
    },
    useMotionValue: (initial) => {
      const value = React.useRef(initial);
      return React.useMemo(() => ({
        get: () => value.current,
        set: (next) => {
          value.current = next;
          mockMotionSet(next);
        },
      }), [value]);
    },
    useReducedMotion: () => mockReduceMotion,
    useSpring: (value) => value,
  };
});

describe("Featured article spotlight", () => {
  let container;
  let root;
  let queryClient;
  let originalMatchMedia;

  beforeEach(() => {
    mockReduceMotion = false;
    mockMotionSet = jest.fn();
    originalMatchMedia = window.matchMedia;
    window.matchMedia = jest.fn(() => ({ matches: true }));
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const articles = [{
      slug: "article-vedette",
      title: "Article vedette",
      category: "Organisation",
      excerpt: "Un conseil de démonstration.",
      cover_image: "/mock-cover.jpg",
    }];
    getArticles.mockResolvedValue(articles);
    queryClient.setQueryData(["articles"], articles);
  });

  afterEach(() => {
    act(() => root.unmount());
    queryClient.clear();
    container.remove();
    window.matchMedia = originalMatchMedia;
    jest.clearAllMocks();
  });

  const render = async () => {
    await act(async () => {
      root.render(
        <QueryClientProvider client={queryClient}>
          <MemoryRouter>
            <Blog />
          </MemoryRouter>
        </QueryClientProvider>,
      );
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  };

  const pointerEvent = (type, pointerType, clientX = 0, clientY = 0) => {
    const event = new MouseEvent(type, { bubbles: true, clientX, clientY });
    Object.defineProperty(event, "pointerType", { value: pointerType });
    return event;
  };

  test("tracks a fine pointer with motion values and fades out on leave", async () => {
    await render();
    const target = container.querySelector('[data-testid="featured-image-target"]');
    const layer = container.querySelector(".featured-spotlight-layer");

    act(() => target.dispatchEvent(pointerEvent("pointerover", "mouse", 200, 100)));
    expect(layer.style.opacity).toBe("0.55");
    expect(mockMotionSet.mock.calls.slice(-2).map(([value]) => value)).toEqual([20, -80]);

    act(() => target.dispatchEvent(pointerEvent("pointermove", "mouse", 220, 110)));
    expect(mockMotionSet.mock.calls.slice(-2).map(([value]) => value)).toEqual([40, -70]);

    act(() => target.dispatchEvent(pointerEvent("pointerout", "mouse")));
    expect(layer.style.opacity).toBe("0");
  });

  test("does not activate for touch or reduced-motion users", async () => {
    await render();
    const target = container.querySelector('[data-testid="featured-image-target"]');
    const layer = container.querySelector(".featured-spotlight-layer");

    act(() => target.dispatchEvent(pointerEvent("pointerover", "touch", 200, 100)));
    expect(layer.style.opacity).toBe("0");
    expect(mockMotionSet).not.toHaveBeenCalled();

    mockReduceMotion = true;
    await render();
    act(() => target.dispatchEvent(pointerEvent("pointerover", "mouse", 200, 100)));
    expect(layer.style.opacity).toBe("0");
    expect(mockMotionSet).not.toHaveBeenCalled();
  });
});
