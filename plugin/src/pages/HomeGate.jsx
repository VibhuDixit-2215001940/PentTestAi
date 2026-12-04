import { Navigate } from "react-router-dom";
import ServiceDown from "../components/ServiceDown";

export default function HomeGate({ backendLive }) {
  const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;

  if (!token) {
    window.location.replace("/landing.html");
    return null;
  }
  if (!backendLive) return <ServiceDown />;
  return <Navigate to="/panel" replace />;
}
