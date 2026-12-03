import React, { useEffect, useState } from "react";
import polygon1 from '../assets/polygon3.svg';
import polygon2 from '../assets/polygon4.svg';
import { getAPI, postAPI } from "../caller/axiosUrls";
import toast from "react-hot-toast";

const SMTP = () => {
  const [sender, setSender] = useState(false);
  const [formData, setFormData] = useState({
    host: "",
    port: "",
    sender: "",
    encryption: "Please select an option",
    auth_method: "Please select an option",
    username: "",
    password: "",
  });

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const getSMTP = async () => {
    if (sender) return;
    else setSender(true);

    try {
      const response = await getAPI('/smtp/', formData);
      if(response){
        setFormData({
          host: response.host,
          port: response.port,
          sender: response.sender,
          encryption: response.encryption,
          auth_method: response.auth_method,
          username: response.username,
          password: response.password,
        })
      }
     
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (formData.auth_method === "Login" && (!formData.username || !formData.password)) {
      toast('"Login" auth method requires "Username" and "Password"', {
        icon: '⚠️',
      });
      return;
    }

    if (sender) return;
    else setSender(true);

    try {
      const response = await postAPI('/smtp/', formData);
      toast.success(response.message);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSender(false);
    }
  };

  useEffect(() => {
    getSMTP();
  }, [])

  return (
    <div className="overflow-hidden h-full w-full flex justify-center items-center text-white">
      
      {/* Background Polygons */}
      {/* <img
        src={polygon1}
        alt="Polygon 1"
        className="slow-spin absolute top-[-50px] left-[-40px] w-[250px] h-[250px] transform rotate-[15deg] opacity-30 z-0"
      />
      <img
        src={polygon2}
        alt="Polygon 2"
        className="absolute bottom-[-300px] right-[-100px] w-[500px] h-[500px] transform rotate-[-20deg] opacity-40 z-0"
      /> */}

      <div className="relative z-10 w-[80%] animate__animated animate__fadeIn">
        <h2 className="text-center w-[40%] mx-auto rounded-lg bg-neutral-900 py-2 px-6 text-3xl font-semibold">SMTP Configuration</h2>
        {/* <hr className="w-[40%] mx-auto border-t-4 border-black mb-6 mt-3" /> */}

        <form onSubmit={handleSubmit} className="space-y-4 text-black">
          {/* Host and Port Side by Side */}
          <div className="grid grid-cols-2 gap-4 my-[2rem]">
            <div>
              <p className='block text-xs font-medium text-white'>Host</p>
              <input disabled={sender} type="text" name="host" onChange={handleChange} value={formData.host} placeholder="Host"
                className='w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-black' />
            </div>
            <div>
              <p className='block text-xs font-medium text-white'>Port</p>
              <input disabled={sender} min="0" type="number" name="port" onChange={handleChange} value={formData.port} placeholder="Port"
                className='w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-black' />
            </div>
          </div>

          {/* Sender and Encryption Side by Side */}
          <div className="grid grid-cols-2 gap-4  my-[2rem]">
            <div>
              <p className='block text-xs font-medium text-white'>From (Sender)</p>
              <input disabled={sender} type="email" name="sender" onChange={handleChange} value={formData.sender} placeholder="Sender Email Address"
                className='w-full p-2 mt-1 border  border-black rounded-lg focus:ring focus:ring-black placeholder:text-black' />
            </div>
            <div>
              <p className='block text-xs font-medium text-white'>Encryption</p>
              <select disabled={sender} name="encryption" onChange={handleChange} value={formData.encryption} placeholder="Encryption"
                className=' rounded-lg border text-black  text-[13px] p-[0.6rem] mt-1 w-full focus:outline-none'>
                <option value="Please select an option" disabled className="text-black">Please select an option</option>
                <option value="No Encryption">No Encryption</option>
                <option value="SSL">SSL</option>
                <option value="TLS">TLS</option>
                <option value="Start TLS">Start TLS</option>
              </select>
            </div>
          </div>

          {/* Auth Method Full Width */}
          <div className="">
            <p className='block text-xs font-medium text-white mt-[1.5rem]'>Auth Method</p>
            <select disabled={sender} name="auth_method" onChange={handleChange} value={formData.auth_method} placeholder="Auth Method"
              className='rounded-lg text-black border border-black text-[13px] p-[0.6rem] mt-1 w-full focus:outline-none '>
              <option value="Please select an option" disabled>Please select an option</option>
              <option value="Login">Login</option>
              <option value="None">None</option>
            </select>
          </div>

          {/* Username and Password Side by Side (Conditional) */}
          {formData.auth_method === "Login" && (
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className='block text-xs font-medium text-white'>Username</p>
                <input disabled={sender} type="text" name="username" onChange={handleChange} value={formData.username}  placeholder="Username"
                  className='w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-black' />
              </div>
              <div>
                <p className='block text-xs font-medium text-white'>Password</p>
                <input disabled={sender} type="password" name="password" onChange={handleChange} value={formData.password} placeholder="Password"
                  className='w-full p-2 mt-1 border border-black rounded-lg focus:ring focus:ring-black placeholder:text-black' />
              </div>
            </div>
          )}

          {/* Submit Button */}
          <div className="mx-auto flex w-full justify-center">
            <button disabled={sender} className='custom-btn_multicolor !min-h-[20px] !px-[35px] !self-center !mt-[20px] !text-[15px] !rounded-[85.5px] !py-[15px] !w-[210px]'>
              Save Changes
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default SMTP;
