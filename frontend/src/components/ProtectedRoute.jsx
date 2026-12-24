import { Navigate, Outlet } from "react-router-dom";

function isTokenExpired(token) {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return true;
    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64.padEnd(
      base64.length + ((4 - (base64.length % 4)) % 4),
      "="
    );
    const payload = JSON.parse(atob(padded));
    if (!payload.exp) return false;
    return Date.now() >= payload.exp * 1000;
  } catch {
    return true;
  }
}

function ProtectedRoute() {
  const accessToken = localStorage.getItem("access_token");
  const refreshToken = localStorage.getItem("refresh_token");

  if (!accessToken) {
    return <Navigate to="/login" replace />;
  }

  // Allow entry if access token is valid OR refresh token is still valid
  // (api.js will transparently refresh the access token on the first request).
  const accessValid = !isTokenExpired(accessToken);
  const refreshValid = refreshToken ? !isTokenExpired(refreshToken) : false;

  if (!accessValid && !refreshValid) {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
}

export default ProtectedRoute;
