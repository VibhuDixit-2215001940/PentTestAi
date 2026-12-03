import React, { useState, useEffect  } from "react";
import { FaSearch, FaPlus } from "react-icons/fa";
import { BsThreeDots } from "react-icons/bs";
import { useNavigate } from 'react-router-dom';
import { MdDelete } from "react-icons/md";
import { getAPI, postAPI } from '../caller/axiosUrls';
import introJs from 'intro.js';
import { formatDateAMPM } from '../utils/validators';
import 'intro.js/introjs.css';
import toast from "react-hot-toast";

const AllScans = () => {
  const [searchQuery, setSearchQuery] = useState("");
  const navigate = useNavigate();
  const [animation, setAnimation] = useState("animate__bounceInUp");
  const [scansData, setScansData] = useState([]);
  const [sender, setSender] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  const handleNavigate = (scanId) => {
    setAnimation("animate__bounceOutDown");

    setTimeout(() => {
      navigate(`/panel/scan/${scanId}`);
      window.scrollTo(0, 0); // Scroll to top after navigation
    }, 500);
  };

  const getScans = async () => {
    setSender(true);

    try {
      const response = await getAPI('/scans/');
      // console.log("list of all scan", response);
      setScansData(response.scans);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  }

  const deleteScan = async (id) => {
    setSender(true);
    setScansData([]);
    try {
      const response = await postAPI(`/scans/${id}`);
      toast.success(response.message);
      getScans();
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  }


  const handleClearAll = async () => {
  const scanIds = scansData.map(scan => scan.id);
  if (scanIds.length === 0) {
    toast("No scans to delete");
    return;
  }

  setSender(true);      
  setScansData([]); // clear UI immediately


  try {
    const response = await postAPI("/scans/delete-multiple", {
      scan_ids: scanIds,
    });
     toast.success("All scans are deleted");
     getScans();
    
  } catch (error) {
    toast.error(error.message || "Deletion failed");
  } finally {
    setSender(false);
  }
};

  useEffect(() => {
    getScans();
  }, [])

  useEffect(() => {
    const hasSeenIntro_allscan = localStorage.getItem("hasSeenIntro_allscan");

    if (!hasSeenIntro_allscan) {
      let introStarted = false;

      const timer = setTimeout(() => {
        if (document.visibilityState === "visible") {
          introStarted = true;

          const intro = introJs();

          // Get your step element(s)
          const step1 = document.querySelector("button[data-step='1']");
          // const step2 = document.querySelector("[data-step='2']");
          // const step3 = document.querySelector("[data-step='3']");
          // const step4 = document.querySelector("[data-step='4']");

          if (step1) {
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

            intro.start();

            // ✅ Save to localStorage
            localStorage.setItem("hasSeenIntro_allscan", "true");
          } else {
            console.error("Intro step elements not found!");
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


const filteredScans = scansData.filter(scan =>
  scan.scan_name.toLowerCase().includes(searchQuery.toLowerCase())
);


  return (
    <div className="relative text-white p-6 rounded-lg w-full"
    >
      <div className={`relative z-10 animate__animated ${animation}`}>
        <div className="flex flex-col justify-between items-center mb-4">
          <h2 className="text-center w-[40%] mx-auto rounded-lg bg-neutral-900 py-2 px-6 text-3xl font-semibold">My Scans</h2>
          {/* <hr className="w-[40%] mx-auto border-t-4 border-white mb-6 mt-3" /> */}
        </div>

        <div className="flex justify-center items-center gap-2 my-4">
          <div className="flex items-center bg-white px-3 py-2 rounded-full w-full md:flex-1">
            <FaSearch className="text-black" />
            <input
              type="text"
              placeholder="Search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent text-black px-2 outline-none w-full placeholder:text-black"
            />
          </div>

        </div>

        <div className="flex flex-col justify-center mt-10">
          <div className="flex justify-between">
            <button
              data-step="1"
              data-intro="Click here to create a new scan."
              className="flex items-center font-semibold bg-[#1d9643] transition-transform duration-300 hover:scale-x-105 cursor-pointer text-white px-[3rem] py-2 rounded-full" onClick={() => navigate("/panel/newscan")}>
              <FaPlus className="mr-2" /> New Scan
            </button>
            <div className="flex justify-end gap-6">
              <span className="font-semibold flex justify-center items-center underline">Total Scans: {scansData.length}</span>
              <p
                data-step="4"
                data-intro="Click here if you want to delete all the existing scans"
                onClick={() => setShowConfirm(true)} // 👈 open modal
                className="self-end bg-[#cc0000] hover:scale-110 transition hover:text-semibold px-[3.5rem] rounded-full py-2  inline-block text-white cursor-pointer ">

                Clear All
              </p>
            </div>
          </div>


          <div

            className="w-full bg-[#666666]/60 rounded-md  p-1 mb-4 mt-2 overflow-x-hidden border ">
            {/* Table Header */}
            <div
              data-step="2"
              data-intro="This table lists all your existing scans and their details."
              className="grid grid-cols-4 mb-1 text-black font-semibold text-lg text-center border-b border-gray-500">
              <div className="bg-[#f2f2f2] mx-[0.1rem] py-2 border-r border-gray-500 rounded-md">Name</div>
              <div className="bg-[#f2f2f2] mx-[0.1rem] py-2 border-r border-gray-500 rounded-md">Type</div>
              {/* <div className="bg-[#a596e9] mx-[0.1rem] py-2 border-r border-gray-500">Schedule</div> */}
              <div className="bg-[#f2f2f2] mx-[0.1rem] py-2 border-r border-gray-500 rounded-md">Created At</div>
              <div className="bg-[#f2f2f2] mx-[0.1rem] py-2 rounded-md">Actions</div>
            </div>

            {/* Table Body */}
            <div className="flex flex-col justify-center gap-[0.1rem] rounded-md divide-y divide-gray-500">
              {sender ? <p className="text-center pb-4 text-xl text-gray-300 mt-4">Fetching...</p> : filteredScans.length > 0 ? (
                filteredScans.map((scan) => (
                  <div
                    key={scan.id}
                    className="grid grid-cols-4 bg-[white] p-2 rounded-md  text-black text-center text-md font-medium 
              hover:bg-white/90 transition border-b border-gray-500"
                  >
                    <div className="border-r flex justify-center items-center border-gray-500">{scan.scan_name}</div>
                    <div className="border-r flex justify-center items-center border-gray-500">{scan.type}</div>
                    {/* <div className="border-r border-gray-500">{scan.schedule}</div> */}
                    <div className="border-r flex justify-center items-center border-gray-500">{formatDateAMPM(scan.created_at)}</div>
                    <div className="flex justify-center font-semibold gap-5">
                      <p
                        data-step="3"
                        data-intro="Click here to re-initialize the existing Scan"
                        className="bg-[#1d9643] flex justify-center items-center gap-3 px-[2rem] py-[0.5rem] rounded-md text-white cursor-pointer hover:scale-110 transition" onClick={() => handleNavigate(scan.id)}>
                        View Info
                      </p>
                      <div className="flex justify-end   items-center">
                        <MdDelete size={22} className="flex justify-center items-center text-[#cc0000] font-semibold cursor-pointer hover:scale-110 transition" onClick={() => deleteScan(scan.id)} />
                      </div>

                    </div>
                  </div>
                ))
              ) : (
                <p className="text-center pb-4 text-xl text-gray-300 mt-4">No scans found.</p>
              )}
            </div>
          </div>
        </div>

      </div> {/* End of Content Wrapper */}
      {showConfirm && (
  <div className="fixed inset-0 z-[9999] bg-black/80 flex items-center justify-center">
    <div className="bg-white rounded-xl shadow-lg p-6 w-[90%] max-w-md text-center">
      <h2 className="text-xl font-semibold text-gray-800 mb-4">Are you sure?</h2>
      <p className="text-gray-600 mb-6">Do you really want to delete all scans? </p>
      
      <div className="flex justify-center gap-6">
        <button
          onClick={() => {
            setShowConfirm(false);
            handleClearAll(); // 👈 run actual delete
          }}
          className="bg-red-600 text-white px-6 py-2 rounded-full hover:bg-red-700 transition"
        >
          Yes, Delete
        </button>
        <button
          onClick={() => setShowConfirm(false)} // 👈 close modal
          className="bg-gray-300 text-gray-800 px-6 py-2 rounded-full hover:bg-gray-400 transition"
        >
          Cancel
        </button>
      </div>
    </div>
  </div>
)}

    </div >
  );
};


export default AllScans;
