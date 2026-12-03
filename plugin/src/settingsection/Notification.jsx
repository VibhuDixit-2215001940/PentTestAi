import React, { useState, useEffect } from "react";
import { FaSearch } from "react-icons/fa";
import { getAPI } from "../caller/axiosUrls";
 
 
const Notification = () => {
  const [search, setSearch] = useState("");
  const [selectedMessage, setSelectedMessage] = useState("");
  const [selectedDate, setSelectedDate] = useState("");
  const [Notifications, setNotifications] = useState([]);
 
  const fetchNotifications = async () => {
    try {
      const response = await getAPI("/notifications/");
      // console.log("Response is latest op", response);
      setNotifications(response.notifications);
      // console.log("Fetched Notifications:", response.notifications);
    } catch (error) {
      console.error("Error fetching latest notifications:", error);
    }
  };
 
  // Filter notifications based on search, message type, and date.
  const filteredNotifications = Notifications.filter((notif) => {
    const matchesSearch = notif.message
      .toLowerCase()
      .includes(search.toLowerCase());
    const matchesMessageType = selectedMessage
      ? notif.message === selectedMessage
      : true;
    const matchesDate = selectedDate
      ? notif.date.startsWith(selectedDate)
      : true;
    return matchesSearch && matchesMessageType && matchesDate;
  });
 
  // Extract unique message types for filtering options.
  const messageTypes = [
    ...new Set(Notifications.map((notif) => notif.message)),
  ];
 
  useEffect(() => {
    const fetchData = async () => {
      try {
        await Promise.all([fetchNotifications()]);
      } catch (err) {
        console.error("Dashboard fetch error:", err);
      }
    };
    fetchData();
  }, []);
 
  return (
    <div className=" h-full w-full ">
      {/* Background Polygons */}
 
      {/* Content */}
      <div className="relative z-10 w-full text-center pb-[3rem] animate__animated animate__fadeIn">
        <h2 className=" text-center w-[40%] mx-auto text-3xl text-white rounded-lg bg-neutral-900 font-semibold  py-2 px-6">
          Notifications
        </h2>
 
        {/* Full-width Filters Section */}
        <div className="flex flex-wrap gap-4 bg-[#333333] p-4 rounded-lg w-full mt-10">
          {/* Search Bar */}
          <div className="flex items-center bg-white px-3 py-2 rounded-full w-full md:flex-1">
            <FaSearch className="text-gray-400" />
            <input
              type="text"
              placeholder="Search Notifications"
              className="bg-transparent text-black px-2 outline-none w-full placeholder:text-black"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
 
          {/* Filter by Message Type */}
          <select
            className="bg-white px-3 py-2 rounded-full w-full md:flex-1"
            value={selectedMessage}
            onChange={(e) => setSelectedMessage(e.target.value)}
          >
            <option value="" disabled>
              Please select an option
            </option>
            <option value="">All Messages</option>
            {messageTypes.map((msg, index) => (
              <option key={index} value={msg}>
                {msg}
              </option>
            ))}
          </select>
 
          {/* Filter by Date */}
          {/* <input
            type="date"
            className="bg-white px-3 py-2 rounded-full w-full md:flex-1"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
          /> */}
        </div>
 
        <div className="bg-white p-1 shadow-lg rounded-md mt-6 w-full">
          {/* Table Header */}
          <div className="grid grid-cols-[2fr_6fr] my-1 text-black font-semibold text-lg text-center">
            <div className="bg-neutral-900 text-white rounded-md mx-[0.1rem] py-2">
              Displayed
            </div>
            {/* <div className="bg-neutral-900 text-white rounded-md mx-[0.1rem] py-2">
              Acknowledged
            </div> */}
            <div className="bg-neutral-900 text-white rounded-md mx-[0.1rem] py-2">
              Message
            </div>
          </div>
 
          {/* Table Body */}
          <div className="flex flex-col gap-[0.1rem] rounded-md divide-y divide-gray-500">
            {filteredNotifications.length > 0 ? (
              filteredNotifications.map((notif) => (
                <div
                  key={notif.id}
                  className="grid grid-cols-[2fr_6fr] rounded-md bg-white py-2 shadow-lg text-black text-center text-md font-medium hover:bg-neutral-900/20 transition"
                >
                  <div className="py-2 border-r border-gray-500">
                    {notif.date.replace("T", " ")}
                  </div>
                  {/* <div className="py-2 border-r border-gray-500">
                    {notif.acknowledged}
                  </div> */}
                  <div className="py-2 px-2 text-center">{notif.message}</div>
                </div>
              ))
            ) : (
              <p className="text-center text-gray-400 mt-4">
                No notifications found.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
 
export default Notification;
 
 