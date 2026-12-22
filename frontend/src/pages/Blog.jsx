import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { motion, useMotionValue, useReducedMotion, useSpring } from "framer-motion";
import { Clock, ArrowRight } from "lucide-react";
import { Seo } from "@/components/Seo";
import { Reveal } from "@/components/Reveal";
import { getArticles, mediaUrl } from "@/lib/api";
import { useContent } from "@/lib/content";

const SPOTLIGHT_SIZE = 360;

function FeaturedCover({ article }) {
  const reduceMotion = useReducedMotion();
  const pointerX = useMotionValue(0);
  const pointerY = useMotionValue(0);
  const x = useSpring(pointerX, { type: "spring", duration: 0.5, bounce: 0.1 });
  const y = useSpring(pointerY, { type: "spring", duration: 0.5, bounce: 0.1 });
  const bounds = useRef(null);
  const [active, setActive] = useState(false);

  useEffect(() => {
    if (reduceMotion) {
      bounds.current = null;
      setActive(false);
    }
  }, [reduceMotion]);

  const updatePointer = (event) => {
    if (!bounds.current || event.pointerType === "touch") return;
    pointerX.set(event.clientX - bounds.current.left - SPOTLIGHT_SIZE / 2);
    pointerY.set(event.clientY - bounds.current.top - SPOTLIGHT_SIZE / 2);
  };
  const handlePointerEnter = (event) => {
    if (reduceMotion || event.pointerType === "touch" || typeof window === "undefined"
      || !window.matchMedia || !window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      return;
    }
    bounds.current = event.currentTarget.getBoundingClientRect();
    setActive(true);
    updatePointer(event);
  };
  const handlePointerLeave = () => {
    bounds.current = null;
    setActive(false);
  };

  return (
    <div
      className="featured-spotlight-target relative aspect-[16/10] overflow-hidden lg:aspect-auto"
      data-testid="featured-image-target"
      onPointerEnter={handlePointerEnter}
      onPointerMove={updatePointer}
      onPointerLeave={handlePointerLeave}
    >
      <img src={mediaUrl(article.cover_image)} alt={article.title} className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" />
      <motion.div
        aria-hidden="true"
        className="featured-spotlight-layer pointer-events-none absolute left-0 top-0 h-[360px] w-[360px] rounded-full"
        style={{
          x,
          y,
          opacity: active ? 0.55 : 0,
          background: "radial-gradient(circle, rgba(135, 169, 135, 0.42) 0%, rgba(212, 163, 89, 0.2) 38%, transparent 72%)",
        }}
      />
    </div>
  );
}

export default function Blog() {
  const { data: articles = [] } = useQuery({ queryKey: ["articles"], queryFn: () => getArticles() });
  const [featured, ...rest] = articles;
  const c = useContent("resources");

  return (
    <>
      <Seo title={c.seo_title} description={c.seo_description} path="/ressources" />
      <section className="border-b border-[#E2DDD5] bg-[#F2EDE4]">
        <div className="container-app py-12 sm:py-16">
          <Reveal>
            <span className="eyebrow">{c.eyebrow}</span>
            <h1 className="mt-3 font-serif text-4xl font-bold text-[#1E3A2B] sm:text-5xl">{c.title}</h1>
            <p className="mt-4 max-w-xl text-[#626D66]">{c.intro}</p>
          </Reveal>
        </div>
      </section>

      <div className="container-app py-12">
        {featured && (
          <Reveal>
            <Link to={`/ressources/${featured.slug}`} data-testid={`article-${featured.slug}`} className="group grid overflow-hidden rounded-3xl border border-[#E2DDD5] bg-white lg:grid-cols-2">
              <FeaturedCover article={featured} />
              <div className="flex flex-col justify-center p-8 sm:p-12">
                <span className="text-xs font-semibold uppercase tracking-wider text-[#3B6B4C]">{featured.category}</span>
                <h2 className="mt-3 font-serif text-3xl font-semibold text-[#1E3A2B]">{featured.title}</h2>
                <p className="mt-4 text-[#626D66]">{featured.excerpt}</p>
                <span className="mt-6 inline-flex items-center gap-2 text-sm font-medium text-[#1E3A2B]">{c.read_more} <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" /></span>
              </div>
            </Link>
          </Reveal>
        )}

        <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {rest.map((a, i) => (
            <Reveal key={a.slug} delay={(i % 3) * 0.06}>
              <Link to={`/ressources/${a.slug}`} data-testid={`article-${a.slug}`} className="group card-soft block h-full overflow-hidden">
                <div className="aspect-[16/10] overflow-hidden">
                  <img src={mediaUrl(a.cover_image)} alt={a.title} loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" />
                </div>
                <div className="p-6">
                  <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-[#3B6B4C]">
                    <span>{a.category}</span>
                    <span className="inline-flex items-center gap-1 text-[#3B6B4C]"><Clock className="h-3 w-3" /> {a.read_time} min</span>
                  </div>
                  <h3 className="mt-2 font-serif text-lg font-semibold text-[#1E3A2B]">{a.title}</h3>
                  <p className="mt-2 text-sm text-[#626D66]">{a.excerpt}</p>
                </div>
              </Link>
            </Reveal>
          ))}
        </div>
      </div>
    </>
  );
}
