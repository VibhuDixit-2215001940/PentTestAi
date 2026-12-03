import React, { useEffect, useState } from "react";
import SpotlightCard from "../components/SpotlightCard.jsx";
import { getAPI } from '../caller/axiosUrls.js';
import Loader from '../components/Loader.jsx';
import { useNavigate } from "react-router-dom";
import introJs from 'intro.js';
import 'intro.js/introjs.css';
import { useAuth } from "../contexts/AuthContext.jsx";


function NewScans() {
  const [activeTab, setActiveTab] = useState("");
  const [animation, setAnimation] = useState("animate__bounceInUp");
  const [scanData, setScanData] = useState([]);
  const [tabs, setTabs] = useState([]);
  const [sender, setSender] = useState(false);
  const { user } = useAuth();
  const navigate = useNavigate();

  const handleTabChange = (tab) => {
    if (tab !== activeTab) {
      setAnimation("animate__bounceOutDown");
      setTimeout(() => {
        setActiveTab(tab);
        setAnimation("animate__bounceInUp");
      }, 500);
    }
  };

  useEffect(() => {
    const hasSeenIntro_newscan = localStorage.getItem("hasSeenIntro_newscan");

    if (!hasSeenIntro_newscan) {
      let introStarted = false;

      const timer = setTimeout(() => {
        if (document.visibilityState === "visible") {
          introStarted = true;

          const steps = [...document.querySelectorAll("[data-step]")];
          const step1 = document.querySelector("[data-step='1']");

          const intro = introJs();

          if (step1 && steps.length === 1) {
            // Only first step
            intro.setOptions({
              steps: [
                {
                  element: step1,
                  intro: "Click here to create a new scan.",
                },
              ],
              showProgress: true,
              showBullets: false,
              disableInteraction: true,
              scrollToElement: true,
              scrollPadding: 50,
            });
          } else if (steps.length > 1) {
            // Multiple steps tour
            intro.setOptions({
              steps: steps.map((el) => ({
                element: el,
                intro: "Select one of these two options to scan a particular type.",
                position: "right",
              })),
              showProgress: true,
              showBullets: false,
              disableInteraction: true,
              scrollToElement: true,
              scrollPadding: 50,
            });
          }

          if (steps.length > 0) {
            intro.start();
            localStorage.setItem("hasSeenIntro_newscan", "true");
          } else {
            console.error("No highlighted elements found!");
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


  const getData = async () => {
    setSender(true);

    try {
      const response = await getAPI('/typescan/');
      console.log("response is ", response)
      setScanData(response.typescans);
      setTabs(response.types);
      setActiveTab(response.types[0]);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  }

  useEffect(() => {
    getData();
  }, [])

  const handleButton = (item) => {
    if (item.coming_soon) {
      return;
    }

    const title = item.title;
    if (user?.premium_key === "trial" && title === "Network Scan") {
      // Stop navigation for trial users
      console.log("Trial users cannot navigate to this scan.");
      return;
    } else {
      const formattedTitle = title.toLowerCase().replace(/\s+/g, ""); // Removes spaces
      navigate(`/panel/newscan/${formattedTitle}`);
    }
  };


  return (
    <div className="p-6 text-white h-full">
      {/* Tabs */}
      {sender ? <Loader /> : <>
        {tabs ?
          <>
            <h2 className="text-center w-[40%] mx-auto rounded-lg bg-neutral-900 py-2 px-6 text-3xl font-semibold">Scan Template</h2>
            <div className="flex space-x-4 border-b mb-2 z-10 my-10">
              {tabs.map((tab) => (
                <button
                  key={tab}
                  className={`px-4 py-2 bg-neutral-900 rounded-t-lg  text-white font-semibold transition-all duration-300 ${activeTab === tab ? " font-bold scale-110" : "text-gray-500"
                    }`}
                  onClick={() => handleTabChange(tab)}
                >
                  {tab}
                </button>
              ))}
            </div>

            {/* Content Wrapper - Allows Inner Scrolling */}
            <div className="flex-grow overflow-hidden">
              {["Discovery", "Vulnerabilities", "Compliance"].map((tab) =>
                activeTab === tab && (
                  <div key={tab} className={`animate__animated ${animation} overflow-y-auto p-2 pb-8 flex justify-start items-center gap-4`}>

                    {/* Wrapper div for first two cards */}
                    {scanData[tab] && scanData[tab].length > 1 ? (
                      <div data-step="1" data-intro="These are important scan options. Click to continue." className="flex gap-4">
                        {scanData[tab].slice(0, 3).map((item, index) => (
                          <SpotlightCard
                            key={"card-" + index}
                            className="border-2 relative border-[#AFAFB7] text-[#EFEFEF] w-[300px]"
                            spotlightColor="rgba(255, 255, 255, 0.25)"
                          >
                            <div onClick={() => handleButton(item)} className="relative p-2 flex flex-col cursor-pointer items-center text-center">
                              {/* {item.coming_soon && (
                                <span className="absolute bg-[#AF58A7] major-mono font-semibold rotate-[45deg] px-14 py-2 right-[-90px] shadow-lg">
                                  Coming Soon
                                </span>
                              )} */}
                              {/* {(item.coming_soon || item.premium_feat) && (
                                <span className="absolute bg-[#AF58A7] major-mono font-semibold rotate-[45deg] px-14 py-2 right-[-90px] shadow-lg">
                                  {item.coming_soon && !item.premium_feat ? "Coming Soon" : "Premium"}
                                </span>
                              )} */}
                              {/* Coming Soon only */}
                              {item.coming_soon && !item.premium_feat && (
                                <span className="absolute bg-[#AF58A7] major-mono font-semibold rotate-[45deg] px-14 py-2 right-[-90px] shadow-lg">
                                  Coming Soon
                                </span>
                              )}

                              {/* Premium only */}

                              {!item.coming_soon && item.premium_feat && user?.premium_key === "trial" && (
                                <span className="absolute bg-[#AF58A7] major-mono font-semibold rotate-[45deg] px-14 py-2 right-[-90px] shadow-lg">
                                  Premium
                                </span>
                              )}


                              {/* No strip if both are false — nothing to render */}

                              <div className="flex items-center justify-center">
                                <img src={item.icon} className="h-[200px] w-full object-cover" />
                              </div>
                              <h3 className="text-xl font-semibold">{item.title}</h3>
                              <p className="text-gray-400 mt-2">{item.description}</p>
                            </div>
                          </SpotlightCard>
                        ))}
                      </div>
                    ) : (
                      <p className="h-1/2 mt-10 mx-auto">No Scans Found!</p>
                    )}
                  </div>
                )
              )}
            </div>

          </> : null}
      </>}
    </div>
  );
}

export default NewScans;
