import React, { useState, useRef, useEffect } from "react";
import { AiFillSecurityScan } from "react-icons/ai";
import { FaSearch, FaPlus } from "react-icons/fa"
import { FaTrashRestore } from "react-icons/fa";
import toast from "react-hot-toast";
import { getAPI, postAPI } from '../caller/axiosUrls';

const Trash = () => {
  const [searchQuery, setSearchQuery] = useState("");
  const sectionRef = useRef(null); // Create a reference for the section
  const [DeletedscansData, setDeletedScansData] = useState([]);
  const [sender, setSender] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedScan, setSelectedScan] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);



  useEffect(() => {
    if (sectionRef.current) {
      sectionRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, []);

  const getScans = async () => {
    setSender(true);

    try {
      const response = await getAPI('/scans/deleted');
      setDeletedScansData(response.scans);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  }

  const handleRestore = async () => {
    if (!selectedScan) return;

    setIsLoading(true);
    try {
      const res = await postAPI(`/scans/${selectedScan.id}/`);
      toast.success(res.message || "Scan restored successfully.");
      // You may also want to refresh your deleted scans list:
      getScans();
      setModalOpen(false);
      setSelectedScan(null);
    } catch (err) {
      toast.error("Failed to restore scan.");
    } finally {
      setIsLoading(false);
    }
  };


  useEffect(() => {
    getScans();
  }, [])


  const filteredScans = DeletedscansData.filter(scan =>
    scan.scan_name.toLowerCase().includes(searchQuery.toLowerCase())
  );


  return (
    <div className="text-gray-800 animate__animated animate__bounceInUp">
      <div className="flex flex-col justify-between items-center mb-4">
        <h2 className="text-center text-white w-[40%] mx-auto rounded-lg bg-neutral-900 py-2 px-6 text-3xl font-semibold">Trash</h2>
      </div>

      <div className="flex justify-center items-center gap-2 my-4 mx-7">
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

        <span className="font-semibold  text-white flex justify-center items-center underline">
          Total Scans:{DeletedscansData.length}</span>
      </div>

      {/* <div className="flex justify-end gap-6 mx-7">

        <p
          data-step="4"
          data-intro="Click here if you want to delete all the existing scans"
          className="self-end bg-[#cc0000] hover:scale-110 transition hover:text-semibold px-[3.5rem] rounded-full py-2  inline-block text-white cursor-pointer ">
          Clear All
        </p>
      </div> */}

      {/* Card Section */}
      <div className="flex flex-col gap-4 mt-6 mx-7">
        {/* Map through DeletedscansData to create cards */}
        {filteredScans.length > 0 ? (
          filteredScans.map((scan) => (
            <a
              key={scan.id}
              className="rounded-xl w-full flex items-center bg-white shadow p-3 gap-10 hover:shadow-lg transition delay-150 duration-300 ease-in-out hover:scale-105 transform"
              rel="noopener noreferrer"
            >
              <div className="flex items-center">
                <AiFillSecurityScan size={35} className="text-blue-600" />
              </div>
              <div className="flex justify-between items-center w-full px-3">
                {/* Left: Scan Details */}
                <div>
                  <p className="text-blue-600 text-xl font-semibold">{scan.scan_name}</p>
                  <div className="flex gap-2 mt-1 flex-col">
                    <p className="text-sm text-black">
                      <span className="font-semibold">Description:</span> {scan.description}
                    </p>
                    <p className="text-sm text-black">{scan.target}</p>
                    <p className="text-sm text-black">
                      {new Date(scan.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>
                <FaTrashRestore
                  size={20}
                  className="text-[#1d9643] cursor-pointer"
                
                  onClick={() => {
                    setSelectedScan(scan);
                    setShowConfirm(true);
                  }}
                />
              </div>
            </a>
          ))
        ) : (
          <p className="text-center pb-4 mt-4 font-semibold text-lg text-white">
            No deleted scans found
          </p>
        )}

      </div>
  
      {showConfirm && selectedScan && (
  <div className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/70">
    <div className="bg-white rounded-xl shadow-xl p-6 w-[90%] max-w-md text-center animate__animated animate__fadeInDown">
      <h2 className="text-xl font-semibold text-gray-800 mb-4">Restore Scan?</h2>
      <p className="text-gray-600 mb-6">
        Are you sure you want to restore{" "}
        <span className="font-bold">{selectedScan.scan_name}</span>?
      </p>

      <div className="flex justify-center gap-6">
        <button
          onClick={async () => {
            await handleRestore();
            setShowConfirm(false);
            setSelectedScan(null);
          }}
          className="bg-green-600 text-white px-6 py-2 rounded-full hover:bg-green-700 transition"
        >
          Yes, Restore
        </button>
        <button
          onClick={() => {
            setShowConfirm(false);
            setSelectedScan(null);
          }}
          className="bg-gray-300 text-gray-800 px-6 py-2 rounded-full hover:bg-gray-400 transition"
        >
          Cancel
        </button>
      </div>
    </div>
  </div>
)}



    </div>
  );
};

export default Trash;
