import React, { useState, useRef } from 'react';
// import RobotImage from '../assets/Robot.png';
import ReCAPTCHA from "react-google-recaptcha";
// import { postAPI } from '../caller/axiosUrls';
import SyncLoader from "react-spinners/SyncLoader";
import toast from "react-hot-toast";
import { motion } from "framer-motion";
// import arrow from '../assets/arrow.png';
import sendMail from "../utils/mailUtils"
import { DotLottieReact } from '@lottiefiles/dotlottie-react';


const adminEmail1 = import.meta.env.VITE_SUPPORT_EMAIL_ADDRESS1
const adminEmail2 = import.meta.env.VITE_SUPPORT_EMAIL_ADDRESS2

const ContactUs = () => {
    const [sender, setSender] = useState(false);
    const [selectedService, setSelectedService] = useState('Please select an option');
    const [captchaValue, setCaptchaValue] = useState(null);
    const [fullName, setFullName] = useState('');
    const [email, setEmail] = useState('');
    const [phoneNumber, setPhoneNumber] = useState('');
    const [isSubmitted, setIsSubmitted] = useState(false);

    const recaptchaRef = useRef(null);

    const handleRecaptchaChange = (value) => {
        setCaptchaValue(value);
    };

    function isValidMobileNumber(number) {
        const mobileRegex = /^\+?[1-9]\d{0,2}[-\s]?\d{6,14}$/;
        return mobileRegex.test(number);
    }

    function isValidEmail(email) {
        const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
        return emailRegex.test(email);
    }

    const handleSubmit = async () => {
        if (!fullName || !email || !selectedService || !phoneNumber || selectedService === "Please select an option") {
            toast("All required fields are not filled!", {
                icon: '⚠️'
            });
            return;
        }

        if (!isValidEmail(email)) {
            toast("Please provide a valid email address!", {
                icon: '⚠️'
            });
            return;
        }

        if (!isValidMobileNumber(phoneNumber)) {
            toast("Please provide a valid phone number!", {
                icon: '⚠️'
            });
            return;
        }

        // if (!captchaValue) {
        //     // toast("Please verify the reCAPTCHA before submitting!", {
        //     //     icon: '⚠️'
        //     // });
        //     return;
        // }

        if (sender) return;
        else setSender(true);

        try {
            const emailData = {
                subject: `New Contact Form Submission - ${selectedService}`,
                to: [adminEmail1, adminEmail2],
                html: `
                    <div style="background-color:#0d1117;font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;max-width:600px;margin:0 auto;border-radius:12px;border:1px solid #1f2937;overflow:hidden;box-shadow:0 0 30px rgba(0,255,170,0.1);">
    <div style="padding:24px;background-color:#161b22;color:#e2e8f0;">
      <div style="text-align:center;">
        <h1 style="margin:0;color:#00ffaa;font-size:26px;">🔐 PentestAI</h1>
        <p style="color:#ffffff;font-size:14px;margin-top:12px;"><strong>A new premium upgrade request</strong> has been submitted via the PentestAI platform.</p>
         <p>Please review the request details below and take appropriate follow-up actions.</p>
      </div>

      <hr style="border:none;border-top:1px solid #1e293b;margin:24px 0;"/>



      <table style="width:100%;font-size:14px;border-collapse:collapse;">
        <tr>
          <td style="padding:12px;background-color:#1f2937;color:#00ffaa;font-weight:bold;width:45%;">Full Name</td>
          <td style="padding:12px;background-color:#1f2937;color:#e2e8f0;">${fullName}</td>
        </tr>
        <tr>
          <td style="padding:12px;background-color:#111827;color:#00ffaa;font-weight:bold;">Email</td>
          <td style="padding:12px;background-color:#111827;color:#e2e8f0;">${email}</td>
        </tr>
        <tr>
          <td style="padding:12px;background-color:#1f2937;color:#00ffaa;font-weight:bold;">Phone</td>
          <td style="padding:12px;background-color:#1f2937;color:#e2e8f0;">${phoneNumber}</td>
        </tr>
        <tr>
          <td style="padding:12px;background-color:#111827;color:#00ffaa;font-weight:bold;">Requested Service</td>
          <td style="padding:12px;background-color:#111827;color:#e2e8f0;">${selectedService}</td>


        </tr>
        <tr>
          <td style="padding:12px;background-color:#111827;color:#00ffaa;font-weight:bold;">Requested Plan</td>
          <td style="padding:12px;background-color:#111827;color:#e2e8f0;">Premium</td>

          
        </tr>
      </table>

      <p style="margin-top:24px;font-size:13px;color:#94a3b8;text-align:center;">
        Request received via the contact form on <strong style="color:#00ffaa;">PentestAI.com</strong>.
      </p>
    </div>

    <div style="background-color:#0f172a;padding:16px;text-align:center;border-top:1px solid #1e293b;">
      <p style="font-size:12px;color:#64748b;margin:0;">Please do not reply to this email.</p>
      <p style="font-size:12px;color:#64748b;margin:8px 0 0;">&copy; ${new Date().getFullYear()} PentestAI. All rights reserved.</p>
    </div>
  </div>
                `
            };

            await sendMail(emailData.sender, adminEmail1, emailData.subject, emailData.plainText, emailData.html);
            await sendMail(emailData.sender, adminEmail2, emailData.subject, emailData.plainText, emailData.html);


            toast.success("Request submitted successfully!");
            setFullName('');
            setEmail('');
            setPhoneNumber('');
            setSelectedService('Please select an option');
            setCaptchaValue(null);
            setIsSubmitted(true);

        } catch (error) {
            // console.error(error);
            toast.error("Failed to send request. Please try again.");
        } finally {
            setSender(false);
            if (recaptchaRef.current) {
                recaptchaRef.current.reset();
                setCaptchaValue(null);
            }
        }

    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 50 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.6, ease: "easeOut" }}
        >
            <div id="talktous" className=''>
                <h2 className="text-white text-center mx-auto my-8 rounded-lg  py-2 px-6 text-[2.5rem] font-bold">
                    Talk to us here
                </h2>
                <div id="contactus" className=" pt-[0px] lg:p-[80px] gradient-bg rounded-t-[30px] lg:rounded-t-[80px] py-10">
                    <div className="bg-white lg:px-[50px] lg:pt-[60px] rounded-t-[30px] lg:rounded-[30px] mt-[-5rem] py-10">
                        <div className="flex flex-col lg:flex-row gap-x-[60px]">
                            <div className="grow px-5 mt-10 lg:px-0 lg:mt-0 lg:max-w-[45%] flex flex-col">
                                <p className=" text-center lg:text-left md:text-[40px] font-bold"><span className="text-[#133AFF]">Contact us here</span> and we will get in touch with you instantly!</p>
                                {/* <div className='px-[10px] mt-[2rem] py-[5px] border border-[#B1B1B1] w-fit rounded-[5px]'>
                                    <ReCAPTCHA
                                        ref={recaptchaRef}

                                        sitekey={import.meta.env.VITE_RECAPTCHA_SITE_KEY}
                                        onChange={handleRecaptchaChange}

                                    />

                                </div> */}
                                <p className=' text-sm text-[#808080] font-md my-3 w-90'>Reach us at +91 9098197363 or support@onmeridian.com for any inquiries!</p>

                                {/* <img className='w-2/3 md:w-1/2 lg:w-2/3 self-center' src={RobotImage} alt="AI Robot Image" /> */}
                            </div>

                            {isSubmitted ? (
                                <div className="flex flex-col items-center justify-center text-center mt-[-2rem] lg:py-[4rem]">
                                    <div className="w-[280px] h-[280px] md:w-[400px] md:h-[400px] lg:w-[400px] lg:h-[400px]">
                                        <DotLottieReact
                                            src="https://lottie.host/75875262-de64-4838-a466-4aa9d8d16db8/cJoOkjGbWq.lottie"
                                            loop
                                            autoplay
                                        />
                                        {/* <DotLottieReact src="https://lottie.host/75875262-de64-4838-a466-4aa9d8d16db8/cJoOkjGbWq.lottie"loopautoplay/> */}

                                    </div>
                                    <p className="text-lg font-semibold mt-[-3rem] text-black">
                                        Message sent successfully!
                                        <br />
                                        We’ll reach you soon.
                                    </p>
                                </div>

                            ) : (

                                <div className="grow mb-[60px] flex flex-col items-center mt-5 md:mt-10 lg:mt-0 lg:items-start gap-y-[12px] lg:pr-[20px]">
                                    <div className='flex flex-col gap-y-[5px] w-10/12 lg:w-full'>
                                        <p className='font-medium text-[13px]'>Enter your full name</p>
                                        <input disabled={sender} type="text" placeholder='John Doe' onChange={(e) => setFullName(e.target.value)} value={fullName} className='bg-[#F5F5F5] rounded-[20px] text-[12px] md:text-[13px] input-shadow px-[25px] py-[10px] focus:outline-none' />
                                    </div>
                                    <div className='flex flex-col gap-y-[5px] w-10/12 lg:w-full'>
                                        <p className='font-medium text-[13px]'>Company email ID</p>
                                        <input disabled={sender} type="text" placeholder="example@xyz.com" onChange={(e) => setEmail(e.target.value)} value={email} className='bg-[#F5F5F5] rounded-[20px] text-[12px] md:text-[13px] input-shadow px-[25px] py-[10px] focus:outline-none' />
                                    </div>
                                    <div className='flex flex-col gap-y-[5px] w-10/12 lg:w-full'>
                                        <p className='font-medium text-[13px]'>Request for services</p>
                                        <select disabled={sender} value={selectedService} id="dropdown-contact" onChange={(e) => setSelectedService(e.target.value)} className={`${selectedService === 'Please select an option' ? 'text-[#707070]' : 'text-black'} text-[12px] md:text-[13px] !font-medium !bg-[#F5F5F5] !rounded-[20px] input-shadow !px-[25px] !py-[10px] focus:outline-none`}>
                                            <option value="Please select an option" disabled selected>Please select an option</option>
                                            <option value="PentestAI SaaS Subscription">PentestAI Premium</option>
                                            <option value="Vulnerability Assessment">Vulnerability Assessment</option>
                                            <option value="Penetration Testing">Penetration Testing</option>
                                            <option value="Endpoint Security Assessment">Endpoint Security Assessment</option>
                                            <option value="Network Security Audit">Network Security Audit</option>
                                            <option value="Cloud Security Review">Cloud Security Review</option>
                                            <option value="Web Application Security Testing">Web Application Security Testing</option>
                                            <option value="Others">Others</option>
                                        </select>
                                    </div>
                                    <div className='flex flex-col gap-y-[5px] w-10/12 lg:w-full'>
                                        <p className='font-medium text-[13px]'>Phone number</p>
                                        <input disabled={sender} type="text" placeholder='+0 00000 00000' onChange={(e) => setPhoneNumber(e.target.value)} value={phoneNumber} className='bg-[#F5F5F5] rounded-[20px] input-shadow text-[12px] md:text-[13px]  px-[25px] py-[10px] focus:outline-none' />
                                    </div>

                                    <button onClick={handleSubmit} className='custom-btn2 z-80 !min-h-[20px] !px-[55px] !self-center !mt-[20px] !text-[18px] !rounded-[85.5px] !py-[15px] !w-[240px]'>
                                        {sender ?
                                            <SyncLoader
                                                color="white"
                                                size={20}
                                            /> : "Submit"}
                                    </button>

                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </motion.div>

    )
}

export default ContactUs;