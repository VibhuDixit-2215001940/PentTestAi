import React, { useState, useRef, useEffect } from "react";
import { motion } from "framer-motion";
import { FaPlus, FaMinus } from "react-icons/fa";
import Orb from "../components/Orb";
import ContactUs from "./ContactUs";

const faqs = [
    {
        question: "Can I use this tool without prior cybersecurity knowledge?",
        answer:
            "Yes! Our tool is designed with a beginner-friendly interface that guides users through the process step by step. Whether you're a business owner, IT admin, or a cybersecurity professional, you'll find it easy to run assessments and understand the results.",
    },
    {
        question: "What is VAPT?",
        answer:
            "VAPT stands for Vulnerability Assessment and Penetration Testing. It's a comprehensive approach to identifying, analyzing, and resolving security vulnerabilities in your applications, systems, and networks. The process simulates real-world attacks to evaluate the strength of your defenses.",
    },
    {
        question: "Why do I need VAPT for my business?",
        answer: `Cyber threats are growing rapidly, and a single vulnerability can lead to serious consequences such as data breaches, legal issues, or loss of customer trust. VAPT helps by:
        • Identifying and fixing security gaps
        • Ensuring compliance with industry regulations (ISO, SOC2, GDPR, etc.)
        • Reducing the risk of cyberattacks
        • Strengthening overall IT security posture`
      },
      {
        question: "How frequently should I conduct a VAPT scan?",
        answer: `The frequency of VAPT depends on your business type, industry requirements, and infrastructure changes. However, we recommend:
        • Quarterly scans for ongoing protection
        • After major system updates or changes
        • Before launching new products or features
        • Following security incidents or breaches`
      },
      {
        question: "What types of vulnerabilities does your tool detect?",
        answer: `Our tool scans for a wide range of security issues, including:
        • Misconfigurations
        • Outdated or vulnerable software
        • Open and exposed ports
        • Weak or default authentication mechanisms
        • Insecure HTTP headers
        • SSL/TLS issues
        • OWASP Top 10 vulnerabilities (e.g., Injection, XSS, Broken Authentication)`
      }, {
        question: "Does your tool support automated testing?",
        answer: `Absolutely. Our tool offers full automation for scanning, analyzing, and reporting. You can:
        • Schedule regular scans
        • Run assessments with a single click
        • Receive detailed reports with remediation guidance
      
      No manual effort required.`
      },
      {
        question: "What makes your VAPT tool different?",
        answer: `We combine a powerful scanning engine with a clean, intuitive GUI designed for all users. Key benefits include:
        • One-click vulnerability scans
        • Structured and exportable PDF reports
        • Compliance-ready checks for ISO, SOC2, and GDPR
        • Cross-platform compatibility (Windows/Linux)
        • Integration-ready with your internal systems`
      },

      {
        question: "Will using the tool impact my system performance or availability?",
        answer:
            "No. Our tool performs safe, non-destructive testing. However, certain advanced scans (like brute-force or port probing) may generate increased network traffic. You can always choose between stealthy and aggressive scanning modes based on your environment.",
    },
      

      
];

function HelpDesk() {
    const [openIndex, setOpenIndex] = useState(null);
    const sectionRef = useRef(null); // Create a reference for the section
        
          useEffect(() => {
            if (sectionRef.current) {
              sectionRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
            }
          }, []);

    const toggleFAQ = (index) => {
        setOpenIndex(openIndex === index ? null : index);
    };

    return (
        <div className="">
            <div className="relative z-10 mt-6">
            <ContactUs/>

            </div>
        <div  className="relative flex flex-col items-center justify-center min-h-screen animate__animated animate__bounceInUp">
            {/* Orb Positioned in the Background */}
            <div className="absolute inset-0 flex justify-center items-center z-0">
                <Orb hoverIntensity={0.5} rotateOnHover={true} hue={0} forceHoverState={false} />
            </div>

            {/* FAQ Content */}
            <div className="relative z-10 w-full max-w-3xl mt-[-4rem] ">
                <h2 className="text-white text-center mx-auto my-8 rounded-lg  py-2 px-6 text-[2.5rem] font-bold">
                    Frequently Asked Questions
                </h2>

                <div className="w-full">
                    {faqs.map((faq, index) => (
                        <div
                            key={index}
                            className="mb-4 bg-neutral-900 text-white p-4 rounded-xl shadow-lg"
                        >
                            <button
                                className="flex justify-between w-full text-lg font-medium"
                                onClick={() => toggleFAQ(index)}
                            >
                                {faq.question}
                                {openIndex === index ? (
                                    <FaMinus className="text-gray-300" />
                                ) : (
                                    <FaPlus className="text-gray-300" />
                                )}
                            </button>
                            <motion.div
                                initial={false}
                                animate={{
                                    height: openIndex === index ? "auto" : 0,
                                    opacity: openIndex === index ? 1 : 0,
                                }}
                                className="overflow-hidden"
                            >
                                <p className="mt-2 text-gray-300">{faq.answer}</p>
                            </motion.div>
                        </div>
                    ))}
                </div>
            </div>
            
        </div>
        
        </div>
    );
}

export default HelpDesk;
