import axios from "axios";

const api = axios.create({
    baseURL: "/api",
    headers: { "Content-Type": "application/json" },
});

// Add a request interceptor to attach JWT token
api.interceptors.request.use((config) => {
    const token = localStorage.getItem("accessToken");
    if (token && config.headers) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// ── Auth ──
export const login = (username: string, password: string) => {
    // FastAPI's OAuth2PasswordRequestForm expects form data
    const formData = new URLSearchParams();
    formData.append("username", username);
    formData.append("password", password);

    return api.post("/auth/login/", formData, {
        headers: { "Content-Type": "application/x-www-form-urlencoded" }
    }).then(res => {
        if (res.data.access) {
            localStorage.setItem("accessToken", res.data.access);
        }
        return res;
    });
};

export const logout = () => {
    localStorage.removeItem("accessToken");
    return api.post("/auth/logout/");
};

// ── Dashboard ──
export const getDashboard = () => api.get("/dashboard/");

// ── Articles ──
export const getArticles = (params?: Record<string, string>) =>
    api.get("/articles/", { params });

export const getArticle = (id: number) => api.get(`/articles/${id}/`);

export const toggleArticleGroup = (articleId: number, groupId: number) =>
    api.post(`/articles/${articleId}/toggle_group/`, { group_id: groupId });

// ── Review Queue ──
export const getReviewQueue = (params?: Record<string, string>) =>
    api.get("/reviews/queue/", { params });

// ── Reviews ──
export const updateReview = (id: number, data: Record<string, unknown>) =>
    api.patch(`/reviews/${id}/`, data);

export const saveArticleReview = (articleId: number, data: Record<string, unknown>) =>
    api.post(`/reviews/article/${articleId}/`, data);

// ── Groups ──
export const getGroups = () => api.get("/groups/");
export const createGroup = (data: Record<string, unknown>) =>
    api.post("/groups/", data);
export const updateGroup = (id: number, data: Record<string, unknown>) =>
    api.patch(`/groups/${id}/`, data);
export const deleteGroup = (id: number) => api.delete(`/groups/${id}/`);

// ── Systems ──
export const getSystems = () => api.get("/systems/");
export const createSystem = (data: Record<string, string>) =>
    api.post("/systems/", data);
export const updateSystem = (id: number, data: Record<string, string>) =>
    api.patch(`/systems/${id}/`, data);
export const deleteSystem = (id: number) => api.delete(`/systems/${id}/`);

// ── Sources ──
export const getSources = () => api.get("/sources/");

// ── Feeds ──
export const fetchFeeds = () => api.post("/feeds/fetch/");
export const reanalyzeArticles = (limit = 20) => api.post(`/feeds/reanalyze/?limit=${limit}`);

// ── Export ──
export const exportReviews = (start?: string, end?: string) =>
    api.get("/export/reviews/", { params: { start, end }, responseType: "blob" });

export default api;
