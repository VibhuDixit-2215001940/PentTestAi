import React, { useState } from "react";
import toast from "react-hot-toast";
import {  useNavigate } from "react-router-dom";

const HostDiscovery = () => {
  const [formData, setFormData] = useState({
    scanName: "",
    description: "",
    target: "",
  });

  const [animation, setAnimation] = useState("animate__bounceInUp"); // Default animation
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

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
      toast.error("Scan Name and Target are required!");
      return;
    }

    setLoading(true);
    try {
      // Simulating API call
      await new Promise((resolve) => setTimeout(resolve, 1500));
      toast.success("Scan Started Successfully!");
    } catch (error) {
      toast.error("Failed to start the scan.");
    } finally {
      setLoading(false);
    }
  };

  return (
<div className={`overflow-hidden h-full w-full flex justify-center items-center text-white `}>
<div className={`relative z-10 w-[80%] animate__animated ${animation}`}>
        <h2 className="text-center w-[50%] mx-auto rounded-lg bg-neutral-900 py-2 px-6 text-3xl font-semibold">
        Host Discovery
        </h2>

        <form onSubmit={handleSubmit} className="space-y-2 text-black my-6">
          {/* Scan Name */}
          <div>
            <p className="block text-sm font-medium text-white">Scan Name</p>
            <input
              type="text"
              name="scanName"
              value={formData.scanName}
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
              value={formData.target}
              onChange={handleChange}
              placeholder="192.168.0.0/25"
              className="w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-gray-700"
            />
          </div>

          {/* Start Scan Button */}
          <div className="mx-auto flex w-full gap-5 justify-center">
          <button
              type="button"
              onClick={handleCancel}
              className="custom-btn_multicolor !min-h-[20px] !px-[35px] !self-center !mt-[20px] !text-[15px] !rounded-[85.5px] !py-[15px] !w-[210px]"
            >
              Cancel Scan
            </button>
            <button
              type="submit"
              disabled={loading}
              className="custom-btn_multicolor !min-h-[20px] !px-[35px] !self-center !mt-[20px] !text-[15px] !rounded-[85.5px] !py-[15px] !w-[210px]"
            >
              {loading ? "Starting..." : "Create Scan"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default HostDiscovery;
