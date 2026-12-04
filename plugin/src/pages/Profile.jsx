import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { getAPI, postAPI } from "../caller/axiosUrls";
import { isValidEmail } from "../utils/validators";
import { WavePanel } from "../components/SoftCardWaves";

const tabs = ["Info", "Password"];

function Profile() {
  const [activeTab, setActiveTab] = useState("Info");
  const [sender, setSender] = useState(false);
  const [profileData, setProfileData] = useState({ name: "", email: "" });
  const [originalEmail, setOriginalEmail] = useState("");
  const [originalName, setOriginalName] = useState("");
  const [changePassData, setChangePassData] = useState({
    currentPassword: "",
    newPassword: "",
    confirmNewPassword: "",
  });

  const getUserData = async () => {
    if (sender) return;
    setSender(true);
    try {
      const response = await getAPI("/profile/");
      setProfileData({ name: response.name, email: response.email });
      setOriginalName(response.name);
      setOriginalEmail(response.email);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  };

  const handleChange = (e, setData) => {
    setData((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const updateProfile = async () => {
    if (!profileData.name.trim() || !profileData.email.trim()) {
      toast("Name and email are required", { icon: "⚠️" });
      return;
    }
    if (!isValidEmail(profileData.email)) {
      toast("Provide a valid email", { icon: "⚠️" });
      return;
    }
    if (profileData.email === originalEmail && profileData.name === originalName) {
      toast("Nothing changed", { icon: "⚠️" });
      return;
    }
    if (sender) return;
    setSender(true);
    try {
      await postAPI("/profile/", profileData);
      toast.success("Profile updated");
      setOriginalEmail(profileData.email);
      setOriginalName(profileData.name);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  };

  const updatePassword = async () => {
    const { currentPassword, newPassword, confirmNewPassword } = changePassData;
    if (!currentPassword || !newPassword || !confirmNewPassword) {
      toast("Fill all password fields", { icon: "⚠️" });
      return;
    }
    if (currentPassword === newPassword) {
      toast("New password must differ", { icon: "⚠️" });
      return;
    }
    if (newPassword !== confirmNewPassword) {
      toast("Confirm password mismatch", { icon: "⚠️" });
      return;
    }
    if (sender) return;
    setSender(true);
    try {
      await postAPI("/profile/update-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      toast.success("Password updated");
      setChangePassData({ currentPassword: "", newPassword: "", confirmNewPassword: "" });
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  };

  useEffect(() => {
    if (activeTab === "Info") getUserData();
  }, [activeTab]);

  return (
    <div className="rise max-w-xl">
      <p className="page-kicker">Account</p>
      <h1 className="page-title">Profile</h1>
      <p className="page-sub">Update identity or rotate your password.</p>

      <div className="mt-6 inline-flex rounded-full border border-line bg-panel p-1 gap-1">
        {tabs.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 rounded-full text-sm font-semibold ${
              activeTab === tab ? "bg-ink text-white" : "text-mute"
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      <WavePanel className="mt-8 rounded-[24px]" variant="glow">
        <div className="p-6 space-y-4">
        {activeTab === "Info" ? (
          <>
            <label className="block">
              <span className="text-sm font-medium mb-1.5 block">Name</span>
              <input
                className="field"
                name="name"
                disabled={sender}
                value={profileData.name}
                onChange={(e) => handleChange(e, setProfileData)}
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium mb-1.5 block">Email</span>
              <input
                className="field"
                type="email"
                name="email"
                disabled={sender}
                value={profileData.email}
                onChange={(e) => handleChange(e, setProfileData)}
              />
            </label>
            <button className="btn btn-accent" onClick={updateProfile} disabled={sender}>
              Save profile
            </button>
          </>
        ) : (
          <>
            <label className="block">
              <span className="text-sm font-medium mb-1.5 block">Current password</span>
              <input
                className="field"
                type="password"
                name="currentPassword"
                disabled={sender}
                value={changePassData.currentPassword}
                onChange={(e) => handleChange(e, setChangePassData)}
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium mb-1.5 block">New password</span>
              <input
                className="field"
                type="password"
                name="newPassword"
                disabled={sender}
                value={changePassData.newPassword}
                onChange={(e) => handleChange(e, setChangePassData)}
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium mb-1.5 block">Confirm new password</span>
              <input
                className="field"
                type="password"
                name="confirmNewPassword"
                disabled={sender}
                value={changePassData.confirmNewPassword}
                onChange={(e) => handleChange(e, setChangePassData)}
              />
            </label>
            <button className="btn btn-ink" onClick={updatePassword} disabled={sender}>
              Update password
            </button>
          </>
        )}
        </div>
      </WavePanel>
    </div>
  );
}

export default Profile;
