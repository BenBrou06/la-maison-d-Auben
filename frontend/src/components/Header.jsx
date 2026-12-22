import React, { useState, useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { Link, useLocation, NavLink } from "react-router-dom";
import { Menu, X, ShoppingBag } from "lucide-react";
import { Logo } from "@/components/Logo";
import { useContent } from "@/lib/content";

const NAV = [
  { to: "/", key: "nav_home", end: true },
  { to: "/boutique", key: "nav_shop" },
  { to: "/ressources", key: "nav_resources" },
  { to: "/a-propos", key: "nav_about" },
  { to: "/faq", key: "nav_faq" },
];

export const Header = () => {
  const c = useContent("header");
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  const menuButtonRef = useRef(null);
  const menuPanelRef = useRef(null);
  const wasOpenRef = useRef(false);

  useEffect(() => setOpen(false), [location.pathname]);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  useEffect(() => {
    if (!open) return undefined;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = previousOverflow; };
  }, [open]);
  useEffect(() => {
    const appRoot = document.getElementById("root");
    if (!open || !appRoot) return undefined;
    const previousInert = appRoot.inert;
    const previousAriaHidden = appRoot.getAttribute("aria-hidden");
    appRoot.inert = true;
    appRoot.setAttribute("aria-hidden", "true");
    return () => {
      appRoot.inert = previousInert;
      if (previousAriaHidden === null) appRoot.removeAttribute("aria-hidden");
      else appRoot.setAttribute("aria-hidden", previousAriaHidden);
    };
  }, [open]);
  useEffect(() => {
    if (!open) {
      if (wasOpenRef.current) {
        wasOpenRef.current = false;
        if (menuButtonRef.current?.isConnected && menuButtonRef.current.getClientRects().length) {
          menuButtonRef.current.focus();
        }
      }
      return undefined;
    }

    wasOpenRef.current = true;
    menuPanelRef.current?.querySelector("[data-testid='mobile-menu-close-btn']")?.focus();
    const onKeyDown = (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setOpen(false);
        return;
      }
      if (event.key !== "Tab" || !menuPanelRef.current) return;

      const focusable = [...menuPanelRef.current.querySelectorAll("a[href], button:not([disabled]), [tabindex]:not([tabindex='-1'])")];
      if (!focusable.length) {
        event.preventDefault();
        menuPanelRef.current.focus();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || !menuPanelRef.current.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !menuPanelRef.current.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  return (
    <header
      className={`sticky top-0 z-50 border-b transition-[background-color,border-color,backdrop-filter] duration-300 ${
        scrolled ? "border-[#E2DDD5] bg-[#FAF8F5]/90 backdrop-blur-md" : "border-transparent bg-[#FAF8F5]"
      }`}
    >
      <div className="container-app flex h-[70px] items-center justify-between">
        <Logo />
        <nav className="hidden items-center gap-1 lg:flex" data-testid="desktop-nav">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              data-testid={`nav-${n.to === "/" ? "home" : n.to.slice(1)}`}
              className={({ isActive }) =>
                `rounded-lg px-4 py-2 text-sm font-medium transition-colors ${
                  isActive ? "text-[#1E3A2B]" : "text-[#626D66] hover:text-[#1E3A2B]"
                }`
              }
            >
              {c[n.key]}
            </NavLink>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <Link
            to="/boutique"
            data-testid="header-shop-btn"
            className="hidden items-center gap-2 rounded-xl bg-[#1E3A2B] px-5 py-2.5 text-sm font-medium text-[#FAF8F5] transition-[background-color,transform] duration-200 hover:bg-[#3B6B4C] active:scale-[0.98] sm:inline-flex"
          >
            <ShoppingBag className="h-4 w-4" /> {c.shop_cta}
          </Link>
          <button
            onClick={() => setOpen(true)}
            ref={menuButtonRef}
            data-testid="mobile-menu-open-btn"
            aria-label="Ouvrir le menu"
            aria-expanded={open}
            aria-controls="mobile-menu-dialog"
            aria-haspopup="dialog"
            className="inline-flex h-11 w-11 items-center justify-center rounded-xl text-[#1E3A2B] transition-colors duration-150 hover:bg-[#EAF0EC] lg:hidden"
          >
            <Menu className="h-6 w-6" />
          </button>
        </div>
      </div>

      {/* Mobile drawer — rendu dans <body> : le backdrop-blur du header (au défilement) piégeait ce panneau fixe */}
      {createPortal(
        <div
          className={`fixed inset-0 z-[70] lg:hidden ${open ? "" : "pointer-events-none"}`}
          data-testid="mobile-menu-root"
          aria-hidden={!open}
          inert={!open}
        >
          <button
            type="button"
            tabIndex={-1}
            aria-label="Fermer le menu"
            className={`absolute inset-0 h-full w-full bg-[#1E3A2B]/40 transition-opacity duration-300 ${open ? "opacity-100" : "opacity-0"}`}
            onClick={() => setOpen(false)}
          />
          <div
            ref={menuPanelRef}
            id="mobile-menu-dialog"
            role="dialog"
            aria-modal="true"
            aria-label="Menu de navigation"
            tabIndex={-1}
            className={`absolute right-0 top-0 flex h-full w-[86%] max-w-sm flex-col overflow-y-auto bg-[#FAF8F5] shadow-2xl transition-transform duration-300 ${
              open ? "translate-x-0" : "translate-x-full"
            }`}
            data-testid="mobile-menu-panel"
          >
            <div className="flex h-[70px] items-center justify-between border-b border-[#E2DDD5] px-5">
              <Logo variant="mark" />
              <button onClick={() => setOpen(false)} data-testid="mobile-menu-close-btn" aria-label="Fermer" className="inline-flex h-11 w-11 items-center justify-center rounded-xl text-[#1E3A2B] transition-colors duration-150 hover:bg-[#EAF0EC]">
                <X className="h-6 w-6" />
              </button>
            </div>
            <nav className="flex flex-col gap-1 p-5" aria-label="Navigation principale">
              {NAV.map((n) => (
                <NavLink
                  key={n.to}
                  to={n.to}
                  end={n.end}
                  data-testid={`mobile-nav-${n.to === "/" ? "home" : n.to.slice(1)}`}
                  className={({ isActive }) =>
                    `rounded-xl px-4 py-3.5 text-base font-medium transition-colors ${
                      isActive ? "bg-[#EAF0EC] text-[#1E3A2B]" : "text-[#2C332E] hover:bg-[#F2EDE4]"
                    }`
                  }
                >
                  {c[n.key]}
                </NavLink>
              ))}
              <Link to="/contact" data-testid="mobile-nav-contact" className="rounded-xl px-4 py-3.5 text-base font-medium text-[#2C332E] hover:bg-[#F2EDE4]">
                {c.nav_contact}
              </Link>
            </nav>
            <div className="mt-auto p-5">
              <Link
                to="/boutique"
                data-testid="mobile-menu-shop-btn"
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#1E3A2B] px-5 py-3.5 font-medium text-[#FAF8F5] hover:bg-[#3B6B4C]"
              >
                <ShoppingBag className="h-5 w-5" /> {c.shop_cta}
              </Link>
            </div>
          </div>
        </div>,
      document.body
      )}
    </header>
  );
};

export default Header;
