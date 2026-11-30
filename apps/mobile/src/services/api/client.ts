import axios, { AxiosError } from "axios";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { secureStore } from "../../storage/secureStore";

// ── Auto-logout callback ───────────────────────────────────────────────────────
// AuthContext registers a callback so the interceptor can force logout on 401.
let _onUnauthorized: (() => void) | null = null;
export function setOnUnauthorized(cb: () => void) {
  _onUnauthorized = cb;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status = 0,
    public code = "UNKNOWN_ERROR",
    public details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }

  get status_code() {
    return this.status;
  }

  // Compatibilidade com consumidores do envelope anterior.
  get error() {
    return {
      code: this.code,
      message: this.message,
      status_code: this.status,
      details: this.details,
    };
  }
}

function object(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === "object"
    ? (value as Record<string, unknown>)
    : {};
}

export function normalizeApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;

  if (!axios.isAxiosError(error)) {
    return new ApiError(
      error instanceof Error
        ? error.message
        : "Não foi possível concluir a operação.",
    );
  }

  if (!error.response) {
    return new ApiError(
      "Não foi possível conectar ao servidor. Verifique sua conexão.",
      0,
      "NETWORK_ERROR",
    );
  }

  const body = object(error.response.data);
  const nested = object(body.error);
  const detail = object(body.detail);

  const payload = Object.keys(nested).length
    ? nested
    : Object.keys(detail).length
      ? detail
      : body;

  const message =
    typeof payload.message === "string"
      ? payload.message
      : typeof body.detail === "string"
        ? body.detail
        : error.response.status === 401
          ? "Faça login para continuar."
          : error.response.status === 422
            ? "Confira os campos informados."
            : `Não foi possível concluir a operação (HTTP ${error.response.status}).`;

  return new ApiError(
    message,
    error.response.status,
    typeof payload.code === "string"
      ? payload.code
      : "HTTP_ERROR",
    payload.details ?? body.detail,
  );
}

const DEVICE_KEY = "@protegela:device_id";
const API_BASE_URL_KEY = "@protegela:api_base_url";
const DEFAULT_API_BASE_URL =
  process.env.EXPO_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

let apiBaseUrlPromise: Promise<string | null> | null = null;

export function getDefaultApiBaseUrl(): string {
  return DEFAULT_API_BASE_URL;
}

export function normalizeApiBaseUrl(rawUrl: string): string {
  const trimmed = rawUrl.trim().replace(/\/+$/, "");
  if (!trimmed) return DEFAULT_API_BASE_URL;
  return /\/api\/v1$/i.test(trimmed) ? trimmed : `${trimmed}/api/v1`;
}

export async function getEffectiveApiBaseUrl(): Promise<string> {
  const saved = await AsyncStorage.getItem(API_BASE_URL_KEY).catch(() => null);
  if (saved && saved.trim()) {
    return normalizeApiBaseUrl(saved);
  }
  return DEFAULT_API_BASE_URL;
}

export async function setCustomApiBaseUrl(rawUrl: string): Promise<string> {
  const normalized = normalizeApiBaseUrl(rawUrl);
  await AsyncStorage.setItem(API_BASE_URL_KEY, normalized);
  apiBaseUrlPromise = Promise.resolve(normalized);
  apiClient.defaults.baseURL = normalized;
  return normalized;
}

export async function resetCustomApiBaseUrl(): Promise<string> {
  await AsyncStorage.removeItem(API_BASE_URL_KEY);
  apiBaseUrlPromise = Promise.resolve(null);
  apiClient.defaults.baseURL = DEFAULT_API_BASE_URL;
  return DEFAULT_API_BASE_URL;
}

const UUID4 =
  /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

let devicePromise: Promise<string> | null = null;

// Este ID identifica o dispositivo para rate limit.
// Ele não substitui a autenticação.
function makeDeviceId() {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(
    /[xy]/g,
    (token) => {
      const value = Math.floor(Math.random() * 16);

      return (
        token === "x" ? value : (value & 3) | 8
      ).toString(16);
    },
  );
}

export function getOrCreateDeviceId(): Promise<string> {
  if (!devicePromise) {
    devicePromise = (async () => {
      const existing = await AsyncStorage.getItem(DEVICE_KEY);

      if (existing && UUID4.test(existing)) return existing;

      const id = makeDeviceId();
      await AsyncStorage.setItem(DEVICE_KEY, id);

      return id;
    })().catch((error) => {
      devicePromise = null;
      throw error;
    });
  }

  return devicePromise;
}

export async function requireAccessToken() {
  const token = await secureStore.getAccessToken();

  if (!token) {
    throw new ApiError(
      "Faça login para continuar.",
      401,
      "UNAUTHORIZED",
    );
  }
}

export const apiClient = axios.create({
  baseURL: DEFAULT_API_BASE_URL,
  timeout: 25000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
    "ngrok-skip-browser-warning": "true",
  },
});

apiClient.interceptors.request.use(async (config) => {
  if (!apiBaseUrlPromise) {
    apiBaseUrlPromise = AsyncStorage.getItem(API_BASE_URL_KEY).catch(
      () => null,
    );
  }
  const savedBaseUrl = await apiBaseUrlPromise;
  if (savedBaseUrl && savedBaseUrl.trim()) {
    const normalized = normalizeApiBaseUrl(savedBaseUrl);
    apiClient.defaults.baseURL = normalized;
    config.baseURL = normalized;
  }

  const token = await secureStore
    .getAccessToken()
    .catch(() => null);

  if (token) {
    config.headers.set("Authorization", `Bearer ${token}`);
  }

  try {
    config.headers.set(
      "X-Device-Id",
      await getOrCreateDeviceId(),
    );
  } catch {
    const isCreatingReport =
      config.method?.toLowerCase() === "post" &&
      config.url?.replace(/\/$/, "") === "/reports";

    if (isCreatingReport) {
      throw new ApiError(
        "Não foi possível identificar o dispositivo para publicar.",
        0,
        "DEVICE_ID_UNAVAILABLE",
      );
    }
  }

  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (axios.isCancel(error)) {
      return Promise.reject(error);
    }

    // Auto-logout quando há token salvo mas o servidor retorna 401
    if (error.response?.status === 401) {
      void secureStore.getAccessToken().then((token) => {
        if (token && _onUnauthorized) {
          _onUnauthorized();
        }
      });
    }

    return Promise.reject(normalizeApiError(error));
  },
);