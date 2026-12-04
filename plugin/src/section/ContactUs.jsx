import React, { useState } from "react";
import toast from "react-hot-toast";
import sendMail from "../utils/mailUtils";

const adminEmail1 = import.meta.env.VITE_SUPPORT_EMAIL_ADDRESS1;
const adminEmail2 = import.meta.env.VITE_SUPPORT_EMAIL_ADDRESS2;

const ContactUs = () => {
  const [sender, setSender] = useState(false);
  const [selectedService, setSelectedService] = useState("Please select an option");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [isSubmitted, setIsSubmitted] = useState(false);

  function isValidMobileNumber(number) {
    return /^\+?[1-9]\d{0,2}[-\s]?\d{6,14}$/.test(number);
  }

  function isValidEmail(value) {
    return /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(value);
  }

  const handleSubmit = async () => {
    if (!fullName || !email || !phoneNumber || selectedService === "Please select an option") {
      toast("Fill all required fields", { icon: "⚠️" });
      return;
    }
    if (!isValidEmail(email)) {
      toast("Valid email required", { icon: "⚠️" });
      return;
    }
    if (!isValidMobileNumber(phoneNumber)) {
      toast("Valid phone required", { icon: "⚠️" });
      return;
    }

    setSender(true);
    try {
      const plainText = `Name: ${fullName}\nEmail: ${email}\nPhone: ${phoneNumber}\nService: ${selectedService}`;
      const html = `
        <div style="font-family:sans-serif;padding:16px">
          <h2>PentestAI contact request</h2>
          <p><strong>Name:</strong> ${fullName}</p>
          <p><strong>Email:</strong> ${email}</p>
          <p><strong>Phone:</strong> ${phoneNumber}</p>
          <p><strong>Service:</strong> ${selectedService}</p>
        </div>`;
      const subject = `PentestAI contact · ${selectedService}`;
      const from = "DoNotReply@onmeridian.com";
      if (adminEmail1) await sendMail(from, adminEmail1, subject, plainText, html);
      if (adminEmail2) await sendMail(from, adminEmail2, subject, plainText, html);
      toast.success("Request submitted successfully!");
      setFullName("");
      setEmail("");
      setPhoneNumber("");
      setSelectedService("Please select an option");
      setIsSubmitted(true);
    } catch {
      toast.error("Failed to send request. Please try again.");
    } finally {
      setSender(false);
    }
  };

  if (isSubmitted) {
    return (
      <div className="py-8 text-center">
        <p className="font-display text-lg font-semibold">Message sent</p>
        <p className="mt-2 text-sm text-mute">We’ll get back to you soon.</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">Full name</span>
        <input className="field" disabled={sender} value={fullName} onChange={(e) => setFullName(e.target.value)} />
      </label>
      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">Work email</span>
        <input className="field" disabled={sender} value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">Service</span>
        <select
          className="field"
          disabled={sender}
          value={selectedService}
          onChange={(e) => setSelectedService(e.target.value)}
        >
          <option value="Please select an option" disabled>
            Please select an option
          </option>
          <option value="PentestAI SaaS Subscription">PentestAI Premium</option>
          <option value="Vulnerability Assessment">Vulnerability Assessment</option>
          <option value="Penetration Testing">Penetration Testing</option>
          <option value="Endpoint Security Assessment">Endpoint Security Assessment</option>
          <option value="Network Security Audit">Network Security Audit</option>
          <option value="Cloud Security Review">Cloud Security Review</option>
          <option value="Web Application Security Testing">Web Application Security Testing</option>
          <option value="Others">Others</option>
        </select>
      </label>
      <label className="block">
        <span className="text-sm font-medium mb-1.5 block">Phone</span>
        <input className="field" disabled={sender} value={phoneNumber} onChange={(e) => setPhoneNumber(e.target.value)} />
      </label>
      <button className="btn btn-ink w-full mt-2" disabled={sender} onClick={handleSubmit}>
        {sender ? "Sending…" : "Send message"}
      </button>
    </div>
  );
};

export default ContactUs;
