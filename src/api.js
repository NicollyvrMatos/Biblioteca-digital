const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);
  if (!response.ok) {
    let message = "Não foi possível concluir a solicitação.";
    try {
      const data = await response.json();
      message = data.detail || message;
    } catch {}
    throw new Error(message);
  }
  if (response.status === 204) return null;
  return response.json();
}

export const getWorks = () => request("/api/works");
export const getWork = (id) => request(`/api/works/${id}`);

export async function createWork(formData, adminToken) {
  return request("/api/works", {
    method: "POST",
    headers: { "X-Admin-Token": adminToken },
    body: formData
  });
}

export async function deleteWork(id, adminToken) {
  return request(`/api/works/${id}`, {
    method: "DELETE",
    headers: { "X-Admin-Token": adminToken }
  });
}
