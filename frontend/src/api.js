export async function apiFetch(endpoint, options = {}) {
    const token = localStorage.getItem("token");
    const headers = {
        "Content-Type": "application/json",
        ...(options.headers || {})
    };

    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(endpoint, {
        ...options,
        headers
    });

    if (response.status === 401) {
        // Token expired or invalid
        localStorage.clear();
        window.location.href = "/login";
        throw new Error("Unauthorized");
    }

    if (!response.ok) {
        let errorMessage = "API request failed";
        try {
            const errorData = await response.json();
            errorMessage = errorData.detail || errorMessage;
        } catch (e) {}
        throw new Error(errorMessage);
    }

    // 204 No Content (e.g., DELETE) has no JSON body to parse
    if (response.status === 204) return null;
    
    return response.json();
}
