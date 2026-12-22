import React, { useEffect, useRef, useState } from "react";
import { useReducedMotion } from "framer-motion";
import { Send, Check } from "lucide-react";
import { toast } from "sonner";
import { subscribeNewsletter } from "@/lib/api";
import { Link } from "react-router-dom";
import { t } from "@/lib/i18n";

export const Newsletter = ({ title, text, compact = false }) => {
  const [email, setEmail] = useState("");
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [done, setDone] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const submittingRef = useRef(false);
  const confirmationTimerRef = useRef(null);
  const reduceMotion = useReducedMotion();

  useEffect(() => () => window.clearTimeout(confirmationTimerRef.current), []);

  const submit = async (e) => {
    e.preventDefault();
    if (submittingRef.current) return;
    if (!consent) {
      toast.error("Merci de cocher le consentement.");
      return;
    }
    submittingRef.current = true;
    setLoading(true);
    let confirmationScheduled = false;
    try {
      const res = await subscribeNewsletter({ email, consent });
      if (!["ok", "already"].includes(res?.status)) {
        throw new Error("Réponse de confirmation inattendue.");
      }
      const message = res.message || (res.status === "already"
        ? "Vous êtes déjà inscrit·e. Merci !"
        : "Merci ! Vous êtes bien inscrit·e.");
      setSuccessMessage(message);
      setConfirmed(true);
      confirmationScheduled = true;
      const finishConfirmation = () => {
        setDone(true);
        toast.success(message);
        submittingRef.current = false;
        setLoading(false);
      };
      if (reduceMotion) finishConfirmation();
      else confirmationTimerRef.current = window.setTimeout(finishConfirmation, 180);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Une erreur est survenue.");
    } finally {
      if (!confirmationScheduled) {
        submittingRef.current = false;
        setLoading(false);
      }
    }
  };
  const heading = typeof title === "string" && title.trim() ? title : t("newsletter.title");

  return (
    <div className={compact ? "" : "relative overflow-hidden rounded-3xl bg-[#1E3A2B] p-8 sm:p-12 grain"}>
      {!compact && (
        <div className="relative z-10 mx-auto max-w-2xl text-center">
          <h2 className="font-serif text-2xl font-semibold text-[#FAF8F5] sm:text-3xl lg:text-4xl">
            {heading}
          </h2>
          <p className="mx-auto mt-4 max-w-xl text-[#B9C9BE]">{text}</p>
        </div>
      )}
      {done ? (
        <div role="status" aria-live="polite" aria-atomic="true" className={`relative z-10 mx-auto mt-7 flex max-w-md items-center justify-center gap-2 rounded-xl bg-[#EAF0EC] px-5 py-4 text-[#1E3A2B] ${compact ? "" : ""}`} data-testid="newsletter-success">
          <Check className="h-5 w-5" /> <span className="font-medium">{successMessage}</span>
        </div>
      ) : (
        <form onSubmit={submit} className={`relative z-10 mx-auto mt-7 ${compact ? "" : "max-w-md"}`} data-testid="newsletter-form">
          <div className="flex flex-col gap-3 sm:flex-row">
            <label htmlFor={compact ? "newsletter-email-compact" : "newsletter-email"} className="sr-only">Adresse e-mail</label>
            <input
              id={compact ? "newsletter-email-compact" : "newsletter-email"}
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={t("newsletter.placeholder")}
              data-testid="newsletter-email-input"
              className="w-full rounded-xl border border-[#E2DDD5] bg-white px-4 py-3.5 text-[#2C332E] placeholder-[#626D66]/60 focus:outline-none focus:ring-2 focus:ring-[#3B6B4C]"
            />
            <button
              type="submit"
              disabled={loading}
              data-testid="newsletter-submit-btn"
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#D4A359] px-6 py-3.5 font-medium text-[#1E3A2B] transition-[filter,transform] duration-200 hover:brightness-105 active:scale-[0.98] disabled:opacity-60"
            >
              {loading && !confirmed ? "…" : (
                <>
                  {t("newsletter.cta")}
                  <span className="relative inline-flex h-4 w-4 items-center justify-center" aria-hidden="true">
                    <Send className={`newsletter-icon-transition absolute h-4 w-4 ${confirmed ? "scale-75 opacity-0" : "scale-100 opacity-100"}`} data-testid="newsletter-send-icon" />
                    <Check className={`newsletter-icon-transition absolute h-4 w-4 ${confirmed ? "scale-100 opacity-100" : "scale-75 opacity-0"}`} data-testid="newsletter-confirm-icon" />
                  </span>
                </>
              )}
            </button>
          </div>
          <label className={`mt-3 flex items-start gap-2 text-xs ${compact ? "text-[#626D66]" : "text-[#B9C9BE]"}`}>
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              data-testid="newsletter-consent-checkbox"
              className="mt-0.5 h-4 w-4 rounded border-[#87A987] accent-[#3B6B4C]"
            />
            <span>
              J'accepte de recevoir la newsletter et j'ai lu la{" "}
              <Link to="/confidentialite" className="underline">politique de confidentialité</Link>.
              Désinscription possible à tout moment.
            </span>
          </label>
        </form>
      )}
    </div>
  );
};

export default Newsletter;
