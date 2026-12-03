import { useRef, useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import SpotlightCard from "../components/SpotlightCard";
import { Typewriter } from "react-simple-typewriter";
import toast from 'react-hot-toast';
import { DotLottieReact } from '@lottiefiles/dotlottie-react';
import Squares from '../components/Squares';
import { IoIosArrowBack } from "react-icons/io";
import { BsThreeDots } from "react-icons/bs";
import { getAPI, postAPI } from '../caller/axiosUrls';
import { FaSearch, FaPlus, FaCalendarAlt, FaStop } from "react-icons/fa";
import { formatDateAMPM } from '../utils/validators';
import introJs from 'intro.js';
import Loader from '../components/Loader';
import 'intro.js/introjs.css';

const jokes = [
  "Life’s a bug. Patch it or crash with style.",
  "I don’t need therapy—I just need sudo access.",
  "Hack the planet... but ethically.",
  "404: Motivation Not Found.",
  "I came. I saw. I escalated privileges.",
  "I make firewalls cry for mercy.",
  "Ports fear me. Logs remember me.",
  "rm -rf your excuses.",
  "I’m not lazy, I’m just running low on bandwidth.",
  "Coffee is just sudo for the brain.",
  "Why did the computer catch a cold? Because it left its Windows open.",
  "Why don’t hackers get invited to parties? Because they always drop the connection.",
  "Why did the port go to therapy? It couldn’t handle the traffic.",
  "What’s a hacker’s favorite type of music? Phish.",
  "Why was the firewall bad at relationships? It kept blocking all the connections.",
  "Why do pentesters love dark mode? Because light attracts bugs.",
  "My scanner said it’s almost done... '80% complete, like your life decisions.'",
  "Why do developers prefer iOS over Android? Because Android has too many issues to debug — just like their last ex.",
  "How many hackers does it take to change a light bulb? None. They just exploit the darkness.",
  "Why don’t sysadmins play hide and seek? Because good luck hiding when they can ping your IP.",
  "Told my scanner a joke... It flagged it as a false positive.",
  "Why did the hacker break up with the Wi-Fi? No strong signal.",
  "Are you port 80? Because you’re wide open and easy to talk to.",
  "What’s a pentester’s favorite sport? Capture the Flag, obviously.",
  "Why did the vulnerability cross the road? To get patched on the other side.",
  "Why are most exploits socially awkward? Because they’re too dependent on interaction.",
  "You know you're a hacker when... You read CVEs like bedtime stories.",
  "What's a hacker's favorite pickup line? 'You must be an open port, because I feel a connection.'",
  "Why did the SQL query go to the gym? To improve its joins.",
  "Why was the server in a bad mood? Too many requests. Not enough coffee.",
  "Why did the packet break up with the router? It just couldn't handle the route.",
  "Why don't hackers use elevators? Because they prefer privilege escalation.",
  "Ctrl + Alt + Destroy.",
  "I don’t do push-ups. I do system uplinks.",
  "Keep calm and sniff packets.",
  "My life is in dark mode.",
  "If hacking is wrong, I don’t wanna be patched.",
  "I don’t hack for fame—I hack for root.",
  "Ping me if you dare.",
  "VPN on. Emotions off.",
  "Cybersecurity: Because someone clicked the wrong link.",
  "Fear no bug, only runtime errors."
]

const Scaninfo = () => {
  // Initialize state from session storage to persist across refreshes
  const { scanId } = useParams();
  const navigate = useNavigate();

  // Initialize state from session storage only if it matches current scan
  const [isScanning, setIsScanning] = useState(() => {
    const activeId = sessionStorage.getItem('active_scan_id');
    return activeId === scanId ? activeId : false;
  });

  // Update state when scanId changes (navigation)
  useEffect(() => {
    const activeId = sessionStorage.getItem('active_scan_id');
    setIsScanning(activeId === scanId ? activeId : false);
  }, [scanId]);

  const [scanStartTime, setScanStartTime] = useState(sessionStorage.getItem('active_scan_start_time') || new Date().toISOString());
  const [showSquares, setShowSquares] = useState(false);
  const [activeTab, setActiveTab] = useState(1);
  const [searchQuery, setSearchQuery] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [animation, setAnimation] = useState("animate__bounceInUp");
  const [scanData, setScanData] = useState({});
  const [scanHistory, setScanHistory] = useState([]);
  const [sender, setSender] = useState(true);
  const [selectedJoke, setSelectedJoke] = useState('');
  const [fetchingScanHistory, setFetchingScanHistory] = useState(false);
  const [agentStatus, setAgentStatus] = useState({ is_online: false, agent_name: null });

  const sectionRef = useRef(null); // Create a reference for the section

  useEffect(() => {
    if (sectionRef.current) {
      sectionRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, []);

  const handleTabChange = (tab) => {
    if (tab !== activeTab) {
      setAnimation("animate__bounceOutDown");

      setTimeout(() => {
        setActiveTab(tab);
        setAnimation("animate__bounceInUp");
      }, 500);
    }
  };
  const handleNavigate = (reportId) => {
    setAnimation("animate__bounceOutDown");

    setTimeout(() => {
      navigate(`/panel/scan/${scanId}/report/${reportId}`);
      window.scrollTo(0, 0); // Scroll to top after navigation
    }, 500);
  };

  if (!scanId) return <p className="text-white text-center">Scan not found.</p>;

  useEffect(() => {
    if (isScanning) {
      const timer = setTimeout(() => {
        setShowSquares(true);
      }, 1000);

      return () => clearTimeout(timer);
    } else setShowSquares(false);
  }, [isScanning])

  useEffect(() => {
    const hasSeenIntro_scaninfo = localStorage.getItem("hasSeenIntro_scaninfo");

    if (!hasSeenIntro_scaninfo) {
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
              intro: "Click here to Start Scan",
              position: "right",
            });
          }

          if (step2) {
            steps.push({
              element: step2,
              intro: "This section is displaying previous scans of the selected scan type.",
              position: "right",

            });
          }

          if (step3) {
            steps.push({
              element: step3,
              intro: "Click here to view the scan report.",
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

            // ✅ Use localStorage instead of sessionStorage
            localStorage.setItem("hasSeenIntro_scaninfo", "true");
          } else {
            console.error("Intro.js: One or more step elements not found!");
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


  useEffect(() => {
    if (isScanning) {
      const intervalJokes = setInterval(() => {
        setSelectedJoke(jokes[Math.floor(Math.random() * jokes.length)]);
      }, 20000);

      // Backfill start time to storage if missing (prevents resetting on refresh)
      if (!sessionStorage.getItem('active_scan_start_time')) {
        sessionStorage.setItem('active_scan_start_time', scanStartTime);
      }

      return () => clearInterval(intervalJokes);
    }
  }, [isScanning, scanStartTime])


  useEffect(() => {
    let statusInterval;
    const checkStatus = async () => {
      // Only check agent status if it's a Network Scan or Endpoint Scan
      if (scanData.type !== "Network Scan" && scanData.type !== "Endpoint Scan") return;
      try {
        const res = await getAPI('/agent/online-status');
        setAgentStatus(res);
      } catch (e) {
        console.error("Failed to check agent status:", e);
      }
    };

    if (scanData.type === "Network Scan" || scanData.type === "Endpoint Scan") {
      checkStatus();
      statusInterval = setInterval(checkStatus, 10000);
    }
    return () => {
      if (statusInterval) clearInterval(statusInterval);
    };
  }, [scanData.type]);

  useEffect(() => {
    let interval;
    let heartbeatInterval;

    if (isScanning) {
      interval = setInterval(() => {
        pollScan();
      }, 2000);

      heartbeatInterval = setInterval(async () => {
        try {
          await postAPI(`/scan_result/heartbeat/${isScanning}`);
        } catch (error) {
          console.error("Heartbeat failed:", error);
        }
      }, 10000); // 10 seconds
    }
    return () => {
      clearInterval(interval);
      clearInterval(heartbeatInterval);
    }
  }, [isScanning]);


  const getScanData = async () => {
    setSender(true);

    try {
      const response = await getAPI(`/scans/${scanId}`);
      setScanData(response);
      // Only update from backend if we aren't already tracking a local/session scan
      // OR if the backend explicitly reports a running scan
      if (response.runningScan) {
        setIsScanning(response.runningScan);
        sessionStorage.setItem('active_scan_id', response.runningScan);
        // If we recover a scan but don't have a start time, maybe default to now or keep existing?
        if (!sessionStorage.getItem('active_scan_start_time')) {
          const now = new Date().toISOString();
          setScanStartTime(now);
          sessionStorage.setItem('active_scan_start_time', now);
        }
      }
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  }

  const getScanHistory = async () => {
    setFetchingScanHistory(true);

    try {
      const response = await getAPI(`/scan_result/scan/${scanId}`);
      setScanHistory(response.results);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setFetchingScanHistory(false);
    }
  }

  const startScan = async () => {
    if (isScanning) return;

    // Check if it's explicitly a network scan or endpoint scan type
    if (scanData.type === "Network Scan" || scanData.type === "Endpoint Scan") {
      if (!agentStatus.is_online) {
        toast.error("Cannot start scan: Agent is currently offline. Please run the Astra Agent first.");
        return;
      }

      const toastId = toast.loading("Assigning Task to Astra Agent...");
      try {
        // 1. Create task via auto-assignment route
        const response = await postAPI('/agent/assign-task', {
          scan_id: scanId,
          target: scanData.target || "",
          scan_type: scanData.type === "Endpoint Scan" ? "endpoint_scan" : "network_scan"
        });

        const newRefId = response.ref_id;
        toast.success(`Task assigned to agent: ${response.agent_name || "Online Agent"}`, { id: toastId });

        // PERSIST STATE
        const startTime = new Date().toISOString();
        const activeId = response.result_id || newRefId; // Use result_id as primary if available
        setIsScanning(activeId);
        setScanStartTime(startTime);
        sessionStorage.setItem('active_scan_id', activeId);
        sessionStorage.setItem('active_scan_start_time', startTime);
        sessionStorage.setItem('active_scan_ref_id', newRefId);

      } catch (err) {
        const token = localStorage.getItem("access_token");
        const downloadUrl = `${import.meta.env.VITE_BACKEND || "http://localhost:5032"}/api/agent/download?token=${token}`;
        toast.error(
          (t) => (
            <span>
              No online agents found!
              <a
                href={downloadUrl}
                target="_blank"
                rel="noreferrer"
                style={{ marginLeft: "10px", color: "#482AA1", fontWeight: "bold", textDecoration: "underline" }}
              >
                AstraAgent.exe
              </a>
            </span>
          ),
          { id: toastId, duration: 6000 }
        );
      }
      return;
    }

    try {
      const response = await postAPI('/scan_result/', { scan_id: scanId });
      setIsScanning(response.reference_id);
      const startTime = new Date().toISOString();
      setScanStartTime(startTime);
      sessionStorage.setItem('active_scan_id', response.reference_id);
      sessionStorage.setItem('active_scan_start_time', startTime);
      toast.success(response.message);
      getScanHistory();
    } catch (error) {
      toast.error(error.message);
    }
  }

  const cancelScan = async () => {
    if (!isScanning) return;
    try {
      await postAPI(`/scan_result/cancel/${isScanning}?scan_id=${scanId}`);
      toast.success("Scan cancelled.");
    } catch (error) {
      console.error("Failed to cancel scan:", error);
      toast.error("Scan not found or already stopped. Resetting UI.");
    } finally {
      setIsScanning(false);
      sessionStorage.removeItem('active_scan_id');
      sessionStorage.removeItem('active_scan_start_time');
      getScanHistory();
    }
  }

  const pollScan = async () => {
    try {
      const response = await getAPI(`/scan_result/track/${isScanning}`);

      // If result is completed, grab the history and reset UI
      if (response.is_completed || response.has_error) {

        setIsScanning(false);
        sessionStorage.removeItem('active_scan_id');
        sessionStorage.removeItem('active_scan_start_time');
        getScanHistory();
      }
    } catch (error) {
      // Ignore 404 "not found" errors as they mean the agent hasn't reported back yet
      if (error.message?.toLowerCase().includes("not found") || error.response?.status === 404) return;
      toast.error(error.message);
    }
  }

  useEffect(() => {
    getScanData();
    getScanHistory();
    setSelectedJoke(jokes[Math.floor(Math.random() * jokes.length)]);
  }, [])

  // Filter scans based on search input
  const filteredScans = scanHistory.filter(scan =>
    scan._id.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Inject "Pending" item if scanning and no *active* pending item exists in history
  const displayScans = [...filteredScans];
  if (isScanning) {
    const hasPending = displayScans.find(s => (s._id === isScanning || s.reference_id === isScanning) && !s.is_completed && !s.is_failed);

    if (!hasPending) {
      displayScans.unshift({
        _id: isScanning,
        display_id: isScanning, // Show the Result/Task ID consistently
        created_at: scanStartTime, // Use constant start time
        is_completed: false,
        has_error: false,
        is_failed: false,
        status: (scanData.type === "Network Scan" || scanData.type === "Endpoint Scan") ? "Pending (Agent Running)" : "Pending (Scanning...)"
      });
    }
  }


  return (
    <>
      {sender ? <Loader /> :
        <div className={`p-6 text-white flex flex-col `}>
          <div ref={sectionRef} className="flex justify-between items-center">
            <h2 className="text-3xl font-semibold pb-2 flex items-center justify-center">
              <IoIosArrowBack size={40} className="text-white px-2 cursor-pointer " onClick={() => navigate("/panel/allscan")} />
              Scan # {scanData.scan_name}
            </h2>
            {(scanData.type === "Network Scan" || scanData.type === "Endpoint Scan") && (
              <div className="flex items-center gap-3">
                <div className={`flex items-center gap-2 px-3 py-1 rounded-full border ${agentStatus.is_online ? "border-green-500 bg-green-500/10 text-green-400" : "border-red-500 bg-red-500/10 text-red-400"}`}>
                  <div className={`w-2 h-2 rounded-full ${agentStatus.is_online ? "bg-green-500 animate-pulse" : "bg-red-500"}`} />
                  <span className="text-sm font-medium">Agent: {agentStatus.is_online ? (agentStatus.agent_name || "Online") : "Offline"} {agentStatus.is_online && agentStatus.version && `(v${agentStatus.version})`}</span>
                </div>
                {agentStatus.is_online && agentStatus.is_outdated && (
                  <div className="flex items-center gap-2">
                    <a
                      href={`${import.meta.env.VITE_BACKEND || "http://localhost:5032"}/api/agent/download?token=${localStorage.getItem("access_token")}`}
                      className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-1 rounded-md text-sm font-semibold transition-all shadow-lg flex items-center gap-2"
                      title={`New version ${agentStatus.latest_version} available`}
                    >
                      Update Agent
                    </a>
                  </div>
                )}
                {!agentStatus.is_online && (
                  <a
                    href={`${import.meta.env.VITE_BACKEND || "http://localhost:5032"}/api/agent/download?token=${localStorage.getItem("access_token")}`}
                    className="bg-[#482AA1] hover:bg-[#392182] text-white px-4 py-1 rounded-md text-sm font-semibold transition-all shadow-lg flex items-center gap-2"
                  >
                    Download Agent
                  </a>
                )}
              </div>
            )}
          </div>
          <hr className="border-gray-400 border-t-2" />
          <div className="flex mt-8 gap-x-5">
            <SpotlightCard
              className="border-2 relative border-[#AFAFB7] text-[#EFEFEF] min-w-[350px]"
              spotlightColor="rgba(255, 255, 255, 0.25)"
              children={
                <div className="flex flex-col">
                  <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 text-green-400 font-mono">
                    <Typewriter words={["Scan Configurations"]} typeSpeed={100} cursor cursorStyle="_" />
                  </h3>
                  <div className="flex flex-col gap-y-2 mt-5">
                    <p className="flex justify-between items-center"><span className="font-semibold">Type:</span> {scanData.type}</p>
                    {scanData.target && <p className="flex justify-between items-center"><span className="font-semibold">Target:</span> {scanData.target}</p>}
                    <p className="flex justify-between items-center"><span className="font-semibold">Created At:</span> {formatDateAMPM(scanData.created_at)}</p>
                  </div>
                </div>
              }
            />
            <div className="relative flex grow max-h-[400px]">
              <div className="flex flex-col grow relative mx-auto ease-in duration-[1s]">
                {/* Lottie Animation */}
                {!isScanning && (
                  <DotLottieReact
                    className="absolute inset-0 w-full h-full object-contain z-10"
                    src="https://lottie.host/0cce1c47-2262-451e-9b58-940f68cc8e59/ENsjsfzpod.lottie"
                    loop
                    autoplay
                  />
                )}

                {/* Clickable Overlay */}
                <div
                  onClick={isScanning ? undefined : startScan}
                  className={`absolute bg-transparent left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-20
                  ${isScanning ? "w-full h-full border-2 rounded-[30px]" : `cursor-pointer aspect-square rounded-full w-[200px] border-4 ${((scanData.type === "Network Scan" || scanData.type === "Endpoint Scan") && !agentStatus.is_online) ? "border-red-500/50 hover:border-red-500 shadow-[0_0_20px_rgba(239,68,68,0.3)]" : "border-white hover:scale-110"}`} border-white 
                  ease-in duration-300`}
                  title={isScanning ? "" : ((scanData.type === "Network Scan" || scanData.type === "Endpoint Scan") && !agentStatus.is_online) ? "Agent Offline - Cannot Start" : "Start Scan"}
                />

                {isScanning && (
                  <button 
                    onClick={(e) => { e.stopPropagation(); cancelScan(); }}
                    className="absolute top-4 right-4 z-50 bg-white/10 hover:bg-white/20 text-white px-4 py-1.5 rounded-md font-medium transition-all text-sm border border-white/10"
                  >
                    Stop
                  </button>
                )}

                {/* Background Shape */}
                <div className={`absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 
                  ${isScanning ? 'w-full h-full rounded-[30px]' : 'aspect-square rounded-full w-[200px]'} 
                  bg-black ease-in duration-300 relative overflow-hidden`}
                >
                  {isScanning && <div className="loader z-30 absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[100px] aspect-square" />}
                  {(isScanning && selectedJoke) && <p className="z-30 absolute px-10 space-mono text-center left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-full">"{selectedJoke}"</p>}
                  {isScanning && showSquares &&
                    <>
                      <div className="z-20 fixed top-0 left-0 w-full h-full bg-black fade-out" />
                      <Squares
                        speed={0.5}
                        squareSize={40}
                        direction='diagonal'
                        borderColor='#555'
                        hoverFillColor='#222'
                      />
                    </>}
                </div>
              </div>
              <p data-step="1" data-intro="Click here to Start Scan" className={`${isScanning ? 'fade-out' : ''} absolute -bottom-[50px] major-mono text-xl font-semibold left-1/2 -translate-x-1/2`}>Start Scan</p>
            </div>
          </div>


          <div className="flex justify-between items-center mt-[4rem]">
            <h2 data-step="2" data-intro="This section is displaying previous scans of the selected scan type."
              className="text-3xl font-semibold  flex items-center justify-center">Scan History</h2>
          </div>
          <hr className="border-gray-400 border-t-2" />


          <div className="flex justify-center">
            <div className="w-full bg-[#666666]/60 p-1 my-4 rounded-md shadow-lg overflow-x-hidden border border-gray-500">
              {/* Table Header */}
              <div
                className="grid grid-cols-4 mb-1
                  text-black font-semibold  text-lg text-center border-b border-gray-500"
              >
                <div className="bg-[#a596e9] mx-[0.1rem] py-2 rounded-md ">Scan Id</div>
                <div className="bg-[#a596e9] mx-[0.1rem] py-2 rounded-md">Started At</div>
                {/* <div className="bg-[#a596e9] mx-[0.1rem] py-2 ">Schedule</div> */}
                <div className="bg-[#a596e9] mx-[0.1rem] py-2 rounded-md">Status</div>
                <div className="bg-[#a596e9] mx-[0.1rem] py-2 rounded-md ">Report</div>

              </div>

              {/* Table Body */}
              <div className="flex flex-col gap-[0.1rem] divide-y rounded-md divide-gray-500">
                {fetchingScanHistory ? <p className="text-center text-gray-300 mt-4 pb-4">Fetching...</p> : displayScans.length > 0 ? (
                  displayScans.map((scan) => (
                    <div
                      key={scan._id}
                      onClick={() => {
                        if (!scan.has_error && scan.is_completed) handleNavigate(scan._id);
                      }}
                      className="grid grid-cols-4 rounded-md bg-[#999999]/80 cursor-pointer p-4 shadow-lg 
                        text-black text-center text-md font-medium hover:bg-white/90 transition border-b border-gray-500"
                    >
                      <div className="border-r border-gray-500 ">{scan.display_id || scan._id}</div>
                      <div className="border-r border-gray-500 ">{formatDateAMPM(scan.start_time || scan.created_at)}</div>
                      {/* <div>{scan.schedule}</div> */}
                      <div className="border-r border-gray-500 "><span className={`${scan.is_failed ? "bg-red-400" : scan.is_completed ? "bg-green-400" : "bg-yellow-400"} py-2 px-4 text-white rounded-xl`}>{scan.is_failed ? "Failed" : scan.is_completed ? "Completed" : "Pending"}</span></div>
                      <div data-step="3" data-intro="Click here to view the scan report." className="  text-black  font-semibold cursor-pointer hover:scale-110 transition underline " onClick={() => {
                        if (!scan.has_error && scan.is_completed) handleNavigate(scan._id);
                      }}>
                        {scan.has_error ? "N/A" : scan.is_completed ? "View Result" : "Waiting"}
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-center text-gray-300 mt-4 pb-4">No scans found.</p>
                )}
              </div>
            </div>
          </div>

        </div>}
    </>
  );
};

export default Scaninfo;
