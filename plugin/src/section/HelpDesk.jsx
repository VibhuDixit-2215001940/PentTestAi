import React, { useState } from "react";
import ContactUs from "./ContactUs";

const faqs = [
  {
    question: "Can I use this tool without prior cybersecurity knowledge?",
    answer:
      "Yes. The interface guides you step by step whether you are a business owner, IT admin, or security pro.",
  },
  {
    question: "What is VAPT?",
    answer:
      "Vulnerability Assessment and Penetration Testing — identify, analyze, and resolve security weaknesses by simulating real-world attacks.",
  },
  {
    question: "Why do I need VAPT for my business?",
    answer:
      "It finds gaps before attackers do, supports compliance, and reduces breach risk.",
  },
  {
    question: "How frequently should I conduct a VAPT scan?",
    answer:
      "Quarterly is a solid baseline, plus after major releases, infrastructure changes, or incidents.",
  },
];

const HelpDesk = () => {
  const [open, setOpen] = useState(0);

  return (
    <div className="rise space-y-10">
      <div className="max-w-2xl">
        <p className="page-kicker">Support</p>
        <h1 className="page-title">Help & FAQ</h1>
        <p className="page-sub">Quick answers first. Reach out below if you still need a human.</p>
      </div>

      <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-8 items-start">
        <div className="space-y-3">
          {faqs.map((faq, idx) => {
            const isOpen = open === idx;
            return (
              <div key={faq.question} className="rounded-[20px] border border-line bg-panel overflow-hidden">
                <button
                  type="button"
                  className="w-full text-left px-5 py-4 flex items-start justify-between gap-4"
                  onClick={() => setOpen(isOpen ? -1 : idx)}
                >
                  <span className="font-semibold">{faq.question}</span>
                  <span className="text-mute text-xl leading-none">{isOpen ? "−" : "+"}</span>
                </button>
                {isOpen && (
                  <div className="px-5 pb-5 text-sm text-mute leading-relaxed border-t border-line pt-3">
                    {faq.answer}
                  </div>
                )}
              </div>
            );
          })}
        </div>

        <div className="rounded-[24px] border border-line bg-panel p-5">
          <p className="font-display font-semibold text-lg mb-3">Contact</p>
          <ContactUs />
        </div>
      </div>
    </div>
  );
};

export default HelpDesk;
