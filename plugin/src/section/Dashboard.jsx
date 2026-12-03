import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { getAPI, postAPI } from '../caller/axiosUrls';
import CountUp from "react-countup";
import { RiScan2Line } from "react-icons/ri";
import { AiOutlineCloudServer } from "react-icons/ai";
import { FaGlobe } from "react-icons/fa";
import { MdOutlineSecurity } from "react-icons/md";
import { FaSearch, FaPlus } from "react-icons/fa";
import { TbQuestionMark } from "react-icons/tb";
import SpotlightCard from '../components/SpotlightCard';
import { Typewriter } from "react-simple-typewriter";
import Chart from "react-apexcharts";
import { Pie } from "react-chartjs-2";
import { Bar } from "react-chartjs-2";
import FullscreenLoader from "../components/FullscreenLoader";
import { useAuth } from "../contexts/AuthContext";
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend } from "chart.js";
import Premium from './Premium';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);


const Dashboard = () => {
  const isPremiumLocked = true; // control this based on your logic
  const [searchQuery, setSearchQuery] = useState("");
  const [filters, setFilters] = useState({
    total_scans: 0,
    network_scans: 0,
    web_scans: 0,
    endpoint_scans: 0,
    severity_counts: 0,
  });
  const [loading, setLoading] = useState(false);
  const [radialScans, setRadialScans] = useState([]);
  const navigate = useNavigate();
  const RadialScanNumber = filters.total_scans
  const [LatestNotifications, setLatestNotifications] = useState([]);
  const [Barchart, setBarchart] = useState([])
  const { user, logout } = useAuth();


  function handleHelp() {
    navigate("/panel/helpcenter&faq");
  }

  const getRadial = async () => {
    setLoading(true);
    try {
      const data = await getAPI("/dashboard/radialChart");
      if (data) {
        setRadialScans(data);
      }
    } catch (error) {
      console.error("Failed to fetch radial scan data:", error);
    } finally {
      setLoading(false);
    }
  };


  const getFilters = async () => {
    // setLoading(true);
    try {
      const data = await getAPI("/dashboard/filter");
      if (data) {
        setFilters(data);
      }
    } catch (error) {
      console.error("Failed to fetch filters:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchLatestNotifications = async () => {
    try {
      const response = await getAPI("/notifications/latest");
      // .log("Response is latest op", response);
      setLatestNotifications(response.latest_notifications);
      // .log("Fetched Notifications:", response.latest_notifications);
    } catch (error) {
      console.error("Error fetching latest notifications:", error);
    }
  };


  const getBarChart = async () => {
    setLoading(true);
    try {
      const data = await getAPI("/dashboard/BarChart");
      // .log("bar chart data", data);

      if (data) {
        setBarchart(data.data);
      }
    } catch (error) {
      console.error("Failed to fetch BarChart:", error);
    } finally {
      setLoading(false);
    }
  };


  // Calculate status counts
  const statusCounts = {
    Completed: radialScans.filter(scan => scan.status === "Completed").length,
    "In Progress": radialScans.filter(scan => scan.status === "In Progress").length,
    Cancelled: radialScans.filter(scan => scan.status === "Cancelled").length,
  };

  // Chart Data
  const pieChartData = {
    labels: ["Completed", "In Progress", "Cancelled"],
    datasets: [
      {
        label: "Scan Status",
        data: [statusCounts.Completed, statusCounts["In Progress"], statusCounts.Cancelled],
        backgroundColor: ["#7CBF3F", "#528CEA", "#F26C63"], // ✅ Classic colors: Green, Yellow, Red
        borderColor: ["#fff", "#fff", "#fff"],
        borderWidth: 2,
      },
    ],
  };

  const pieChartOptions = {
    responsive: true,
    plugins: {
      legend: {
        display: true,
        position: "bottom", // Move labels below the chart
        align: "center", // Ensure a single row
        labels: {
          usePointStyle: true, // Make labels circular dots
          boxWidth: 10, // Reduce box size for a clean look
          color: "#fff", // Adjust text color for visibility
          padding: 15, // Add space between labels
        },
      },
    },
  };


  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        await Promise.all([getFilters(), getRadial(), fetchLatestNotifications(), getBarChart()]);
      } catch (err) {
        console.error("Dashboard fetch error:", err);
      } finally {
        setLoading(false)
      }
    };
    fetchData();
  }, []);


  const data = {
    labels: Barchart.map(scan => scan.name),
    datasets: [
      {
        label: "Critical Severity",
        data: Barchart.map(scan => scan.severityCritical),
        backgroundColor: (ctx) => {
          const gradient = ctx.chart.ctx.createLinearGradient(0, 0, 0, ctx.chart.height);
          gradient.addColorStop(0, "#B71C1C"); // Deep Red
          gradient.addColorStop(1, "#E53935"); // Bright Red
          return gradient;
        }
      },
      {
        label: "High Severity",
        data: Barchart.map(scan => scan.severityHigh),
        backgroundColor: (ctx) => {
          const gradient = ctx.chart.ctx.createLinearGradient(0, 0, 0, ctx.chart.height);
          gradient.addColorStop(0, "#1A237E");
          gradient.addColorStop(1, "#3B4CCA");
          return gradient;
        }
      },
      {
        label: "Medium Severity",
        data: Barchart.map(scan => scan.severityMedium),
        backgroundColor: (ctx) => {
          const gradient = ctx.chart.ctx.createLinearGradient(0, 0, 0, ctx.chart.height);
          gradient.addColorStop(0, "#4F67C7");
          gradient.addColorStop(1, "#6A85E5");
          return gradient;
        }
      },
      {
        label: "Low Severity",
        data: Barchart.map(scan => scan.severityLow),
        backgroundColor: (ctx) => {
          const gradient = ctx.chart.ctx.createLinearGradient(0, 0, 0, ctx.chart.height);
          gradient.addColorStop(0, "#99B3FF");
          gradient.addColorStop(1, "#B3E5FC");
          return gradient;
        }
      }
    ]
  };

  const options1 = {
    responsive: true,
    plugins: {
      legend: {
        position: "bottom", // Move legend below the chart
        labels: {
          color: "white", // Legend text color
          usePointStyle: true, // Use circle instead of default rectangle
          pointStyle: "circle", // Circle shape for legend markers
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        ticks: { color: "white" }, // X-axis labels white
        grid: {
          color: "Gray", // X-axis grid lines white
        },
      },
      y: {
        stacked: true,
        ticks: { color: "white" }, // Y-axis labels white
        grid: {
          color: "Gray", // Y-axis grid lines white
        },
      },
    },
  };


  const totalScans1 = radialScans.length;
  const countStatus1 = (status) =>
    radialScans.filter((scan) => scan.status === status).length;

  const statusCounts1 = {
    Completed: countStatus1("Completed"),
    "In Progress": countStatus1("In Progress"),
    Cancelled: countStatus1("Cancelled"),
  };

  const series = [
    (statusCounts1.Cancelled / totalScans1) * 100 || 0,
    (statusCounts1["In Progress"] / totalScans1) * 100 || 0,
    (statusCounts1.Completed / totalScans1) * 100 || 0,
  ];

  const options = {
    chart: {
      height: 400,
      type: "radialBar",
    },
    plotOptions: {
      radialBar: {
        dataLabels: {
          name: {
            show: true,
            color: "white",
          },
          value: {
            fontSize: "16px",
            color: "white",
            formatter: function (val) {
              return `${Math.round(val)}%`;
            },
          },
          total: {
            show: true,
            label: "Total Scans",
            color: "white",
            formatter: function () {
              return RadialScanNumber;
            },
          },
        },
      },
    },
    labels: ["Cancelled", "In Progress", "Completed"],
    colors: ["#F26C63", "#528CEA", "#7CBF3F"],
  };

  return (
    <div className="animate__animated animate__bounceInUp">
      <div className="grid grid-cols-4 mb-6 mx-[3rem]">
        {/* Total Scans */}
        <div className="w-[200px] p-3 h-[110px] flex gap-5 justify-around items-center rounded-xl text-white font-semibold shadow-md transition transform hover:scale-105 bg-gradient-to-r from-neutral-900 to-[#482AA1]/80">
          <div className="flex flex-col justify-center items-center">
            <div className="py-2">
              <RiScan2Line className="text-[#482AA1]" size={30} />
            </div>
            <p className="text-center text-sm">Total Scans</p>
          </div>
          <div>
            <p className="text-[2rem]">
              <CountUp end={filters.total_scans} duration={2} />
            </p>
          </div>
        </div>

        {/* Average Scan Speed — placeholder */}
        <div className="w-[200px] p-3 h-[110px] flex-grow flex gap-5 justify-around items-center rounded-xl text-white font-semibold shadow-md transition transform hover:scale-105 bg-gradient-to-r from-neutral-900 to-[#482AA1]/80">
          <div className="flex flex-col justify-center items-center">
            <div className="py-2">
              <AiOutlineCloudServer className="text-[#00D8FF]" size={30} />
            </div>
            <p className="text-center text-sm">No. of Network Scans</p>
          </div>
          <div>
            <p className="text-[2rem]">
              <CountUp end={filters.network_scans} duration={2} />
            </p>
          </div>
        </div>

        {/* Trials Left — placeholder */}
        <div className="w-[200px] p-3 h-[110px] flex gap-5 justify-around items-center rounded-xl text-white font-semibold shadow-md transition transform hover:scale-105 bg-gradient-to-r from-neutral-900 to-[#482AA1]/80">
          <div className="flex flex-col justify-center items-center">
            <div className="py-2">
              <FaGlobe className="text-[#F97316]" size={30} />
            </div>
            <p className="text-center text-sm">No. of Web Scans</p>
          </div>
          <div>
            <p className="text-[2rem]">
              <CountUp end={filters.web_scans} duration={2} />
            </p>
          </div>
        </div>

        {/* Last Scan Severity Count */}
        <div className="w-[200px] p-3 h-[110px] flex gap-5 justify-around items-center rounded-xl text-white font-semibold shadow-md transition transform hover:scale-105 bg-gradient-to-r from-neutral-900 to-[#482AA1]/80">
          <div className="flex flex-col justify-center items-center">
            <div className="py-2">
              <MdOutlineSecurity className="text-[#FFB400]" size={30} />
            </div>
            <p className="text-center text-sm">Last Scan Severity</p>
          </div>
          <div>
            <p className="text-[2rem]">
              <CountUp end={filters.severity_counts} duration={2} />
            </p>
          </div>
        </div>
      </div>
      <div className={`flex justify-center items-center gap-2 my-6 mx-[2rem]`}>
        <div className="flex items-center bg-white px-3 py-2 rounded-full w-full md:flex-1">
          <FaSearch className="text-black" />
          <input
            type="text"
            placeholder="Search "
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="bg-transparent text-black px-2 outline-none w-full placeholder:text-black"
          />
        </div>
        <button className="flex items-center font-semibold bg-[#AB83DB] transition-transform duration-300 hover:scale-x-105 cursor-pointer text-black px-3 py-2 rounded-full" onClick={() => navigate("/panel/newscan")}>
          <FaPlus className="mr-2" /> New Scan
        </button>
        <span className="font-semibold flex justify-center items-center underline bg-white rounded-full transition-transform duration-300 hover:scale-x-105 cursor-pointer" onClick={handleHelp}><TbQuestionMark className="" size={28} />
        </span>
      </div>
      <div className="flex w-full justify-center gap-5">
        <div>
          <div className="flex flex-col items-center justify-center">
            <SpotlightCard
              className="border-2 relative border-[#AFAFB7] text-[#EFEFEF] w-[320px] h-[450px] z-10"
              spotlightColor="rgba(255, 255, 255, 0.25)"
              children={
                <div className="flex flex-col">
                  <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 mb-2 text-green-400 font-mono">
                    <Typewriter words={["Scan Progress Summary"]} typeSpeed={100} cursor cursorStyle="_" />
                  </h3>
                  {/* <Chart options={options} series={series} type="radialBar" height={250} /> */}
                  {loading ? (
                    <div className="flex justify-center items-center h-[300px] text-lg font-semibold border-b border-gray-600 pb-2 mb-2 text-green-400 font-mono">
                      <Typewriter
                        words={["Loading..."]}
                        typeSpeed={100}
                        cursor
                        cursorStyle="_"
                      />
                    </div>
                  ) : (
                    <Chart
                      options={options}
                      series={series}
                      type="radialBar"
                      height={300}
                    />
                  )}
                </div>
              }
            />
          </div>
        </div>
        <div className="">
          <SpotlightCard
            className="border-2 relative border-[#AFAFB7] text-[#EFEFEF] w-[320px] h-[450px] z-1000"
            spotlightColor="rgba(255, 255, 255, 0.25)"
            children={
              <div className="flex flex-col">
                <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 text-green-400 font-mono">
                  <Typewriter words={["Notification"]} typeSpeed={100} cursor cursorStyle="_" />
                </h3>
                <div className="mt-4 overflow-y-auto flex-grow pr-1 scrollbar-hide">
                  {LatestNotifications && LatestNotifications.length > 0 ? (
                    <>
                      {LatestNotifications.map((note) => (
                        <div
                          key={note.id}
                          className="border-b border-gray-700 py-2 px-1 text-sm"
                        >
                          <p className="text-white">{note.message}</p>
                          <span className="text-xs text-gray-400">
                            {new Date(note.date).toLocaleString()}
                          </span>
                        </div>
                      ))}

                      {/* More Button */}
                      <div className="flex justify-end mt-3">
                        <button
                          onClick={() => navigate("/setting/notification")}
                          className="text-green-400 hover:underline text-sm"
                        >
                          More →
                        </button>
                      </div>
                    </>
                  ) : (
                    <p className="text-gray-400 text-sm mt-4">
                      No notifications available.
                    </p>
                  )}
                </div>
              </div>
            }
          />
        </div>
        <div>
          <div className="flex flex-col items-center justify-center">
            <SpotlightCard
              className="border-2 relative border-[#AFAFB7] text-[#EFEFEF] w-[320px] h-[450px] z-10"
              spotlightColor="rgba(255, 255, 255, 0.25)"
              children={
                <div className="flex flex-col">
                  <h3 className="text-lg font-semibold border-b border-gray-600 pb-2 mb-2 text-green-400 font-mono">
                    <Typewriter words={["Scan Status"]} typeSpeed={100} cursor cursorStyle="_" />
                  </h3>
                  {/* <Pie data={pieChartData} options={pieChartOptions} /> */}
                  {loading ? (
                    <div className="flex justify-center items-center h-[300px] text-lg font-semibold border-b border-gray-600 pb-2 mb-2 text-green-400 font-mono">
                      <Typewriter
                        words={["Loading..."]}
                        typeSpeed={100}
                        cursor
                        cursorStyle="_"
                      />
                    </div>
                  ) : (
                    <Pie data={pieChartData} options={pieChartOptions} />
                  )}
                </div>
              }
            />
          </div>
        </div>
      </div>
      <div className="relative my-6 mx-[3rem] bg-neutral-800/85 shadow-md shadow-neutral-700 rounded-xl p-6">
        <h2 className="text-xl text-white font-semibold text-center pb-5">
          Severity Level per Scan
        </h2>

        {loading ? (
          <div className="flex justify-center items-center h-[300px] text-lg font-semibold border-b border-gray-600 pb-2 mb-2 text-green-400 font-mono">
            <Typewriter
              words={["Loading..."]}
              typeSpeed={100}
              cursor
              cursorStyle="_"
            />
          </div>
        ) : (
          <div className="relative">
            <Bar data={data} options={options1} />

            {/* Premium Overlay */}
            {( user?.premium_key === "trial") && (
              <div className="absolute inset-0 z-20 flex items-center justify-center bg-black/20 backdrop-blur-sm rounded-xl animate__animated animate__bounceInUp">
                <Premium />
              </div>
            )}
          </div>
        )}
      </div>

    </div>
  );
};

export default Dashboard;
