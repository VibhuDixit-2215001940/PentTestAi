import React, { useState } from "react";
import ContactUs from "./ContactUs";
import { WavePanel } from "../components/SoftCardWaves";

const faqs = [
  {
    question: "Do I need to be a hoodie-wearing hacker to use PentestAI?",
    answer:
      "Nope. If you can click buttons and survive a CAPTCHA, you’re qualified. We handle the scary terminal energy — you handle the “please fix this before Friday” energy.",
  },
  {
    question: "What is VAPT, in human words?",
    answer:
      "It’s basically a controlled heist against your own systems. We find the unlocked windows before someone else does — legally, politely, and with a report instead of a ransom note.",
  },
  {
    question: "Is “Password123!” still a personality trait?",
    answer:
      "Yes, and attackers adore consistency. Strong unique passwords (and MFA) beat clever usernames every time. Your childhood pet’s name is not a security strategy.",
  },
  {
    question: "Will this catch SQL injection… or just my feelings?",
    answer:
      "Both, hopefully. Poor input validation is how “admin’ OR ‘1’=‘1” becomes a career-ending plot twist. Scans help you find those plot holes early.",
  },
  {
    question: "Why bother scanning if we “have a firewall”?",
    answer:
      "Because a firewall is a locked front door, not a sealed vault. Misconfigs, outdated apps, and that one forgotten admin panel still throw parties out back.",
  },
  {
    question: "How often should we run security scans?",
    answer:
      "Quarterly is the adulting baseline. Also after big releases, cloud changes, or whenever someone says “it worked on my machine” with suspicious confidence.",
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
        <WavePanel className="rounded-[24px]" contentClassName="divide-y divide-line/70" variant="end">
          {faqs.map((faq, idx) => {
            const isOpen = open === idx;
            return (
              <div key={faq.question}>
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
        </WavePanel>

        <WavePanel className="rounded-[24px]" variant="glow">
          <div className="p-5">
            <p className="font-display font-semibold text-lg mb-3">Contact</p>
            <ContactUs />
          </div>
        </WavePanel>
      </div>
    </div>
  );
};

export default HelpDesk;
