import React, { useState, useEffect } from 'react';
import { useNavigate } from "react-router-dom";
import { DotLottieReact } from '@lottiefiles/dotlottie-react';
import { Typewriter } from "react-simple-typewriter";


function Premium({ show = true }) {
  const [visible, setVisible] = useState(show);
  const navigate = useNavigate();

   function handleHelp() {
    navigate("/panel/helpcenter&faq");
  }

  useEffect(() => {
    if (!show) {
      const timer = setTimeout(() => setVisible(false), 1000); // match animation duration
      return () => clearTimeout(timer);
    } else {
      setVisible(true);
    }
  }, [show]);

  if (!visible) return null;

  return (
    <div
      className={`absolute inset-0  z-30 flex items-center justify-center 
      bg-black/40 backdrop-blur-sm rounded-xl
      animate__animated ${show ? 'animate__bounceInUp' : 'animate__bounceOutDown'}`}
    >
     <a href="/panel/helpcenter&faq" ><p className='bg-[#990099] major-mono pt-2 pb-4 px-11 rounded-xl text-white text-3xl font-semibold '>Premium</p></a>
{/* <div className="h-50 w-50 cursor-pointer"> 
  <DotLottieReact
    src="https://lottie.host/5498e505-b1a5-4c64-be5f-d1f2ab4ad144/CAAJc81VBo.lottie"
    loop
    autoplay
    className="w-full h-full object-contain" // make it fill parent
  />
</div> */}

       {/* <a href="/panel/helpcenter&faq"> */}
      
            {/* </a> */}
      {/* <div className="flex justify-center items-center h-[452px] w-full backdrop-blur-lg rounded-xl  text-center"> */}
        {/* <a href="/panel/helpcenter&faq"
        >
          <div className="w-26 h-50">
            <DotLottieReact
              src="https://lottie.host/5498e505-b1a5-4c64-be5f-d1f2ab4ad144/CAAJc81VBo.lottie"

              loop
              className='w-30 h-30'
              autoplay
            />
          </div>
        </a> */}
        {/* <h2 className="text-white text-xl font-bold">Premium</h2> */}
        {/* <h3 className="text-lg font-semibold text-green-400 font-mono">
                             <Typewriter words={["Premium"]} typeSpeed={100} cursor cursorStyle="_" />
                           </h3> */}
      {/* </div> */}
    </div>
  );
}

export default Premium;
