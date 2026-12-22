import React, { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useReducedMotion } from "framer-motion";
import { BadgeCheck, Heart, Package, Send, Star } from "lucide-react";
import { Seo } from "@/components/Seo";
import { Reveal } from "@/components/Reveal";
import { getProducts, getReviewInvitation, submitReview } from "@/lib/api";
import { useContent, InlineText } from "@/lib/content";

const field = "review-invalid-field w-full rounded-xl border border-[#E2DDD5] bg-white px-4 py-3 text-[#2C332E] placeholder-[#626D66]/60 focus:outline-none focus:ring-2 focus:ring-[#3B6B4C]";
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const NOW = new Date();
const THIS_MONTH = `${NOW.getFullYear()}-${String(NOW.getMonth() + 1).padStart(2, "0")}`; // heure locale
const MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
const YEARS = Array.from({ length: NOW.getFullYear() - 2014 }, (_, i) => NOW.getFullYear() - i);
const small = "review-invalid-field rounded-xl border border-[#E2DDD5] bg-white px-3 py-2 text-[#2C332E] focus:outline-none focus:ring-2 focus:ring-[#3B6B4C]";

function MonthPicker({ value, onChange, inputRef, invalid, errorId }) {
  const [y, m] = value.split("-");
  const setPart = (ny, nm) => {
    let v = `${ny}-${nm}`;
    if (v > THIS_MONTH) v = THIS_MONTH;
    onChange(v);
  };
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm text-[#626D66]" role="group" aria-label="Date de votre expérience">
      <span className="basis-full sm:basis-auto">Date de votre expérience</span>
      <select ref={inputRef} value={m} onChange={(e) => setPart(y, e.target.value)} className={small} aria-label="Mois" aria-invalid={invalid || undefined} aria-describedby={errorId} data-testid="review-experience-month">
        {MONTHS.map((l, i) => <option key={l} value={String(i + 1).padStart(2, "0")}>{l}</option>)}
      </select>
      <select value={y} onChange={(e) => setPart(e.target.value, m)} className={small} aria-label="Année" data-testid="review-experience-year">
        {YEARS.map((n) => <option key={n} value={String(n)}>{n}</option>)}
      </select>
    </div>
  );
}

function StarPicker({ value, onChange }) {
  const [hover, setHover] = useState(0);
  const onKeyDown = (event, current) => {
    const buttons = [...event.currentTarget.parentElement.querySelectorAll("button[role='radio']")];
    let next;
    if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (current % buttons.length) + 1;
    else if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (current + buttons.length - 2) % buttons.length + 1;
    else return;
    event.preventDefault();
    onChange(next);
    buttons[next - 1]?.focus();
  };
  return (
    <div className="flex items-center gap-3" data-testid="review-rating">
      <div className="flex" onMouseLeave={() => setHover(0)} role="radiogroup" aria-label="Note facultative">
        {[1, 2, 3, 4, 5].map((n) => (
          <button key={n} type="button" role="radio" tabIndex={value === n || (value == null && n === 1) ? 0 : -1} aria-checked={value === n} aria-label={`${n} sur 5`} data-testid={`review-star-${n}`}
            onKeyDown={(event) => onKeyDown(event, n)}
            onMouseEnter={() => setHover(n)} onClick={() => onChange(value === n ? null : n)} className="p-1 transition-transform duration-150 hover:scale-110">
            <Star className={`h-7 w-7 ${n <= (hover || value || 0) ? "fill-[#D4A359] text-[#D4A359]" : "text-[#CBD9CE]"}`} />
          </button>
        ))}
      </div>
      {value ? <button type="button" onClick={() => onChange(null)} className="text-xs text-[#626D66] underline" data-testid="review-rating-clear">Retirer la note</button>
        : <span className="text-xs text-[#3B6B4C]">Facultatif</span>}
    </div>
  );
}

function KindChoice({ kind, setKind, c, locked, fieldRef, invalid, errorId }) {
  const opts = [["product", Package, c.product_label, c.product_text], ["brand", Heart, c.brand_label, c.brand_text]];
  const choices = opts.filter(([k]) => !locked || k === "product");
  const onKeyDown = (event) => {
    const current = choices.findIndex(([key]) => key === event.currentTarget.dataset.kind);
    let next;
    if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (current + 1) % choices.length;
    else if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (current + choices.length - 1) % choices.length;
    else return;
    event.preventDefault();
    setKind(choices[next][0]);
    event.currentTarget.parentElement.querySelectorAll("button[role='radio']")[next]?.focus();
  };
  return (
    <div ref={fieldRef} tabIndex={-1} className={`review-invalid-field grid gap-3 ${locked ? "" : "sm:grid-cols-2"}`} role="radiogroup" aria-label="Catégorie du témoignage" aria-invalid={invalid || undefined} aria-describedby={errorId}>
      {choices.map(([k, Ico, label, text], i) => (
        <button key={k} type="button" role="radio" tabIndex={kind === k || (!kind && i === 0) ? 0 : -1} aria-checked={kind === k} onKeyDown={onKeyDown} onClick={() => setKind(k)} data-kind={k} data-testid={`review-kind-${k}`}
          className={`rounded-2xl border-2 p-4 text-left transition-[border-color,background-color] duration-200 ${kind === k ? "border-[#3B6B4C] bg-[#EAF0EC]" : "border-[#E2DDD5] bg-white hover:border-[#87A987]"}`}>
          <span className="flex items-center gap-2 font-medium text-[#1E3A2B]"><Ico className="h-4 w-4 text-[#3B6B4C]" /> {label}</span>
          <span className="mt-1 block text-xs text-[#626D66]">{text}</span>
        </button>
      ))}
    </div>
  );
}

const errorText = (e) => {
  const d = e.response?.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d) && d.some((x) => x.loc?.includes("email"))) return "Adresse e-mail invalide.";
  return "Votre avis n'a pas pu être enregistré. Réessayez dans un instant ou écrivez-nous depuis la page Contact.";
};

const errorFieldFromResponse = (e) => {
  const details = e.response?.data?.detail;
  if (!Array.isArray(details)) return null;
  const locations = details.flatMap((item) => item.loc || []);
  const fields = [
    ["kind", "kind"],
    ["product_slug", "product"],
    ["name", "name"],
    ["email", "email"],
    ["experience_month", "experience"],
    ["text", "text"],
    ["consent", "consent"],
  ];
  return fields.find(([name]) => locations.includes(name))?.[1] || null;
};

export default function ReviewPage() {
  const c = useContent("avis");
  const [params] = useSearchParams();
  // Jeton gardé pour l'onglet (session) : un rechargement ne perd pas l'invitation, il n'apparaît plus dans l'adresse.
  const [token] = useState(() => {
    const t = params.get("invitation");
    if (t) sessionStorage.setItem("auben-review-invite", t);
    return t || (params.get("produit") ? "" : sessionStorage.getItem("auben-review-invite") || "");
  });
  const [kind, setKind] = useState(params.get("produit") || token ? "product" : "");
  const [form, setForm] = useState({ product_slug: params.get("produit") || "", name: "", email: "", rating: null, text: "", consent: false, experience_month: THIS_MONTH });
  const [invite, setInvite] = useState(null);
  const [inviteError, setInviteError] = useState("");
  const [error, setError] = useState("");
  const [errorField, setErrorField] = useState(null);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const started = useRef(Date.now());
  const trap = useRef(null);
  const fieldRefs = useRef({});
  const reduceMotion = useReducedMotion();
  const { data: products = [] } = useQuery({ queryKey: ["products"], queryFn: () => getProducts() });
  const shakeInvalidField = (field) => {
    const target = fieldRefs.current[field];
    if (!target || reduceMotion || typeof target.animate !== "function") return;

    const currentTransform = getComputedStyle(target).transform;
    const running = target.getAnimations?.().find((animation) => animation.id === "review-invalid-field");
    running?.cancel();
    const animation = target.animate([
      { transform: currentTransform },
      { transform: "translateX(-2.5px)", offset: 0.25 },
      { transform: "translateX(2.5px)", offset: 0.75 },
      { transform: "translateX(0)" },
    ], { duration: 220, easing: "cubic-bezier(0.23, 1, 0.32, 1)" });
    animation.id = "review-invalid-field";
  };
  const clearFieldError = (field) => {
    if (errorField === field) {
      setError("");
      setErrorField(null);
    }
  };
  const set = (k, v) => {
    setForm((f) => ({ ...f, [k]: v }));
    clearFieldError(k);
  };
  const setReviewKind = (value) => {
    setKind(value);
    clearFieldError("kind");
  };

  useEffect(() => {
    if (!token) return;
    window.history.replaceState(null, "", window.location.pathname); // le jeton ne reste pas dans la barre d'adresse
    getReviewInvitation(token).then((d) => {
      setInvite(d);
      setForm((current) => ({ ...current, product_slug: d.product_slug }));
    })
      .catch((e) => { sessionStorage.removeItem("auben-review-invite"); setInviteError(errorText(e)); });
  }, [token]);

  const useInvite = !!invite;
  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setErrorField(null);
    const reject = (message, field) => {
      setError(message);
      setErrorField(field || null);
      const target = fieldRefs.current[field];
      if (target && !target.disabled) {
        target.focus();
        shakeInvalidField(field);
      }
    };
    if (!kind) return reject("Choisissez la catégorie de votre avis.", "kind");
    if (kind === "product" && !form.product_slug) return reject("Choisissez le produit concerné.", "product");
    if (!form.name.trim()) return reject("Indiquez un nom ou un pseudonyme.", "name");
    if (!useInvite && !EMAIL.test(form.email.trim())) return reject("Adresse e-mail invalide.", "email");
    if (!/^\d{4}-\d{2}$/.test(form.experience_month) || form.experience_month > THIS_MONTH) return reject("Indiquez le mois de votre expérience (pas dans le futur).", "experience");
    if (form.text.trim().length < 10) return reject("Votre témoignage est un peu court (10 caractères minimum).", "text");
    if (!form.consent) return reject("Cochez la case autorisant la publication de votre témoignage.", "consent");
    setSending(true);
    try {
      const r = await submitReview({ ...form, kind, email: useInvite ? null : form.email.trim(), invitation: useInvite ? token : "",
        zx_ctrl: trap.current?.value || "", elapsed_ms: Date.now() - started.current });
      if (!r?.saved) throw new Error("not saved"); // confirmation affichée seulement si le serveur a enregistré l'avis
      setSent(true);
      sessionStorage.removeItem("auben-review-invite");
    } catch (err) {
      const field = errorFieldFromResponse(err);
      setErrorField(field);
      setError(errorText(err));
      const target = fieldRefs.current[field];
      if (target && !target.disabled) {
        target.focus();
        shakeInvalidField(field);
      }
    }
    setSending(false);
  };

  return (
    <>
      <Seo title={c.seo_title} description={c.seo_description} path="/donner-mon-avis" />
      <section className="container-app grid gap-10 py-14 sm:py-20 lg:grid-cols-[0.85fr_1.15fr]">
        <Reveal>
          <span className="eyebrow">{c.eyebrow}</span>
          <h1 className="mt-3 font-serif text-4xl font-bold text-[#1E3A2B] sm:text-5xl" data-testid="review-page-title">{c.title}</h1>
          <p className="mt-5 whitespace-pre-line text-[#626D66]">{c.intro}</p>
          {invite && (
            <p className="mt-6 inline-flex items-center gap-2 rounded-full bg-[#EAF0EC] px-4 py-2 text-sm font-medium text-[#3B6B4C]" data-testid="review-invite-banner">
              <BadgeCheck className="h-4 w-4" /> Votre achat : {invite.product_name}
            </p>
          )}
        </Reveal>
        <Reveal delay={0.1}>
          {sent ? (
            <div className="card-soft p-8 text-center" data-testid="review-success">
              <Send className="mx-auto h-12 w-12 text-[#3B6B4C]" />
              <h2 className="mt-5 font-serif text-2xl text-[#1E3A2B]">{c.success_title}</h2>
              <p className="mt-3 whitespace-pre-line text-[#626D66]">{c.success_text}</p>
            </div>
          ) : (
            <form onSubmit={submit} noValidate className="card-soft relative space-y-5 p-6 sm:p-8" data-testid="review-form">
              {inviteError && <p className="rounded-xl bg-[#F6ECD9] px-4 py-3 text-sm text-[#7A5520]" data-testid="review-invite-error">{inviteError}</p>}
              <KindChoice
                kind={kind}
                setKind={setReviewKind}
                c={c}
                locked={useInvite}
                fieldRef={(node) => { fieldRefs.current.kind = node; }}
                invalid={errorField === "kind"}
                errorId={errorField === "kind" ? "review-error" : undefined}
              />
              {kind === "product" && (
                <select
                  ref={(node) => { fieldRefs.current.product = node; }}
                  value={form.product_slug}
                  disabled={useInvite}
                  onChange={(e) => set("product_slug", e.target.value)}
                  className={field}
                  aria-label="Produit concerné"
                  aria-invalid={errorField === "product" || undefined}
                  aria-describedby={errorField === "product" ? "review-error" : undefined}
                  data-testid="review-product"
                >
                  <option value="">Choisissez le produit…</option>
                  {products.map((p) => <option key={p.slug} value={p.slug}>{p.name}</option>)}
                </select>
              )}
              <div className="grid gap-4 sm:grid-cols-2">
                <input
                  ref={(node) => { fieldRefs.current.name = node; }}
                  maxLength={60}
                  placeholder="Nom ou pseudonyme (affiché)"
                  aria-label="Nom ou pseudonyme"
                  value={form.name}
                  onChange={(e) => set("name", e.target.value)}
                  className={field}
                  aria-invalid={errorField === "name" || undefined}
                  aria-describedby={errorField === "name" ? "review-error" : undefined}
                  data-testid="review-name"
                />
                {useInvite
                  ? <p className="flex items-center rounded-xl border border-dashed border-[#CBD9CE] px-4 py-3 text-sm text-[#626D66]" data-testid="review-email-locked">E-mail de votre commande : {invite.email_hint}</p>
                  : <input
                    ref={(node) => { fieldRefs.current.email = node; }}
                    type="email"
                    maxLength={200}
                    placeholder="Votre e-mail (jamais affiché)"
                    aria-label="Votre e-mail"
                    value={form.email}
                    onChange={(e) => set("email", e.target.value)}
                    className={field}
                    aria-invalid={errorField === "email" || undefined}
                    aria-describedby={errorField === "email" ? "review-error" : undefined}
                    data-testid="review-email"
                  />}
              </div>
              <div className="flex flex-wrap items-center justify-between gap-4">
                <StarPicker value={form.rating} onChange={(v) => set("rating", v)} />
                <MonthPicker
                  value={form.experience_month}
                  onChange={(v) => set("experience_month", v)}
                  inputRef={(node) => { fieldRefs.current.experience = node; }}
                  invalid={errorField === "experience"}
                  errorId={errorField === "experience" ? "review-error" : undefined}
                />
              </div>
              <div>
                <textarea
                  ref={(node) => { fieldRefs.current.text = node; }}
                  maxLength={1500}
                  rows={6}
                  placeholder="Votre témoignage"
                  aria-label="Votre témoignage"
                  value={form.text}
                  onChange={(e) => set("text", e.target.value)}
                  className={field}
                  aria-invalid={errorField === "text" || undefined}
                  aria-describedby={errorField === "text" ? "review-error" : undefined}
                  data-testid="review-text"
                />
                <p className="mt-1 text-right text-xs text-[#3B6B4C]">{form.text.length} / 1500</p>
              </div>
              {/* Piège anti-robot : hors écran, inerte (ni clavier, ni lecteur d'écran, ni remplissage automatique). */}
              <div aria-hidden="true" inert style={{ position: "absolute", left: "-10000px", top: "auto", width: 1, height: 1, overflow: "hidden" }}>
                <label>Ne pas remplir<input ref={trap} type="text" name="zx_ctrl" tabIndex={-1} autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other" defaultValue="" data-testid="review-hp" /></label>
              </div>
              <label className="flex cursor-pointer items-start gap-3 text-sm text-[#2C332E]">
                <input
                  ref={(node) => { fieldRefs.current.consent = node; }}
                  type="checkbox"
                  checked={form.consent}
                  onChange={(e) => set("consent", e.target.checked)}
                  className="review-invalid-field mt-0.5 h-4 w-4 accent-[#1E3A2B]"
                  aria-invalid={errorField === "consent" || undefined}
                  aria-describedby={errorField === "consent" ? "review-error" : undefined}
                  data-testid="review-consent"
                />
                <span>{c.consent_label}</span>
              </label>
              {error && <p id="review-error" role="alert" aria-atomic="true" className="rounded-xl bg-[#F7ECEA] px-4 py-3 text-sm text-[#8A2A1F]" data-testid="review-error">{error}</p>}
              <button type="submit" disabled={sending} data-testid="review-submit" className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#1E3A2B] px-6 py-3.5 font-medium text-[#FAF8F5] transition-[background-color] duration-200 hover:bg-[#3B6B4C] disabled:opacity-70">
                {sending ? "Envoi…" : <>{c.submit_label} <Send className="h-4 w-4" /></>}
              </button>
              <p className="text-xs leading-relaxed text-[#626D66]" data-testid="review-privacy-note"><InlineText text={c.privacy_note} /></p>
            </form>
          )}
        </Reveal>
      </section>
    </>
  );
}
