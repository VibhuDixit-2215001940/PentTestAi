import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { getAPI, postAPI } from '../caller/axiosUrls';
import { MdOutlineDone } from "react-icons/md";
import { IoCloseOutline } from "react-icons/io5";
import { isValidEmail } from "../utils/validators";

const tabs = ["Info", "Password"];

function Profile() {
    const [activeTab, setActiveTab] = useState("Info");
    const [animation, setAnimation] = useState("animate__bounceInUp");
    const [sender, setSender] = useState(false);
    const [correctEmail, setCorrectEmail] = useState(true);
    const [profileData, setProfileData] = useState({
        name: "",
        email: ""
    });
    const [originalEmail, setOriginalEmail] = useState('');
    const [originalName, setOriginalName] = useState('');
    const [changePassData, setChangePassData] = useState({
        currentPassword: "",
        newPassword: "",
        confirmNewPassword: ""
    });

    const getUserData = async () => {
        if (sender) return;
        setSender(true);
        
        try {
            const response = await getAPI('/profile/');
            setProfileData({
                name: response.name,
                email: response.email
            });
            setOriginalName(response.name);
            setOriginalEmail(response.email);
        } catch (error) {
            toast.error(error.message);
        } finally {
            setSender(false);
        }
    };

    const handleTabChange = (tab) => {
        if (tab !== activeTab) {
            setAnimation("animate__bounceOutDown");
            setTimeout(() => {
                setActiveTab(tab);
                setAnimation("animate__bounceInUp");
            }, 500);
        }
    };

    const handleChange = (e, setData) => {
        setData(prev => ({ ...prev, [e.target.name]: e.target.value }));
    };

    const updateProfile = async () => {
        if (!profileData.name.trim()) {
            toast("Name cannot be empty!", {
                icon: "⚠️"
            });
            return;
        }

        if (!profileData.email.trim()) {
            toast("Email cannot be empty!", {
                icon: "⚠️"
            });
            return;
        }

        if (!isValidEmail(profileData.email)) {
            toast("Please provide a valid email address!", {
                icon: "⚠️"
            });
            return;
        }

        if (profileData.email === originalEmail && profileData.name === originalName) {
            toast("All details are same!", { icon: "⚠️" });
            return;
        }
        
        if (sender) return;
        setSender(true);

        try {
            await postAPI('/profile/', profileData);
            toast.success("Profile updated successfully!");
            setOriginalEmail(profileData.email);
            setOriginalName(profileData.name);
        } catch (error) {
            toast.error(error.message);
        } finally {
            setSender(false);
        }
    };

    const updatePassword = async () => {
        if (!changePassData.currentPassword || !changePassData.newPassword || !changePassData.confirmNewPassword) {
            toast("Please fill all the fields!", {
                icon: "⚠️"
            });
            return;
        } 

        if (changePassData.currentPassword === changePassData.newPassword) {
            toast("New password cannot be the same as the current password!", {
                icon: "⚠️"
            });
            return;
        }

        if (changePassData.newPassword !== changePassData.confirmNewPassword) {
            toast("New password and confirm new password are not same!", {
                icon: "⚠️"
            });
            return;
        }
        
        if (sender) return;
        setSender(true);
        
        try {
            await postAPI('/profile/update-password', {
                current_password: changePassData.currentPassword,
                new_password: changePassData.newPassword
            });
            toast.success("Password updated successfully!");
            setChangePassData({
                currentPassword: "",
                newPassword: "",
                confirmNewPassword: ""
            });
        } catch (error) {
            toast.error(error.message);
        } finally {
            setSender(false);
        }
    }

    useEffect(() => {
        if (activeTab === "Info") getUserData(); 
    }, [activeTab]);

    return (
        <div className="text-white overflow-hidden h-full w-full">
            <div className="relative h-full z-10 p-0 m-0 text-white">
                <h2 className="text-center w-[40%] mx-auto text-3xl rounded-lg bg-neutral-900 font-semibold py-2 px-6">User Info</h2>
                
                {/* Tabs Navigation */}
                <div className="flex space-x-4 border-b mb-2 z-10">
                    {tabs.map((tab) => (
                        <button
                            key={tab}
                            className={`px-4 py-2 bg-neutral-900 rounded-t-lg text-white font-semibold transition-all duration-300 ${activeTab === tab ? "font-bold scale-110" : "text-gray-500"}`}
                            onClick={() => handleTabChange(tab)}
                        >
                            {tab}
                        </button>
                    ))}
                </div>

                <div className="grow h-full">
                    {activeTab === "Info" && (
                        <div className={`w-[60%] space-y-5 mt-10 mx-auto gap-6 animate__animated ${animation}`}>
                            <div>
                                <label className="block text-xs font-medium text-white">Name</label>
                                <input
                                    type="text"
                                    name="name"
                                    disabled={sender}
                                    value={profileData.name}
                                    onChange={(e) => handleChange(e, setProfileData)}
                                    className="w-full p-2 text-black mt-1 border border-gray-500 rounded-lg focus:ring focus:ring-gray-400"
                                    required
                                />
                            </div>
                            <div className="relative">
                                <label className="block text-xs font-medium text-white">Email</label>
                                <input
                                    type="email"
                                    name="email"
                                    disabled={sender}
                                    value={profileData.email}
                                    onChange={(e) => {
                                        handleChange(e, setProfileData);
                                        setCorrectEmail(isValidEmail(e.target.value));
                                    }}
                                    className="w-full p-2 text-black mt-1 border border-gray-500 rounded-lg focus:ring focus:ring-gray-400"
                                    required
                                />
                                {(profileData.email !== originalEmail && profileData.email.length) && (
                                    <span className="absolute bottom-3 right-4">
                                        {correctEmail ? <MdOutlineDone className="text-[20px] text-green-400" /> : <IoCloseOutline className="text-[20px] text-red-400" />}
                                    </span>
                                )}
                            </div>
                            <div className="w-full mx-auto flex justify-center">
                                <button 
                                    onClick={updateProfile}
                                    disabled={
                                        sender ||
                                        !profileData.email || 
                                        !profileData.name || 
                                        (profileData.email === originalEmail && profileData.name === originalName) || 
                                        !isValidEmail(profileData.email) || 
                                        !correctEmail
                                    } 
                                    className='custom-btn_multicolor !px-10 !py-5 !font-semibold !text-xl rounded-full mt-4 disabled:opacity-50'
                                >
                                    Save Changes
                                </button>
                            </div>
                        </div>
                    )}

                    {activeTab === "Password" && (
                        <div className={`animate__animated ${animation}`}>
                            <div className='w-[60%] mt-10 mx-auto px-7 z-10 space-y-5'>
                                <div>
                                    <label className="block text-xs font-medium text-white">Current Password</label>
                                    <input
                                        type="password"
                                        name="currentPassword"
                                        disabled={sender}
                                        value={changePassData.currentPassword}
                                        onChange={(e) => handleChange(e, setChangePassData)}
                                        className="w-full p-2 text-black mt-1 border border-gray-500 rounded-lg focus:ring focus:ring-gray-400"
                                        required
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-medium text-white">New Password</label>
                                    <input
                                        type="password"
                                        name="newPassword"
                                        disabled={sender}
                                        value={changePassData.newPassword}
                                        onChange={(e) => handleChange(e, setChangePassData)}
                                        className="w-full p-2 text-black mt-1 border border-gray-500 rounded-lg focus:ring focus:ring-gray-400"
                                        required
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-medium text-white">Confirm New Password</label>
                                    <input
                                        type="password"
                                        name="confirmNewPassword"
                                        disabled={sender}
                                        value={changePassData.confirmNewPassword}
                                        onChange={(e) => handleChange(e, setChangePassData)}
                                        className="w-full p-2 text-black mt-1 border border-gray-500 rounded-lg focus:ring focus:ring-gray-400"
                                        required
                                    />
                                </div>
                                <div className="w-full mx-auto flex justify-center">
                                    <button onClick={updatePassword} disabled={sender || (changePassData.currentPassword === changePassData.newPassword) || (changePassData.newPassword !== changePassData.confirmNewPassword) || !changePassData.currentPassword || !changePassData.newPassword || !changePassData.confirmNewPassword} className='custom-btn_multicolor !px-10 !py-5 !font-semibold !text-xl rounded-full mt-4 disabled:opacity-50'>
                                        Save Changes
                                    </button>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

export default Profile;