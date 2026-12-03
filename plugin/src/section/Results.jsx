import React, { useState, useEffect, useRef } from "react";
import { MdModeEdit } from "react-icons/md";
import { IoIosArrowBack } from "react-icons/io";
import { useNavigate, useParams } from "react-router-dom";
import { FiDownload } from "react-icons/fi";
import { FaSearch } from "react-icons/fa";
import Squares from "../components/Squares";
import { Typewriter } from "react-simple-typewriter";
import SpotlightCard from "../components/SpotlightCard";
import SeverityChart from "./SeverityChart";
import introJs from 'intro.js';
import 'intro.js/introjs.css';
import toast from "react-hot-toast";
import { getAPI } from "../caller/axiosUrls";
import html2pdf from "html2pdf.js";
import { formatDateAMPM, formatElapsedTime } from '../utils/validators';
import PentestAI from '../assets/PentestAI.png';
import { useMemo } from "react";

const SeverityModal = ({ isOpen, onClose, onSave }) => {
  const [severity, setSeverity] = useState("Please select an option");
  const [sender, setSender] = useState(false);
  const [formData, setFormData] = useState({

    sender: "",
    Severity: "Please select an option",

  });


  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  // Disable scrolling when modal is open
  useEffect(() => {
    if (isOpen) {
      document.documentElement.style.overflow = "hidden"; // Disable scrolling
    } else {
      document.documentElement.style.overflow = ""; // Enable scrolling
    }

    return () => {
      document.documentElement.style.overflow = ""; // Cleanup when unmounted
    };
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 flex items-center justify-center bg-black/80 z-50 ">
      <div className=" bg-black border-2 border-white text-black rounded-3xl shadow-xl w-[550px] p-8 h-[350px] absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2">

        {/* Squares in background */}
        <div className="absolute inset-0 z-0 p-2">
          <Squares
            speed={0.5}
            squareSize={40}
            direction='diagonal'
            borderColor='#555'
            hoverFillColor='#222'
          />
        </div>

        {/* Modal Content */}
        <div className="relative z-10 p-4">
          <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 text-green-400 font-mono">
            <Typewriter words={["Change Severity"]} typeSpeed={100} cursor cursorStyle="_" />
          </h3>

          <div className=" flex flex-col justify-center mt-8">
            <p className='block text-sm font-base text-white '>Severity</p>
            <select disabled={sender} name="Severity" onChange={handleChange} value={formData.Severity} placeholder="Encryption"
              className=' rounded-lg border text-black  text-[13px] p-[0.6rem] mt-1 w-full focus:outline-none'>
              <option value="Please select an option" disabled className="text-black">Please select an option</option>
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
              <option value="Critical">Critical</option>
            </select>
          </div>

          {/* Buttons */}
          <div className="flex justify-end mt-4">
            <div className="mx-auto flex w-full justify-center">
              <button disabled={sender} className='custom-btn_multicolor !min-h-[20px] !px-[35px] !self-center !mt-[20px] !text-[15px] !rounded-[85.5px] !py-[15px] !w-[210px]' onClick={() => onSave(severity)} >
                Save Changes
              </button>
            </div>
            <div className="mx-auto flex w-full justify-center">
              <button disabled={sender} className='custom-btn_multicolor !min-h-[20px] !px-[35px] !self-center !mt-[20px] !text-[15px] !rounded-[85.5px] !py-[15px] !w-[210px]' onClick={onClose}>
                Cancel Changes
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

const Results = () => {
  const [animation, setAnimation] = useState("animate__bounceInUp");
  const [searchQuery, setSearchQuery] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedSeverity, setSelectedSeverity] = useState("Medium");
  const [isOpen, setIsOpen] = useState(false);
  const [scansData, setScansData] = useState([]);
  const [fullData, setFullData] = useState({});

  const sectionRef = useRef(null); // Create a reference for the section

  useEffect(() => {
    if (sectionRef.current) {
      sectionRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, []);

  const handleDownload = () => {
    if (!fullData?.report) {
      toast.error("Report not available.");
      return;
    }

    const container = document.createElement("div");
    // container.innerHTML = fullData.report_html;

    const updatedHtml = fullData.report.replace(
      'src="PentestAI.svg"',
      `src="${PentestAI}"`
    );

    container.innerHTML = updatedHtml;

    // Force width to help layout and allow page breaks
    container.style.width = "200mm"; // for A4
    container.style.padding = "10mm";

    // ✅ Add a scoping class
    container.classList.add("pdf-root");

    // Apply styles to ensure proper pagination
    const style = document.createElement("style");
    style.innerHTML = `
  * {
    box-sizing: border-box;
  }
  html, body {
    margin: 0;
    padding: 0;
  }

  header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
  }

  .header h1 {
    margin: 0;
    font-size: 54px;
    color: #1e90ff;
  }

  .logo img {
    width: 150px;
    height: auto;
  }

    h1 {
    font-size: 24px;
    font-weight: bold;
    margin-top: 10mm; /* gap before subsections */
    margin-bottom: 6px;
    color: #2c3e50;
  }
  h2 {
    font-size: 20px;
    font-weight: bold;
    margin-bottom: 8px;
    margin-top: 8mm; /* gap before subsections */
    color: #34495e;
  }
  h3 {
    font-size: 18px;
    font-weight: bold;
    margin-bottom: 6px;
    color: #444;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    page-break-inside: avoid;
  }
  thead {
    display: table-header-group;
  }
  tfoot {
    display: table-footer-group;
  }
  tr {
    page-break-inside: avoid !important;
    break-inside: avoid !important;
  }
  td, th {
    word-break: break-word;
    white-space: normal;
    overflow-wrap: break-word;
    page-break-inside: avoid !important;
    padding: 6px;
    border: 1px solid #ddd;
  }
  div, p {
    page-break-inside: avoid;
  }
    p {
  orphans: 10;
  widows: 10;
  page-break-inside: avoid;
  margin-bottom: 8px;
}

 .footer-container {
 break-inside: avoid;
  page-break-inside: avoid;
  margin-top: 60px;
  padding: 10px 20px;
  font-size: 10px;
  background: #f9f9f9;
  color: #333;
  text-align: center;
  border-top: 1px solid #ccc;
}


.footer-container a {
  color: #f1c40f;
   page-break-inside: avoid;
  break-inside: avoid;
  text-decoration: none;
}

.stamp-container {
  margin-top: 5px;
}

.stamp-container img.stamp {
  width: 60px;
  height: auto;
  opacity: 0.8;
}

`;

    container.appendChild(style);

    const opt = {
      margin: [10, 3, 10, 3], // top, left, bottom, right (in mm)
      filename: `${fullData.scan_name || "report"}.pdf`,
      image: { type: "jpeg", quality: 0.98 },
      html2canvas: {
        scale: 2,
        useCORS: true,
      },
      jsPDF: {
        unit: "mm",
        format: "a4",
        orientation: "portrait",
      },
      pagebreak: { mode: ["css", "legacy"] }, // important to force page breaks
    };

    html2pdf().set(opt).from(container).save()
      .then(() => {
        // Cleanup
        document.body.removeChild(container);
      });
  };


  const handleNavigate = () => {
    setAnimation("animate__bounceOutDown");
    setTimeout(() => {
      navigate(`/panel/scan/${scanId}`); // Perform the navigation
    }, 500);
  };

  const extractedSecurityHeaderHTML = useMemo(() => {
    if (!fullData?.report) return null;

    const parser = new DOMParser();
    const doc = parser.parseFromString(fullData.report, "text/html");

    const h3 = Array.from(doc.querySelectorAll("h3")).find(
      (el) => el.textContent.trim() === "Security Headers analysis"
    );

    if (!h3) return null;

    const table = h3.nextElementSibling;
    if (!table || !table.matches("table")) return null;

    return `${h3.outerHTML}${table.outerHTML}`;
  }, [fullData?.report]);


  const navigate = useNavigate();
  const { scanId, resultId } = useParams();

  const openHtmlInNewTab = (htmlContent) => {
    const newWindow = window.open();
    if (newWindow) {
      newWindow.document.write(htmlContent); // htmlContent is the state
      newWindow.document.close();
    }
  };

  const getData = async () => {
    try {
      const response = await getAPI(`/scan_result/scanInfo/${resultId}`);
      // console.log("result is", response)
      setFullData(response);
      setScansData(response.vulnerabilities || []);

    } catch (error) {
      toast.error(error.message);
    }
  }

  useEffect(() => {
    getData();
  }, [])

  useEffect(() => {
    const hasSeenIntro_result = localStorage.getItem("hasSeenIntro_result");

    if (!hasSeenIntro_result) {
      let introStarted = false;

      const timer = setTimeout(() => {
        if (document.visibilityState === "visible") {
          introStarted = true;
          const intro = introJs();

          const step1 = document.querySelector("[data-step='1']");
          const step2 = document.querySelector("[data-step='2']");
          const step3 = document.querySelector("[data-step='3']");

          const steps = [];

          if (step1) {
            steps.push({
              element: step1,
              intro: "This is the Vulnerability Table, displaying the severity level of each vulnerability.",
              position: "left",
            });
          }

          if (step2) {
            steps.push({
              element: step2,
              intro: "This section provides details about the scan.",
              position: "right",
            });
          }

          if (step3) {
            steps.push({
              element: step3,
              intro: "Click here to download the report.",
              position: "left",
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

            intro.onbeforechange((targetElement) => {
              if (targetElement.getAttribute("data-step") === "3") {
                targetElement.scrollIntoView({ behavior: "smooth", block: "center" });
              }
            });

            intro.start();

            // ✅ Persist in localStorage instead of sessionStorage
            localStorage.setItem("hasSeenIntro_result", "true");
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



  return (
    <div ref={sectionRef} className="p-4 text-white flex flex-col">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-semibold pb-2 flex items-center justify-center"> <IoIosArrowBack size={40} className="text-white px-2 cursor-pointer " onClick={() => handleNavigate(resultId)} /> Scan #{resultId}</h2>
      </div>
      <hr className="border-gray-400 border-t-2" />
      <div className={`animate__animated ${animation}`}>

        <div className={`flex justify-center items-center gap-2 my-6 `}>
          <div className="flex items-center bg-white px-3 py-2 rounded-full w-full md:flex-1">
            <FaSearch className="text-black" />
            <input
              type="text"
              placeholder="Search Vulnerabilities"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent text-black px-2 outline-none w-full placeholder:text-black"
            />
          </div>
          <div className="relative inline-block z-50">
            {/* Button */}
            <button
              data-step="3"
              data-intro="click here to download Report"
              onClick={() => setIsOpen(!isOpen)}
              className="flex items-center font-semibold bg-white transition-transform duration-300 hover:scale-x-105 cursor-pointer text-black px-3 py-2 rounded-full"
            >
              <FiDownload className="mr-2" /> Export Report
            </button>

            {/* Dropdown Menu */}
            {isOpen && (
              <div className="absolute left-0 mt-2 w-40 p-2 rounded-md border text-black bg-white z-50"> {/* Increased z-index */}
                <button
                  onClick={handleDownload}
                  className="block transition-transform duration-300 hover:scale-x-105 hover:font-semibold w-full text-left px-2 py-2 text-sm hover:bg-gray-200 rounded-md"
                >
                  Download Report
                </button>
                <button
                  onClick={() => openHtmlInNewTab(fullData.report)}
                  className="block transition-transform duration-300 hover:scale-x-105 hover:font-semibold w-full text-left px-2 py-2 text-sm hover:bg-gray-200 rounded-md"
                >
                  Preview Report
                </button>
              </div>
            )}
          </div>
          {/* <span className="font-semibold flex justify-center items-center underline">{scansData.length} Vulnerabilities</span> */}
        </div>

        <div className="flex justify-center gap-4 ">
          <div className="w-full overflow-x-hidden ">
            <div className="bg-white p-1 shadow-lg rounded-md ">
              <div className="flex flex-col gap-[0.1rem] rounded-md divide-y divide-gray-500">
                <div className="p-4 text-black">
                  {extractedSecurityHeaderHTML ? (
                    <div
                      dangerouslySetInnerHTML={{ __html: extractedSecurityHeaderHTML }}
                      className="prose max-w-none"
                    />
                  ) : (
                    <p className="text-gray-500">
                      No Security Header Info Available
                    </p>
                  )}
                </div>
              </div>
            </div>
          </div>
          <div className="flex flex-col gap-6 z-10">
            <div data-step="2"
              data-intro="This section provides details about the scan">
              <SpotlightCard

                className="border-2 relative border-[#AFAFB7] text-[#EFEFEF] min-w-[350px] z-10"
                spotlightColor="rgba(255, 255, 255, 0.25)"
                children={
                  <div className="flex flex-col">
                    <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 text-green-400 font-mono">
                      <Typewriter words={["Scan Details"]} typeSpeed={100} cursor cursorStyle="_" />
                    </h3>
                    <div className="flex flex-col gap-y-2 mt-5">
                      <p className="flex justify-between items-center"><span className="font-semibold">Status:</span> {fullData?.is_completed ? "Completed" : "Pending"}</p>
                      <p className="flex justify-between items-center"><span className="font-semibold">Start:</span> {formatDateAMPM(fullData?.start_time)}</p>
                      <p className="flex justify-between items-center"><span className="font-semibold">End:</span> {formatDateAMPM(fullData?.end_time)}</p>
                      <p className="flex justify-between items-center"><span className="font-semibold">Elapsed:</span> {formatElapsedTime(fullData?.start_time, fullData?.end_time)}</p>
                    </div>
                  </div>
                }
              />
            </div>
            {(fullData?.scan_id?.type !== "Network Scan" || fullData?.scan_id?.type === "Endpoint Scan") && (
              <div className="w-full bg-neutral-900 rounded-2xl p-8 shadow-lg overflow-x-hidden z-10">
                <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 mb-4 text-green-400 font-mono">
                  <Typewriter
                    words={["Severity Distribution"]}
                    typeSpeed={100}
                    cursor
                    cursorStyle="_"
                  />
                </h3>

                {fullData?.vulnerability_counts ? (
                  <div className="flex justify-center">
                    <SeverityChart data={fullData.vulnerability_counts} />
                  </div>
                ) : (
                  <p className="text-gray-500 text-center">
                    No vulnerability data available
                  </p>
                )}
              </div>
            )}

          </div>
        </div>
      </div>
      <SeverityModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onSave={(newSeverity) => {
          setSelectedSeverity(newSeverity);
          setModalOpen(false);
        }}
      />
    </div >
  );
};

export default Results;
