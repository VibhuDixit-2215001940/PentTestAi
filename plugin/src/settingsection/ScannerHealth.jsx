import React, { useState, useEffect } from "react";
import { Doughnut } from "react-chartjs-2";
import { IoWarning } from "react-icons/io5";
import { getAPI, postAPI } from '../caller/axiosUrls';
import { DotLottieReact } from '@lottiefiles/dotlottie-react';
import DonutChart from "./DonutChart";
import { useAuth } from "../contexts/AuthContext";

const severityColorMap = {
  Healthy: "#28a745",
  Warning: "#ffa600",
  Critical: "#ff3333",
};

const dummyAlertList = [
  {
    id: 1,
    message: "Sample Warning Alert",
    severity: "High",
    color: "#e74c3c"
  },
  {
    id: 2,
    message: "Sample Info Alert",
    severity: "Medium",
    color: "#f1c40f"
  },
  {
    id: 3,
    message: "Sample Healthy State",
    severity: "Healthy",
    color: "#2ecc71"
  }
];


const ScannerHealth = () => {
  const [activeTab, setActiveTab] = useState("overview");
  const [animation, setAnimation] = useState("animate__bounceInUp");
  const [keypoint, setKeypoint] = useState({
    cpu_percent: 0,
    total_scans: 0,
    memory_used_mb: 0,
  });
  const [alertList, setAlertList] = useState([])
  const [loading, setLoading] = useState(false);
  const [donutData, setDonutData] = useState(null);
  const { user } = useAuth();
  // const isPremium = true;
const isPremium = user?.premium_key !== "premium" && user?.premium_key !== "trial";


  const getKeyPoints = async () => {
     if (!isPremium) return; 
    setLoading(true);
    try {
      const data = await getAPI("/setting/keypoints");
      if (data) {
        setKeypoint(data);
        const transformed = [
          {
            id: "cpu",
            message: data.cpu_alert.message,
            severity: data.cpu_alert.level,
            color: severityColorMap[data.cpu_alert.level] || "#ccc",
          },
          {
            id: "memory",
            message: data.memory_alert.message,
            severity: data.memory_alert.level,
            color: severityColorMap[data.memory_alert.level] || "#ccc",
          },
        ];

        setAlertList(transformed);
      }
    } catch (error) {
      console.error("Failed to fetch radial scan data:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchDonutUsage = async () => {
     if (!isPremium) return; 
    try {
      setLoading(true);
      const res = await getAPI("/setting/donut-usage");
      setDonutData(res);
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
        await Promise.all([getKeyPoints(), fetchDonutUsage()]);
      } catch (err) {
        console.error("Scanner Health fetch error:", err);
      } finally {
        setLoading(false)
      }
    };
    fetchData();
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


  const memoryUsed = donutData?.memory_usage?.used_by_astra ?? 0;
  const memoryTotal = donutData?.memory_usage?.total ?? 0;
  const diskUsed = donutData?.disk_usage?.used ?? 0;
  const diskFree = donutData?.disk_usage?.free ?? 0;


  return (
    <div className="min-h-screen w-full text-white ">
      <h2 className="text-center w-[40%] mx-auto text-3xl rounded-lg font-semibold bg-neutral-900  py-2 px-6">Scanner Health</h2>
      <div className="relative">

        {/* Tabs */}
        <div className="flex space-x-4 border-b mb-2">
          <button
            className={`py-2 px-4 bg-neutral-900 text-white rounded-t-lg transition-all font-semibold duration-300 ${activeTab === "overview" ? "  font-bold scale-110" : "text-gray-500"
              }`}
            onClick={() => handleTabChange("overview")}
          >
            Overview
          </button>
          <button
            className={`py-2 px-4 bg-neutral-900 text-white rounded-t-lg transition-all font-semibold duration-300 ${activeTab === "alerts" ? "  font-bold scale-110" : "text-gray-500"
              }`}
            onClick={() => handleTabChange("alerts")}
          >
            Alerts
          </button>
        </div>
        {/* Purple Premium Info Strip */}
         {( user?.premium_key === "trial") && (
        <div className="bg-yellow-400 text-black px-4 py-3 rounded-md mb-4 shadow-md marquee-wrapper">
          <p className="text-base font-medium marquee-text">
            <span className="font-semibold">Scanner Health</span> is a premium feature. Purchase a plan to unlock full access and detailed analytics.
          </p>
        </div>)}


        {/* Content Wrapper - Allows Inner Scrolling */}
        <div className="flex-grow ">
          {/* Overview Section */}
          {activeTab === "overview" && (
            <div className={`animate__animated ${animation}   p-2 pb-8 `}>
              <p className="inline-block text-xs font-medium mx-2 mb-2 px-2 py-1 bg-neutral-900 text-white">
                CURRENT HEALTH
              </p>

              <div className="grid grid-cols-3 gap-6 transition-all duration-300 scale-105 mx-7">
                {/* Host Being Scanned */}
                <div className="w-full h-[12rem] poppins-regular">
                  <div className="p-4 h-[10rem] bg-[#bc5090] text-white text-center rounded-lg flex justify-center items-center">
                    {loading ? (
                      <DotLottieReact
                        src="https://lottie.host/9280a4be-310f-41ff-a0e6-4429b5c6a81e/tKrL8bmoFG.lottie"
                        loop
                        autoplay
                        style={{ height: "150px", width: "150px" }}
                      />
                    ) : (
                      <p className="text-4xl font-bold">  {isPremium ? keypoint?.total_scans ?? 0 : 0}</p>
                    )}
                  </div>
                  <div className="flex justify-center items-end font-md py-1">
                    <p className="text-md inline-block bg-neutral-900 px-2">Host being Scanned</p>
                  </div>
                </div>

                {/* CPU Load */}
                <div className="w-full h-[12rem] poppins-regular">
                  <div className="p-4 h-[10rem] bg-[#003f5c] text-white text-center rounded-lg flex justify-center items-center">
                    {loading ? (
                      <DotLottieReact
                        src="https://lottie.host/9280a4be-310f-41ff-a0e6-4429b5c6a81e/tKrL8bmoFG.lottie"
                        loop
                        autoplay
                        style={{ height: "150px", width: "150px" }}
                      />
                    ) : (
                      <p className="text-4xl font-bold">{isPremium ? keypoint?.cpu_percent ?? 0 : 0}%</p>
                    )}
                  </div>
                  <div className="flex justify-center items-end font-md py-1">
                    <p className="text-md inline-block bg-neutral-900 px-2">CPU Load</p>
                  </div>
                </div>

                {/* PentestAI Memory Used */}
                <div className="w-full h-[12rem] poppins-regular">
                  <div className="p-4 h-[10rem] bg-[#ffa600] text-white text-center rounded-lg flex justify-center items-center">
                    {loading ? (
                      <DotLottieReact
                        src="https://lottie.host/9280a4be-310f-41ff-a0e6-4429b5c6a81e/tKrL8bmoFG.lottie"
                        loop
                        autoplay
                        style={{ height: "150px", width: "150px" }}
                      />
                    ) : (
                      <p className="text-4xl font-bold">{isPremium ? Math.round(keypoint?.memory_used_mb ?? 0) : 0}MB</p>
                    )}
                  </div>
                  <div className="flex justify-center items-end font-md py-1">
                    <p className="text-md inline-block bg-neutral-900 px-2">PentestAI Memory Used</p>
                  </div>
                </div>
              </div>


              {/* Graphs Section */}
              <div className="grid grid-cols-2 gap-6 mt-6">
                <div className="w-full h-[18rem] p-4  flex flex-col items-center">
                  <h3 className=" text-sm font-medium mx-2 mb-2 text-white inline-block py-2 bg-neutral-900 px-2">System Memory</h3>
                  {loading ? (
                    <DotLottieReact
                      src="https://lottie.host/9280a4be-310f-41ff-a0e6-4429b5c6a81e/tKrL8bmoFG.lottie"
                      loop
                      autoplay
                      style={{ height: "150px", width: "150px" }}
                    />
                  ) : (
                    <DonutChart
                      title="(PentestAI vs Others)"
                      labels={["PentestAI", "Others"]}
                      data={isPremium ? [memoryUsed, memoryTotal - memoryUsed] : [50, 50]}
                      colors={["#003f5c", "#bc5090"]}
                    />
                  )
                  }

                </div>

                <div className="w-full h-[18rem] p-4  flex flex-col items-center">
                  <h3 className=" text-sm font-medium mx-2 mb-2 text-white inline-block py-2 bg-neutral-900 px-2">PentestAI Data Disk Space</h3>
                  {loading ? (
                    <DotLottieReact
                      src="https://lottie.host/9280a4be-310f-41ff-a0e6-4429b5c6a81e/tKrL8bmoFG.lottie"
                      loop
                      autoplay
                      style={{ height: "150px", width: "150px" }}
                    />
                  ) : (
                    <DonutChart
                      title=" (Used vs Free)"
                      labels={["Used", "Free"]}
                      data={isPremium ? [diskUsed, diskFree] : [50, 50]}
                      colors={["#ffa600", "#58508d"]}
                    />)}
                </div>
              </div>
            </div>
          )}

          {/* Alerts Section */}

         {activeTab === "alerts" && (
  <div className={`mt-4 transition-all duration-300 scale-105 animate__animated ${animation} overflow-y-auto max-h-[390px] p-2`}>
    {(isPremium ? alertList : dummyAlertList)?.length > 0 ? (
      (isPremium ? alertList : dummyAlertList).map((alert, index) => (
        <div
          key={alert.id || index}
          className="p-4 border-2 bg-white text-black rounded-lg mb-2 flex justify-between items-center"
          style={{ borderColor: alert.color }}
        >
          <div className="flex justify-center items-start gap-2">
            {alert.severity !== "Healthy" && (
              <IoWarning style={{ color: alert.color }} className="text-xl" />
            )}
            <p className="font-bold">{alert.message}</p>
          </div>

          <p
            className="text-sm w-[5rem] text-center text-white px-2 py-1 rounded-md"
            style={{ backgroundColor: alert.color }}
          >
            {alert.severity}
          </p>
        </div>
      ))
    ) : (
      <p className="text-center pb-4 mt-4 font-semibold text-lg text-white">
        No alerts found
      </p>
    )}
  </div>
)}

        </div>
      </div>
    </div >
  );
};


export default ScannerHealth;
