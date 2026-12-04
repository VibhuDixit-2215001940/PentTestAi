import React, { useEffect, useState } from "react";
import { getAPI, postAPI } from "../caller/axiosUrls";
import toast from "react-hot-toast";
import { WavePanel } from "../components/SoftCardWaves";

const SMTP = () => {
  const [sender, setSender] = useState(false);
  const [formData, setFormData] = useState({
    host: "",
    port: "",
    sender: "",
    encryption: "No Encryption",
    auth_method: "None",
    username: "",
    password: "",
  });

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const getSMTP = async () => {
    if (sender) return;
    setSender(true);
    try {
      const response = await getAPI("/smtp/");
      if (response) {
        setFormData({
          host: response.host || "",
          port: response.port || "",
          sender: response.sender || "",
          encryption: response.encryption || "No Encryption",
          auth_method: response.auth_method || "None",
          username: response.username || "",
          password: response.password || "",
        });
      }
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (formData.auth_method === "Login" && (!formData.username || !formData.password)) {
      toast('"Login" auth requires username and password', { icon: "⚠️" });
      return;
    }
    if (sender) return;
    setSender(true);
    try {
      const response = await postAPI("/smtp/", {
        ...formData,
        port: Number(formData.port),
      });
      toast.success(response.message);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  };

  useEffect(() => {
    getSMTP();
  }, []);

  return (
    <div className="rise max-w-2xl space-y-6">
      <div>
        <p className="page-kicker">Mail</p>
        <h1 className="page-title">SMTP delivery</h1>
        <p className="page-sub">Outbound mail settings for notifications and contact flows.</p>
      </div>

      <WavePanel
        as="form"
        onSubmit={handleSubmit}
        className="rounded-[24px]"
        contentClassName="p-6 grid sm:grid-cols-2 gap-4"
        variant="glow"
      >
        <label className="block sm:col-span-2">
          <span className="text-sm font-medium mb-1.5 block">Host</span>
          <input className="field" name="host" value={formData.host} onChange={handleChange} />
        </label>
        <label className="block">
          <span className="text-sm font-medium mb-1.5 block">Port</span>
          <input className="field" name="port" value={formData.port} onChange={handleChange} />
        </label>
        <label className="block">
          <span className="text-sm font-medium mb-1.5 block">Sender</span>
          <input className="field" name="sender" value={formData.sender} onChange={handleChange} />
        </label>
        <label className="block">
          <span className="text-sm font-medium mb-1.5 block">Encryption</span>
          <select className="field" name="encryption" value={formData.encryption} onChange={handleChange}>
            <option>No Encryption</option>
            <option>SSL</option>
            <option>TLS</option>
            <option>Start TLS</option>
          </select>
        </label>
        <label className="block">
          <span className="text-sm font-medium mb-1.5 block">Auth method</span>
          <select className="field" name="auth_method" value={formData.auth_method} onChange={handleChange}>
            <option>None</option>
            <option>Login</option>
          </select>
        </label>
        <label className="block">
          <span className="text-sm font-medium mb-1.5 block">Username</span>
          <input className="field" name="username" value={formData.username || ""} onChange={handleChange} />
        </label>
        <label className="block">
          <span className="text-sm font-medium mb-1.5 block">Password</span>
          <input
            className="field"
            type="password"
            name="password"
            value={formData.password || ""}
            onChange={handleChange}
          />
        </label>
        <div className="sm:col-span-2 pt-2">
          <button className="btn btn-accent" type="submit" disabled={sender}>
            {sender ? "Saving…" : "Save SMTP"}
          </button>
        </div>
      </WavePanel>
    </div>
  );
};

export default SMTP;
