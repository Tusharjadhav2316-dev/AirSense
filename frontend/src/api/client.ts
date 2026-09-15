import type {
  AQICurrentData,
  AQIForecastResponse,
  AQITrendResponse,
  AgentAdviceResponse,
  ChatResponse,
  HealthCheckResponse,
  HealthProfile,
  ChatMessageItem,
  AuthTokenResponse,
  RegisterRequest,
  LoginRequest,
  OAuthLoginRequest,
  User,
  CityCompareResponse,
  AlertListResponse,
  LocationItem,
  ActivityContext,
} from '../types';

const PROD_DEFAULT_URL = 'https://backend-two-blush-37.vercel.app';
const DEV_DEFAULT_URL = 'http://localhost:8000';

const API_BASE_URL =
  import.meta.env.BACKEND_URL ||
  import.meta.env.VITE_BACKEND_URL ||
  import.meta.env.VITE_SERVER_URL ||
  import.meta.env.VITE_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.PROD ? PROD_DEFAULT_URL : DEV_DEFAULT_URL);

/**
 * Executes fetch with a bounded timeout using AbortController.
 */
async function fetchWithTimeout(url: string, options: RequestInit = {}, timeoutMs: number = 15000): Promise<Response> {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
    });
    return response;
  } catch (err: any) {
    if (err.name === 'AbortError') {
      throw new Error('Request timed out. Please check your network connection.');
    }
    throw err;
  } finally {
    clearTimeout(id);
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorMessage = `API error: ${response.status}`;
    try {
      const errorData = await response.json();
      if (errorData && typeof errorData.detail === 'string') {
        errorMessage = errorData.detail;
      } else if (errorData && Array.isArray(errorData.detail)) {
        errorMessage = errorData.detail.map((d: any) => d.msg || JSON.stringify(d)).join('; ');
      }
    } catch {
      errorMessage = response.statusText || errorMessage;
    }
    throw new Error(errorMessage);
  }
  return response.json();
}


/**
 * Health check endpoint
 */
export async function fetchHealth(): Promise<HealthCheckResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/health`);
  return handleResponse<HealthCheckResponse>(res);
}

/**
 * Search global locations via backend Open-Meteo geocoding proxy
 */
export async function searchLocations(query: string): Promise<LocationItem[]> {
  const clean = query.trim();
  if (!clean || clean.length < 2) return [];
  const res = await fetchWithTimeout(`${API_BASE_URL}/aqi/locations?q=${encodeURIComponent(clean)}`);
  return handleResponse<LocationItem[]>(res);
}

/**
 * Register a new user
 */
export async function registerUser(payload: RegisterRequest): Promise<AuthTokenResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleResponse<AuthTokenResponse>(res);
}

/**
 * Login user
 */
export async function loginUser(payload: LoginRequest): Promise<AuthTokenResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleResponse<AuthTokenResponse>(res);
}

/**
 * OAuth Login or Register user (Google or Apple)
 */
export async function oauthLoginUser(payload: OAuthLoginRequest): Promise<AuthTokenResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/auth/oauth`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleResponse<AuthTokenResponse>(res);
}

/**
 * Get current user details from JWT token
 */
export async function getCurrentUser(token: string): Promise<User> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return handleResponse<User>(res);
}

/**
 * Update authenticated user's health profile and/or home location
 */
export async function updateUserProfile(
  token: string,
  payload: { health_profile?: HealthProfile; home_location?: string }
): Promise<User> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/auth/profile`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
  return handleResponse<User>(res);
}

/**
 * Fetch live or cached AQI reading for a city or coordinates
 */
export async function fetchAQICurrent(
  city?: string,
  lat?: number,
  lon?: number
): Promise<AQICurrentData> {
  const params = new URLSearchParams();
  if (city) params.append('city', city);
  if (lat !== undefined && lon !== undefined) {
    params.append('lat', lat.toString());
    params.append('lon', lon.toString());
  }
  const res = await fetchWithTimeout(`${API_BASE_URL}/aqi/current?${params.toString()}`);
  return handleResponse<AQICurrentData>(res);
}

/**
 * Fetch 24-48h hourly AQI forecast for a city or coordinates
 */
export async function fetchAQIForecast(
  city?: string,
  lat?: number,
  lon?: number
): Promise<AQIForecastResponse> {
  const params = new URLSearchParams();
  if (city) params.append('city', city);
  if (lat !== undefined && lon !== undefined) {
    params.append('lat', lat.toString());
    params.append('lon', lon.toString());
  }
  const res = await fetchWithTimeout(`${API_BASE_URL}/aqi/forecast?${params.toString()}`);
  return handleResponse<AQIForecastResponse>(res);
}

/**
 * Fetch historical AQI trend with rolling average, driver detection, and health reasoning
 */
export async function fetchAQITrend(
  city?: string,
  days: number = 30,
  lat?: number,
  lon?: number,
  healthProfile: HealthProfile = 'none'
): Promise<AQITrendResponse> {
  const params = new URLSearchParams();
  if (city) params.append('city', city);
  params.append('days', days.toString());
  if (lat !== undefined && lon !== undefined) {
    params.append('lat', lat.toString());
    params.append('lon', lon.toString());
  }
  params.append('health_profile', healthProfile);
  const res = await fetchWithTimeout(`${API_BASE_URL}/aqi/trend?${params.toString()}`);
  return handleResponse<AQITrendResponse>(res);
}

/**
 * Fetch personalized WHO/EPA grounded AI recommendation for a city/coordinates + health profile + optional activity
 */
export async function fetchAgentAdvice(
  city?: string,
  healthProfile: HealthProfile = 'none',
  lat?: number,
  lon?: number,
  activity?: ActivityContext
): Promise<AgentAdviceResponse> {
  const body: Record<string, any> = { health_profile: healthProfile };
  if (city) body.city = city;
  if (lat !== undefined && lon !== undefined) {
    body.lat = lat;
    body.lon = lon;
  }
  if (activity) {
    body.activity = activity;
  }
  const res = await fetchWithTimeout(`${API_BASE_URL}/agent/advice`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return handleResponse<AgentAdviceResponse>(res);
}

/**
 * Send conversational question to RAG-grounded chat endpoint
 */
export async function sendChatMessage(
  city: string,
  healthProfile: HealthProfile,
  message: string,
  history: ChatMessageItem[] = [],
  lat?: number,
  lon?: number,
  activity?: ActivityContext
): Promise<ChatResponse> {
  const body: Record<string, any> = {
    city,
    health_profile: healthProfile,
    message,
    conversation_history: history,
  };
  if (lat !== undefined && lon !== undefined) {
    body.lat = lat;
    body.lon = lon;
  }
  if (activity) {
    body.activity = activity;
  }
  const res = await fetchWithTimeout(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return handleResponse<ChatResponse>(res);
}

/**
 * Fetch comparative AI health insight and per-city summaries for 2-3 locations
 */
export async function fetchCompare(
  locations: Array<string | LocationItem>,
  healthProfile: HealthProfile = 'none'
): Promise<CityCompareResponse> {
  const payload: Record<string, any> = { health_profile: healthProfile };
  
  if (locations.length > 0 && typeof locations[0] === 'object') {
    payload.locations = (locations as LocationItem[]).map((loc) => ({
      name: loc.name,
      lat: loc.latitude,
      lon: loc.longitude,
      country: loc.country,
    }));
  } else {
    payload.cities = locations as string[];
  }

  const res = await fetchWithTimeout(`${API_BASE_URL}/agent/compare`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleResponse<CityCompareResponse>(res);
}

/**
 * Fetch active air quality threshold alerts and real-time evaluation status
 */
export async function fetchAlerts(
  city?: string,
  lat?: number,
  lon?: number,
  threshold: number = 100,
  healthProfile: HealthProfile = 'none'
): Promise<AlertListResponse> {
  const params = new URLSearchParams();
  if (city) params.append('city', city);
  if (lat !== undefined && lon !== undefined) {
    params.append('lat', lat.toString());
    params.append('lon', lon.toString());
  }
  params.append('threshold', threshold.toString());
  params.append('health_profile', healthProfile);
  const res = await fetchWithTimeout(`${API_BASE_URL}/alerts?${params.toString()}`);
  return handleResponse<AlertListResponse>(res);
}

/**
 * Dismiss a specific threshold alert by ID
 */
export async function dismissAlert(alertId: string): Promise<{ status: string; message: string }> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/alerts/${alertId}`, {
    method: 'DELETE',
  });
  return handleResponse<{ status: string; message: string }>(res);
}

