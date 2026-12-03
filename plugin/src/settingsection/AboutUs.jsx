import React, { useState, useEffect } from "react";
import { getAPI, postAPI } from '../caller/axiosUrls';
import { Typewriter } from "react-simple-typewriter";
import SpotlightCard from "../components/SpotlightCard.jsx";
import polygon1 from "../assets/polygon3.svg";
import polygon2 from "../assets/polygon4.svg";
import { FaSearch } from "react-icons/fa";

const tabs = ["Overview", "Scan Utilization"];

const AboutUs = () => {
  const [activeTab, setActiveTab] = useState("Overview");
  const [animation, setAnimation] = useState("animate__bounceInUp");
  const [search, setSearch] = useState(""); // ✅ Search state
  const [loading, setLoading] = useState(false);
  const [scanData, setScanData] = useState([]);
  const [lengths, setlength] = useState(0)

  const handleTabChange = (tab) => {
    if (tab !== activeTab) {
      setAnimation("animate__bounceOutDown");
      setTimeout(() => {
        setActiveTab(tab);
        setAnimation("animate__bounceInUp");
      }, 500);
    }
  };

  const fetchUtilizationTable = async () => {
    try {
      setLoading(true);
      const res = await getAPI("/about/allScanInfo");
      console.log("scan utilization details", res)
      setlength(res.total_scans);
      setScanData(res.data ?? []); // ✅ Save only the data array

    } catch (error) {
      console.error("Failed to fetch donut usage:", error);
      
    } finally {
      setLoading(false);
    }
  };



  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        await Promise.all([fetchUtilizationTable()]);
      } catch (err) {
        console.error("Scan Utilization Details are not found:", err);
      } finally {
        setLoading(false)
      }
    };
    fetchData();
  }, []);


  // ✅ Filter data based on search input (by IP Address)
  const filteredData = scanData.filter((row) =>
    row.target.toLowerCase().includes(search.toLowerCase())
  );
  return (
    <div className="text-black h-full w-full py-6">

      {/* Content Wrapper */}
      <div className="relative z-10 p-0 m-0 text-white  my-4">
        <h2 className="text-center w-[40%] mx-auto text-3xl rounded-lg bg-neutral-900 font-semibold  py-2 px-6">About</h2>
        {/* <hr className="w-[40%] mx-auto border-t-4 border-black mb-6 mt-3" /> */}

        {/* Tabs Navigation */}
        <div className="flex space-x-4 border-b mb-2 z-10">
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

        <div className=" min-h-screen w-full flex-grow ">
          {/* Overview Section */}
          {activeTab === "Overview" && (
            <div className={`grid md:grid-cols-2 gap-6 animate__animated ${animation}`}>
              <SpotlightCard
                id=""
                className="z-10 text-[#EFEFEF] w-[450px] h-[100%] border-2 border-[#AFAFB7] shadow-xl p-6"
                spotlightColor="rgba(255, 255, 255, 0.25)"
              >
                <div className="p-4 rounded-lg shadow-md">
                  <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 mb-4 text-green-400 font-mono">
                    <Typewriter words={["PentestAI Essentials"]} typeSpeed={100} cursor cursorStyle="_" />
                  </h3>
                  <p className="py-2">
                    <span className="pr-2 font-semibold">Version:</span> V1.0
                  </p>
                  <p className="py-2">
                    <span className="pr-2 font-semibold">Licensed Hosts:</span> <span className="">{lengths}</span>
                  </p>
                  <p className="py-2">
                    <span className="pr-2 font-semibold">Last Updated:</span> <span className="text-blue-400">1 March 2025</span>
                  </p>
                </div>
              </SpotlightCard>

            </div>
          )}

          {/* License Utilization Section */}
          {activeTab === "Scan Utilization" && (
            <div className={`animate__animated ${animation} `}>
              <div className="text-white  rounded-lg shadow-md">
                <p className="text-md leading-relaxed font-medium text-white bg-[#003f5c] px-4 py-3 rounded-xl shadow-lg w-[90%] my-4">
                  <span className="font-bold">PentestAI Essentials</span> is a vulnerability scanning solution designed to help users identify security weaknesses in their systems. It provides detailed insights into potential vulnerabilities, outdated software, and misconfigurations across your network.
                </p>
                {/* ✅ Search Input */}
                <div className="flex items-center bg-white px-3 py-2 rounded-full w-full md:flex-1 border border-gray-400">
                  <FaSearch className="text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search Hosts by Target"
                    className="bg-transparent text-black px-2 outline-none w-full"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>

                <div className="bg-white p-1 shadow-lg rounded-md mt-6 w-full">
                  <div className="grid grid-cols-[2fr_2fr_2fr_2fr] my-1 text-black font-semibold text-lg text-center">
                    <div className="bg-neutral-900 text-white rounded-md mx-[0.1rem] py-2">
                      Target
                    </div>
                    <div className="bg-neutral-900 text-white rounded-md mx-[0.1rem] py-2">
                      Name
                    </div>
                    <div className="bg-neutral-900 text-white rounded-md mx-[0.1rem] py-2">
                      Start date
                    </div>
                    <div className="bg-neutral-900 text-white rounded-md mx-[0.1rem] py-2">
                      End date
                    </div>
                  </div>
                  <div className="flex flex-col gap-[0.1rem] rounded-md divide-y divide-gray-500">
                    {filteredData.length > 0 ? (
                      filteredData.map((scan) => (
                        <div
                          key={scan.scan_id}
                          className="grid grid-cols-[2fr_2fr_2fr_2fr] rounded-md bg-white py-2 shadow-lg text-black text-center text-md font-medium hover:bg-neutral-900/20 transition"
                        >
                          <div className="py-2 border-r border-gray-500">{scan.target}</div>
                          <div className="py-2 border-r border-gray-500">{scan.scan_name}</div>
                          <div className="py-2 border-r border-gray-500">
                            {scan.start_time}
                          </div>
                          <div className="py-2">
                            {scan.end_time ? scan.end_time : "--"}
                          </div>


                        </div>
                      ))
                    ) : (
                      <p className="text-center text-gray-400 mt-4">
                        No scan data found.
                      </p>
                    )}

                  </div>
                </div>
              </div>
            </div>
          )}
          <br/>
        </div>
      </div>
    </div>
  );
};

export default AboutUs;
