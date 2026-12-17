const BACKEND_URL = (process.env.BACKEND_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export interface ApiResult<T = any> {
  ok: boolean;
  status: number;
  data: T;
  errorMessage?: string;
}

export async function apiRequest<T = any>(
  path: string,
  options: {
    method?: string;
    token?: string | null;
    body?: unknown;
  } = {}
): Promise<ApiResult<T>> {
  const headers: Record<string, string> = {
    Accept: "application/json",
  };
  if (options.token) {
    headers["Authorization"] = `Bearer ${options.token}`;
  }
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  try {
    const res = await fetch(`${BACKEND_URL}/api/v1${path}`, {
      method: options.method ?? "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg =
        (data as any)?.detail ??
        (data as any)?.error?.message ??
        `Erro HTTP ${res.status}`;
      return { ok: false, status: res.status, data, errorMessage: String(msg) };
    }
    return { ok: true, status: res.status, data };
  } catch (err) {
    return {
      ok: false,
      status: 503,
      data: {} as T,
      errorMessage: "Backend indisponível no momento. Verifique se a API FastAPI está rodando.",
    };
  }
}
