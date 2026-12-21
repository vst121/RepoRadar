import type {
  RepositoryDashboard,
  RepositoryPage,
} from "@/types/github";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  if (!response.ok) {
    const responseText = await response.text();
    let message = `Request failed with status ${response.status}.`;
    if (responseText) {
      try {
        const payload: unknown = JSON.parse(responseText);
        if (
          typeof payload === "object" &&
          payload !== null &&
          "detail" in payload &&
          typeof payload.detail === "string"
        ) {
          message = payload.detail;
        }
      } catch {
        message = `Request failed with status ${response.status}.`;
      }
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export function getOwnerRepositories(
  owner: string,
  page: number,
  sort: "updated" | "name",
): Promise<RepositoryPage> {
  const query = new URLSearchParams({
    page: String(page),
    per_page: "30",
    sort,
    direction: sort === "name" ? "asc" : "desc",
  });
  return request<RepositoryPage>(
    `/api/v1/owners/${encodeURIComponent(owner)}/repositories?${query}`,
  );
}

export function getRepositoryDashboard(
  owner: string,
  repository: string,
): Promise<RepositoryDashboard> {
  return request<RepositoryDashboard>(
    `/api/v1/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repository)}`,
  );
}
