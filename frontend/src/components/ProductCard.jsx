import React, { useLayoutEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useReducedMotion } from "framer-motion";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { Screenshot } from "@/components/Screenshot";
import { Icon } from "@/components/Icon";
import { t } from "@/lib/i18n";
import { PriceTag } from "@/components/PriceTag";
import { getProduct, mediaUrl } from "@/lib/api";
import {
  completeProductViewTransitionCommit,
  navigateWithProductViewTransition,
} from "@/lib/productViewTransition";

export const ProductCard = ({ product, category }) => {
  const coming = !product.purchasable;
  const img = product.main_image ? mediaUrl(product.main_image) : "";
  const productPath = `/boutique/${product.slug}`;
  const queryClient = useQueryClient();
  const location = useLocation();
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();
  const [loadedImage, setLoadedImage] = useState("");
  const [detailReady, setDetailReady] = useState(() => Boolean(queryClient.getQueryData(["product", product.slug])));
  const canUseViewTransition = typeof document !== "undefined"
    && typeof document.startViewTransition === "function"
    && reduceMotion !== true;
  const viewTransitionReady = canUseViewTransition && detailReady && loadedImage === img && Boolean(img);
  const sharedImageName = viewTransitionReady
    ? `product-image-${product.slug}`
    : undefined;

  useLayoutEffect(() => {
    if (location.state?.sharedProductSlug === product.slug) {
      completeProductViewTransitionCommit(product.slug, "card");
    }
  }, [location.state, product.slug]);

  const prefetchDetail = () => {
    const queryKey = ["product", product.slug];
    if (queryClient.getQueryData(queryKey)) {
      setDetailReady(true);
      return;
    }
    queryClient.prefetchQuery({
      queryKey,
      queryFn: () => getProduct(product.slug),
    }).then(() => setDetailReady(Boolean(queryClient.getQueryData(queryKey))));
  };

  const handleProductClick = (event) => {
    if (!viewTransitionReady || event.defaultPrevented || event.button !== 0 || event.detail === 0
      || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey
      || event.currentTarget.target && event.currentTarget.target !== "_self") {
      return;
    }

    event.preventDefault();
    navigateWithProductViewTransition({
      navigate,
      to: productPath,
      state: { sharedProductSlug: product.slug },
      slug: product.slug,
      destination: "detail",
    });
  };

  const productLinkProps = {
    to: productPath,
    onMouseEnter: prefetchDetail,
    onFocus: prefetchDetail,
    onClick: handleProductClick,
  };

  return (
    <Link
      {...productLinkProps}
      aria-label={`Voir la fiche de ${product.name}`}
      data-testid={`product-card-${product.slug}`}
      className="group card-soft flex flex-col overflow-hidden transition-[transform,box-shadow] duration-300 hover:-translate-y-1 hover:shadow-[0_18px_40px_-18px_rgba(30,58,43,0.28)]"
    >
      <div className="relative p-3">
        <Screenshot
          url={img}
          caption={product.name}
          icon={category?.icon || "Sparkles"}
          ratio="aspect-[16/11]"
          viewTransitionName={sharedImageName}
          onImageLoad={() => setLoadedImage(img)}
          onImageError={() => setLoadedImage("")}
        />
        <div className="absolute left-5 top-5 flex gap-2">
          {product.pricing?.active && !coming && (
            <span className="rounded-full bg-[#D4A359] px-3 py-1 text-xs font-semibold text-[#1E3A2B]" data-testid={`product-card-promo-${product.slug}`}>Promotion {product.pricing.label}</span>
          )}
          {product.badge && !coming && (
            <span className="rounded-full bg-[#1E3A2B] px-3 py-1 text-xs font-semibold text-[#FAF8F5]">{product.badge}</span>
          )}
          {coming && (
            <span className="rounded-full bg-[#D4A359] px-3 py-1 text-xs font-semibold text-[#1E3A2B]">{t("badge.coming_soon")}</span>
          )}
        </div>
      </div>
      <div className="flex flex-1 flex-col px-5 pb-6 pt-2">
        {category && (
          <span className="mb-2 inline-flex w-fit items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#3B6B4C]">
            <Icon name={category.icon} className="h-3.5 w-3.5" /> {category.name}
          </span>
        )}
        <h3 className="font-serif text-xl font-semibold text-[#1E3A2B]">{product.name}</h3>
        <p className="mt-2 flex-1 text-sm leading-relaxed text-[#626D66]">{product.short_description}</p>
        <div className="mt-5 flex items-center justify-between">
          {coming ? (
            <span className="text-sm font-medium text-[#3B6B4C]">Bientôt</span>
          ) : (
            <PriceTag product={product} size="sm" testid={`product-card-price-${product.slug}`} />
          )}
          <span
            data-testid={`product-cta-${product.slug}`}
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-medium transition-colors duration-200 hover:bg-[#1E3A2B] hover:text-[#FAF8F5] ${
              coming ? "bg-[#F2EDE4] text-[#3B6B4C]" : "bg-[#EAF0EC] text-[#1E3A2B]"
            }`}
          >
            {coming ? "En savoir plus" : t("cta.discover")} <ArrowRight className="h-4 w-4" />
          </span>
        </div>
      </div>
    </Link>
  );
};

export default ProductCard;
