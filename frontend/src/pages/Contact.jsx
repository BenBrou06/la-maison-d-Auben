import React, { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Mail, Send, MessageCircle } from "lucide-react";
import { Seo } from "@/components/Seo";
import { Reveal } from "@/components/Reveal";
import { sendContact } from "@/lib/api";
import { useContent } from "@/lib/content";

export default function Contact() {
  const [form, setForm] = useState({ name: "", email: "", subject: "", message: "" });
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);
  const c = useContent("contact");
  const trap = useRef(null);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await sendContact({ ...form, zx_ctrl: trap.current?.value || "" });
      setSent(true);
      toast.success("Message envoyé. Merci !");
    } catch (err) {
      const detail = err?.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Une erreur est survenue. Réessayez.");
    } finally {
      setLoading(false);
    }
  };

  const field = "w-full rounded-xl border border-[#E2DDD5] bg-white px-4 py-3 text-[#2C332E] placeholder-[#626D66]/60 focus:outline-none focus:ring-2 focus:ring-[#87A987]";

  return (
    <>
      <Seo title={c.seo_title} description={c.seo_description} path="/contact" />
      <section className="container-app grid gap-10 py-14 sm:py-20 lg:grid-cols-2">
        <Reveal>
          <span className="eyebrow">{c.eyebrow}</span>
          <h1 className="mt-3 font-serif text-4xl font-bold text-[#1E3A2B] sm:text-5xl">{c.title}</h1>
          <p className="mt-5 text-[#626D66]">{c.intro}</p>
          <div className="mt-8 space-y-4">
            <a href={`mailto:${c.email}`} className="flex items-center gap-3 text-[#2C332E] hover:text-[#1E3A2B]" data-testid="contact-email-link"><span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#EAF0EC] text-[#3B6B4C]"><Mail className="h-5 w-5" /></span> {c.email}</a>
            <div className="flex items-center gap-3 text-[#2C332E]"><span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#EAF0EC] text-[#3B6B4C]"><MessageCircle className="h-5 w-5" /></span> {c.response_time}</div>
          </div>
        </Reveal>

        <Reveal delay={0.1}>
          {sent ? (
            <div className="card-soft p-8 text-center" data-testid="contact-success">
              <Send className="mx-auto h-12 w-12 text-[#3B6B4C]" />
              <h2 className="mt-5 font-serif text-2xl text-[#1E3A2B]">{c.success_title}</h2>
              <p className="mt-3 text-[#626D66]">{c.success_text}</p>
            </div>
          ) : (
            <form onSubmit={submit} className="card-soft space-y-4 p-6 sm:p-8" data-testid="contact-form">
              <div className="grid gap-4 sm:grid-cols-2">
                <input required maxLength={100} placeholder="Votre nom" aria-label="Votre nom" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className={field} data-testid="contact-name" />
                <input required maxLength={254} type="email" placeholder="Votre e-mail" aria-label="Votre e-mail" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className={field} data-testid="contact-email" />
              </div>
              <input maxLength={200} placeholder="Sujet" aria-label="Sujet" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className={field} data-testid="contact-subject" />
              <textarea required maxLength={5000} rows={5} placeholder="Votre message" aria-label="Votre message" value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} className={field} data-testid="contact-message" />
              {/* Piège anti-robot : hors écran, inerte (ni clavier, ni lecteur d'écran, ni remplissage automatique). */}
              <div aria-hidden="true" inert style={{ position: "absolute", left: "-10000px", top: "auto", width: 1, height: 1, overflow: "hidden" }}>
                <label>Ne pas remplir<input ref={trap} type="text" name="zx_ctrl" tabIndex={-1} autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other" defaultValue="" data-testid="contact-hp" /></label>
              </div>
              <button type="submit" disabled={loading} data-testid="contact-submit" className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#1E3A2B] px-6 py-3.5 font-medium text-[#FAF8F5] transition-all hover:bg-[#3B6B4C] disabled:opacity-70">
                {loading ? "Envoi…" : <>{c.submit_label} <Send className="h-4 w-4" /></>}
              </button>
              <p className="text-xs leading-relaxed text-[#626D66]" data-testid="contact-privacy-notice">
                En envoyant ce formulaire, vous demandez à La Maison d'Auben de traiter votre demande et de vous répondre à l'adresse email indiquée. Vos coordonnées seront utilisées uniquement pour gérer cet échange, et non pour vous adresser des communications commerciales. Consultez notre <Link to="/confidentialite" className="underline hover:text-[#1E3A2B]" data-testid="contact-privacy-link">politique de confidentialité</Link> pour en savoir plus sur le traitement de vos données personnelles.
              </p>
            </form>
          )}
        </Reveal>
      </section>
    </>
  );
}
