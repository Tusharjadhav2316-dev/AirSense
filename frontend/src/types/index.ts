export type HealthProfile = 'none' | 'asthma' | 'elderly' | 'child' | 'outdoor_worker';

export type AQICategory = 
  | 'Good' 
  | 'Moderate' 
  | 'Unhealthy for Sensitive Groups' 
  | 'Unhealthy' 
  | 'Very Unhealthy' 
  | 'Hazardous';

export interface LocationItem {
  name: string;
  admin1?: string;
  country?: string;
  country_code?: string;
  latitude: number;
  longitude: number;
  timezone?: string;
  display_name?: string;
}

export interface PollutantBreakdown {
  pm2_5?: number;
  pm10?: number;
  o3?: number;
  no2?: number;
  so2?: number;
  co?: number;
}

export interface AQICurrentData {
  city: string;
  country?: string;
  latitude: number;
  longitude: number;
  aqi: number;
  category: AQICategory;
  category_color: string;
  category_description: string;
  dominant_pollutant: string;
  pollutants: PollutantBreakdown;
  timestamp: string;
  data_source: string;
}

export interface HourlyForecastPoint {
  timestamp: string;
  aqi: number;
  category: AQICategory;
  category_color: string;
  pm2_5?: number;
  pm10?: number;
  o3?: number;
  no2?: number;
}

export interface AQIForecastResponse {
  city: string;
  country?: string;
  latitude: number;
  longitude: number;
  forecast: HourlyForecastPoint[];
  data_source: string;
}

export interface TrendPoint {
  date: string;
  aqi: number;
  rolling_avg: number;
  is_anomaly: boolean;
  pm25?: number;
  pm10?: number;
  dominant_pollutant?: string;
}

export interface TrendInsight {
  headline: string;
  direction: 'improving' | 'stable' | 'worsening' | 'insufficient_data';
  percentage_change: number;
  absolute_change: number;
  dominant_driver: string;
  health_meaning: string;
  recommended_action: string;
}

export interface TrendSummary {
  average_aqi: number;
  highest_aqi: number;
  highest_aqi_date?: string;
  lowest_aqi?: number;
  lowest_aqi_date?: string;
  anomaly_count: number;
  average_aqi_30d?: number;
  anomaly_count_30d?: number;
  days_in_good_range_30d?: number;
  total_observations?: number;
}

export interface AQITrendResponse {
  city: string;
  days: number;
  trend: TrendPoint[];
  summary: TrendSummary;
  calendar_heatmap?: Array<{
    date: string;
    aqi: number;
    severity_category: string;
  }>;
  insight?: TrendInsight;
  data_available?: boolean;
}

export type ActivityContext = 'rest' | 'walk' | 'exercise' | 'outdoor_work';

export interface AgentAdviceRequest {
  city?: string;
  lat?: number;
  lon?: number;
  health_profile: HealthProfile;
  activity?: ActivityContext;
}

export interface AgentAdviceResponse {
  recommendation: string;
  why: string;
  sources: string[];
  aqi_value: number;
  aqi_category: AQICategory;
  dominant_pollutant: string;
  used_ai_generation: boolean;
  health_profile?: HealthProfile;
  activity?: ActivityContext;
}

export interface ChatMessageItem {
  role: 'user' | 'assistant';
  content: string;
}

export interface ChatRequest {
  city?: string;
  lat?: number;
  lon?: number;
  health_profile: HealthProfile;
  activity?: ActivityContext;
  message: string;
  conversation_history?: ChatMessageItem[];
}

export interface ChatResponse {
  response: string;
  sources: string[];
}

export interface HealthCheckResponse {
  status: string;
  app: string;
  version: string;
}

export interface User {
  id: number;
  email: string;
  health_profile: HealthProfile;
  home_location: string;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface RegisterRequest {
  email: string;
  password: string;
  health_profile: HealthProfile;
  home_location: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface OAuthLoginRequest {
  provider: 'google' | 'apple';
  id_token: string;
  email?: string;
  health_profile?: HealthProfile;
  home_location?: string;
}

export interface LocationCompareItem {
  name: string;
  lat?: number;
  lon?: number;
  country?: string;
}

export interface CityCompareSummary {
  city: string;
  lat?: number;
  lon?: number;
  country?: string;
  aqi_value: number;
  aqi_category: AQICategory;
  dominant_pollutant: string;
  recommendation: string;
  pm25?: number;
  pm10?: number;
  o3?: number;
  no2?: number;
  so2?: number;
  co?: number;
  timestamp?: string;
}

export interface PollutantDifference {
  pollutant: string;
  unit: string;
  city_a_name: string;
  city_a_val: number;
  city_b_name: string;
  city_b_val: number;
  difference: number;
  percentage_difference?: number;
  interpretation: string;
}

export interface CityCompareResponse {
  comparative_insight: string;
  cities_data: CityCompareSummary[];
  winner_city?: string;
  why_explanation?: string;
  health_interpretation?: string;
  recommended_action?: string;
  pollutant_differences?: PollutantDifference[];
}

export interface AlertItem {
  id: string;
  city: string;
  lat?: number;
  lon?: number;
  aqi: number;
  category: AQICategory;
  message: string;
  health_context?: string;
  action?: string;
  threshold?: number;
  difference?: number;
  dominant_pollutant?: string;
  timestamp: string;
  dismissed: boolean;
}

export interface AlertEvaluationStatus {
  city: string;
  lat?: number;
  lon?: number;
  current_aqi: number;
  category: string;
  threshold: number;
  difference: number;
  alert_state: 'healthy' | 'approaching' | 'exceeded' | 'unavailable';
  dominant_pollutant: string;
  timestamp: string;
  health_context: string;
  recommended_action: string;
  data_available: boolean;
}

export interface AlertListResponse {
  alerts: AlertItem[];
  evaluation?: AlertEvaluationStatus;
}
