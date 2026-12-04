import React, { useEffect, useMemo, useRef, useState } from "react";
import toast from "react-hot-toast";
import { HiCheckCircle, HiChevronDown } from "react-icons/hi2";
import { postAPI } from "../caller/axiosUrls";

const SERVICES = [
  "Web Application VAPT",
  "Network Security Assessment",
  "Endpoint Security Assessment",
  "API Security Testing",
  "Security Consultation",
  "Other",
];

const EMPTY = {
  full_name: "",
  email: "",
  service: "",
  phone: "",
  message: "",
  hp_trap: "", // honeypot (do not name website/email — autofill traps real users)
};

function isValidEmail(value) {
  return /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(String(value || "").trim());
}

function isValidPhone(value) {
  const v = String(value || "").trim();
  if (!v) return true;
  return /^\+?[0-9][0-9\-\s()]{6,18}$/.test(v);
}

const ContactUs = () => {
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(null);
  const [serviceOpen, setServiceOpen] = useState(false);
  const serviceRef = useRef(null);

  const canSubmit = useMemo(() => !submitting, [submitting]);

  useEffect(() => {
    if (!serviceOpen) return undefined;
    const onPointerDown = (e) => {
      if (serviceRef.current && !serviceRef.current.contains(e.target)) {
        setServiceOpen(false);
      }
    };
    const onKey = (e) => {
      if (e.key === "Escape") setServiceOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [serviceOpen]);

  const setField = (name, value) => {
    setForm((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next[name];
        return next;
      });
    }
  };

  const validate = () => {
    const next = {};
    if (!form.full_name.trim() || form.full_name.trim().length < 2) {
      next.full_name = "Please enter your full name.";
    }
    if (!form.email.trim()) {
      next.email = "Work email is required.";
    } else if (!isValidEmail(form.email)) {
      next.email = "Enter a valid email address.";
    }
    if (!form.service) {
      next.service = "Please select a service.";
    }
    if (!isValidPhone(form.phone)) {
      next.phone = "Enter a valid phone number, or leave it blank.";
    }
    if (!form.message.trim() || form.message.trim().length < 10) {
      next.message = "Please share a short description of your enquiry (at least 10 characters).";
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!canSubmit) return;
    if (!validate()) {
      toast("Please fix the highlighted fields", { icon: "⚠️" });
      return;
    }

    setSubmitting(true);
    try {
      const response = await postAPI("/contact/submit", {
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        service: form.service,
        phone: form.phone.trim() || null,
        message: form.message.trim(),
        hp_trap: form.hp_trap,
      });

      const reference = response?.reference || null;
      const adminOk = Boolean(response?.admin_notified);
      const customerOk = Boolean(response?.customer_notified);
      setSubmitted({
        message:
          response?.message ||
          "The PentestAI team will contact you soon.",
        reference,
        adminNotified: adminOk,
        customerNotified: customerOk,
      });
      setForm(EMPTY);
      setErrors({});
      setServiceOpen(false);
      if (adminOk || customerOk) {
        toast.success("Enquiry received");
      } else if (reference) {
        toast("Enquiry saved — email delivery may be delayed", { icon: "⚠️" });
      } else {
        toast.success("Request received");
      }
    } catch (error) {
      const msg =
        error?.message ||
        "We could not submit your enquiry right now. Your details were kept — please try again.";
      toast.error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div className="py-4 text-center space-y-3">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-50 ring-1 ring-emerald-200">
          <HiCheckCircle className="h-8 w-8 text-emerald-600" />
        </div>
        <p className="font-display text-lg font-semibold text-ink">
          Your request has been received successfully!
        </p>
        <p className="text-sm text-mute leading-relaxed max-w-sm mx-auto">
          {submitted.reference
            ? submitted.message ||
              "The PentestAI team will review your enquiry and get back to you soon."
            : "Thanks — we will follow up if this was a valid enquiry."}
        </p>
        {submitted.reference && (
          <p className="text-xs font-mono text-mute">Reference · {submitted.reference}</p>
        )}
        {submitted.reference && !submitted.customerNotified && (
          <p className="text-xs text-amber-700">
            Confirmation email may be delayed. Our team still has your enquiry.
          </p>
        )}
        <button type="button" className="btn btn-ghost text-sm mt-2" onClick={() => setSubmitted(null)}>
          Send another message
        </button>
      </div>
    );
  }

  return (
    <form className="space-y-3" onSubmit={handleSubmit} noValidate>
      <div
        aria-hidden="true"
        style={{
          position: "absolute",
          left: "-10000px",
          top: "auto",
          width: 1,
          height: 1,
          overflow: "hidden",
        }}
      >
        <label>
          Company fax
          <input
            tabIndex={-1}
            autoComplete="off"
            name="hp_trap"
            value={form.hp_trap}
            onChange={(e) => setField("hp_trap", e.target.value)}
          />
        </label>
      </div>

      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">
          Full name <span className="text-red-600">*</span>
        </span>
        <input
          className={`field ${errors.full_name ? "ring-1 ring-red-300" : ""}`}
          disabled={submitting}
          value={form.full_name}
          onChange={(e) => setField("full_name", e.target.value)}
          autoComplete="name"
          required
        />
        {errors.full_name && <p className="mt-1 text-xs text-red-600">{errors.full_name}</p>}
      </label>

      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">
          Work email <span className="text-red-600">*</span>
        </span>
        <input
          type="email"
          className={`field ${errors.email ? "ring-1 ring-red-300" : ""}`}
          disabled={submitting}
          value={form.email}
          onChange={(e) => setField("email", e.target.value)}
          autoComplete="email"
          required
        />
        {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email}</p>}
      </label>

      <div className="block" ref={serviceRef}>
        <span className="text-sm font-medium mb-1.5 block" id="contact-service-label">
          Service <span className="text-red-600">*</span>
        </span>
        <div className={`contact-select ${serviceOpen ? "is-open" : ""} ${errors.service ? "has-error" : ""}`}>
          <button
            type="button"
            className="contact-select-trigger field"
            disabled={submitting}
            aria-haspopup="listbox"
            aria-expanded={serviceOpen}
            aria-labelledby="contact-service-label"
            onClick={() => !submitting && setServiceOpen((o) => !o)}
          >
            <span className={form.service ? "text-ink" : "text-mute"}>
              {form.service || "Please select an option"}
            </span>
            <HiChevronDown className={`contact-select-chevron ${serviceOpen ? "is-open" : ""}`} />
          </button>
          <div className={`contact-select-panel ${serviceOpen ? "is-open" : ""}`} role="listbox">
            {SERVICES.map((s) => {
              const selected = form.service === s;
              return (
                <button
                  key={s}
                  type="button"
                  role="option"
                  aria-selected={selected}
                  className={`contact-select-option ${selected ? "is-selected" : ""}`}
                  onClick={() => {
                    setField("service", s);
                    setServiceOpen(false);
                  }}
                >
                  {s}
                </button>
              );
            })}
          </div>
        </div>
        {errors.service && <p className="mt-1 text-xs text-red-600">{errors.service}</p>}
      </div>

      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">
          Phone <span className="text-mute font-normal">(optional)</span>
        </span>
        <input
          className={`field ${errors.phone ? "ring-1 ring-red-300" : ""}`}
          disabled={submitting}
          value={form.phone}
          onChange={(e) => setField("phone", e.target.value)}
          autoComplete="tel"
          placeholder="+91 98765 43210"
        />
        {errors.phone && <p className="mt-1 text-xs text-red-600">{errors.phone}</p>}
      </label>

      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">
          Message / enquiry details <span className="text-red-600">*</span>
        </span>
        <textarea
          className={`field min-h-[110px] resize-y ${errors.message ? "ring-1 ring-red-300" : ""}`}
          disabled={submitting}
          value={form.message}
          onChange={(e) => setField("message", e.target.value)}
          placeholder="Tell us about your target environment, timeline, and what you need assessed."
          required
        />
        {errors.message && <p className="mt-1 text-xs text-red-600">{errors.message}</p>}
      </label>

      <button
        type="submit"
        className="btn btn-ink w-full mt-2 disabled:opacity-60 disabled:cursor-not-allowed"
        disabled={!canSubmit}
      >
        {submitting ? "Sending…" : "Send message"}
      </button>
      <p className="text-[11px] text-mute text-center leading-relaxed">
        We use your details only to respond to this enquiry. You will receive a confirmation email after
        submission.
      </p>
    </form>
  );
};

export default ContactUs;
