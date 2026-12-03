import React, { useState , useEffect} from "react";
import toast from "react-hot-toast";
import {  useNavigate } from "react-router-dom";
import { isValidUrl } from '../utils/validators';
import { postAPI } from '../caller/axiosUrls';
import introJs from 'intro.js';
import 'intro.js/introjs.css';


const WebApplication = () => {
  const [formData, setFormData] = useState({
    scanName: "",
    description: "",
    target: "",
  });

  const [animation, setAnimation] = useState("animate__bounceInUp"); // Default animation
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const hasSeenweb_application = localStorage.getItem("hasSeenweb_application");
  
    if (!hasSeenweb_application) {
      let introStarted = false;
  
      const timer = setTimeout(() => {
        if (document.visibilityState === "visible") {
          introStarted = true;
  
          const intro = introJs();
  
          // Select elements
          const step1 = document.querySelector("[data-step='1']");
          const step2 = document.querySelector("[data-step='2']");
          const steps = [];
  
          if (step1) {
            steps.push({
              element: step1,
              intro: "Enter the details about the new scan here.",
              position: "right",
            });
          }
  
          if (step2) {
            steps.push({
              element: step2,
              intro: "After filling the entries, click here to create scan.",
              position: "right",
            });
          }
  
          if (steps.length > 0) {
            intro.setOptions({
              steps,
              showProgress: true,
              showBullets: false,
              disableInteraction: true,
              scrollToElement: true,
              scrollPadding: 50,
            });
  
            intro.start();
            localStorage.setItem("hasSeenweb_application", "true");
          } else {
            console.error("One or more Intro.js elements not found!");
          }
        }
      }, 1000);
  
      const handleTabChange = () => {
        if (!introStarted) {
          clearTimeout(timer);
        }
      };
  
      document.addEventListener("visibilitychange", handleTabChange);
  
      return () => {
        clearTimeout(timer);
        document.removeEventListener("visibilitychange", handleTabChange);
      };
    }
  }, []);

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleCancel = () => {
    setAnimation("animate__bounceOutDown"); // Apply bounce-out animation
    setTimeout(() => {
      navigate("/panel/newscan"); // Navigate after animation completes
    }, 500);
  };

  

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.scanName || !formData.target) {
      toast("Scan Name and Target are required!", {
        icon: "⚠️",
      });
      return;
    }

    if (!isValidUrl(formData.target)) {
      toast("Target URL is not valid!", {
        icon: "⚠️",
      });
      return;
    }

    setLoading(true);
    try {
      const response = await postAPI("/scans/", {
        scan_name: formData.scanName,
        description: formData.description,
        target: formData.target,
        type: "Web Application"
      });
      toast.success(response.message);
      navigate(`/panel/scan/${response.new_scan_id}`)
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
<div className={`overflow-hidden h-full w-full flex justify-center items-center text-white `}>
<div className={`relative z-10 w-[80%] animate__animated ${animation}`}>
        <h2 className="text-center w-[50%] mx-auto rounded-lg bg-neutral-900 py-2 px-6 text-3xl font-semibold">
          Web Application Scan
        </h2>

        <form onSubmit={handleSubmit} className="space-y-2 text-black my-6">
          {/* Scan Name */}
          <div data-step="1" data-intro="These are important scan options. Click to continue.">

          <div>
            <p className="block text-sm font-medium text-white">Scan Name</p>
            <input
              type="text"
              name="scanName"
              value={formData.scanName}
              disabled={loading}
              onChange={handleChange}
              placeholder="Enter Scan Name"
              className="w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-gray-700"
            />
          </div>

          {/* Description */}
          <div>
            <p className="block text-sm font-medium text-white">Description</p>
            <textarea
              name="description"
              value={formData.description}
              onChange={handleChange}
              disabled={loading}
              placeholder="Scan description"
              className="w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-gray-700"
              rows="3"
            />
          </div>

          {/* Target */}
          <div>
            <p className="block text-sm font-medium text-white">Target</p>
            <input
              type="text"
              name="target"
              disabled={loading}
              value={formData.target}
              onChange={handleChange}
              placeholder="https://PentestAI.com/"
              className="w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-gray-700"
            />
          </div>
        </div>
          {/* Start Scan Button */}
          <div className="mx-auto flex w-full gap-5 justify-center">
          <button
              type="button"
              onClick={handleCancel}
              className="custom-btn_multicolor !min-h-[20px] !px-[35px] !self-center !mt-[20px] !text-[15px] !rounded-[85.5px] !py-[15px] !w-[210px]"
            >
              Go Back
            </button>
            <button
              data-step="2" data-intro="After filling the entries, click here to start scan"
              type="submit"
              disabled={loading}
              className="custom-btn_multicolor disabled:opacity-50 !min-h-[20px] !px-[35px] !self-center !mt-[20px] !text-[15px] !rounded-[85.5px] !py-[15px] !w-[210px]"
            >
              {loading ? "Starting..." : "Create Scan"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default WebApplication;
