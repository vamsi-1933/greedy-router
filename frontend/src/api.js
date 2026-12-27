import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || "http://localhost:8000",
});

export const sendChat = (prompt, policy) =>
  api.post("/v1/chat", { prompt, policy }).then((r) => r.data);

export const getLogs = (limit = 50) =>
  api.get(`/v1/logs?limit=${limit}`).then((r) => r.data);

export const getEvalReport = () =>
  api.get("/v1/eval/report").then((r) => r.data);