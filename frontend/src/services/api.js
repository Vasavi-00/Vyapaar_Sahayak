import axios from "axios";

const rawBaseUrl =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/";
export const API_BASE_URL = rawBaseUrl.endsWith("/")
  ? rawBaseUrl
  : `${rawBaseUrl}/`;

const api = axios.create({
  baseURL: API_BASE_URL,
  // Do not set a global Content-Type.
  // Axios handles JSON and browser FormData boundaries automatically.
});

let refreshPromise = null;

function clearTokens() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

function redirectToLogin() {
  if (window.location.pathname !== "/login") {
    window.location.replace("/login");
  }
}

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token");

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    } else {
      delete config.headers.Authorization;
    }

    // Let the browser generate multipart Content-Type and its boundary.
    if (config.data instanceof FormData) {
      delete config.headers["Content-Type"];
    }

    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const statusCode = error.response?.status;
    const requestUrl = originalRequest?.url || "";

    const isAuthEndpoint =
      requestUrl.includes("accounts/login/") ||
      requestUrl.includes("accounts/register/") ||
      requestUrl.includes("accounts/token/refresh/");

    if (
      statusCode !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      isAuthEndpoint
    ) {
      return Promise.reject(error);
    }

    const refreshToken = localStorage.getItem("refresh_token");
    if (!refreshToken) {
      clearTokens();
      redirectToLogin();
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshPromise) {
        refreshPromise = axios
          .post(`${API_BASE_URL}accounts/token/refresh/`, {
            refresh: refreshToken,
          })
          .then((res) => {
            const newAccess = res.data?.access;
            if (!newAccess) {
              throw new Error("Refresh response did not include an access token.");
            }
            localStorage.setItem("access_token", newAccess);
            return newAccess;
          })
          .finally(() => {
            refreshPromise = null;
          });
      }

      const newAccessToken = await refreshPromise;
      originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
      return api(originalRequest);
    } catch (refreshError) {
      clearTokens();
      redirectToLogin();
      return Promise.reject(refreshError);
    }
  }
);

export default api;
