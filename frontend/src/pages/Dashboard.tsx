import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Wind,
  Sliders,
  CheckCircle2,
  Info,
  LogOut,
  AlertTriangle,
  Clock,
  MapPin,
  ShieldAlert,
  BrainCircuit,
  Activity
} from 'lucide-react';
import {
  Button,
  Card,
  RecommendationHero,
  RecommendationHeroSkeleton,
  PollutantCard,
  TrendChart,
  LocationSelector,
  AQIBadge,
} from '../components';
import {
  fetchHealth,
  fetchAQICurrent,
  fetchAQITrend,
  fetchAgentAdvice
} from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useLocation } from '../context/LocationContext';
import { getPollutantSeverity } from '../utils/pollutant-severity';
import type { HealthProfile, ActivityContext } from '../types';

export const Dashboard: React.FC = () => {
  const { user, healthProfile, logout, setHealthProfile } = useAuth();
  const { selectedLocation } = useLocation();
  const queryClient = useQueryClient();
  const [activity, setActivity] = useState<ActivityContext | undefined>(undefined);

  const handleProfileChange = async (profile: HealthProfile) => {
    await setHealthProfile(profile);
    queryClient.invalidateQueries({ queryKey: ['agentAdvice'] });
    queryClient.invalidateQueries({ queryKey: ['aqiTrend'] });
    queryClient.invalidateQueries({ queryKey: ['compare'] });
    queryClient.invalidateQueries({ queryKey: ['alerts'] });
  };

  // 1. Health check query
  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
  });

  // 2. Current AQI query (coordinate-first cache key)
  const aqiQuery = useQuery({
    queryKey: ['aqiCurrent', selectedLocation.latitude, selectedLocation.longitude, selectedLocation.name],
    queryFn: () => fetchAQICurrent(selectedLocation.name, selectedLocation.latitude, selectedLocation.longitude),
  });

  // 3. Agent advice query (coordinate-first cache key with profile & activity)
  const adviceQuery = useQuery({
    queryKey: ['agentAdvice', selectedLocation.name, healthProfile, selectedLocation.latitude, selectedLocation.longitude, activity],
    queryFn: () => fetchAgentAdvice(selectedLocation.name, healthProfile, selectedLocation.latitude, selectedLocation.longitude, activity),
  });

  // 4. Trend query (coordinate-first cache key with health profile)
  const trendQuery = useQuery({
    queryKey: ['aqiTrend', selectedLocation.name, 30, selectedLocation.latitude, selectedLocation.longitude, healthProfile],
    queryFn: () => fetchAQITrend(selectedLocation.name, 30, selectedLocation.latitude, selectedLocation.longitude, healthProfile),
  });

  const trendPoints = trendQuery.data?.trend || [];
  const isCityError = aqiQuery.isError && !aqiQuery.data;

  // Pollutant data from real API
  const pollutants = aqiQuery.data?.pollutants;
  const dominantPollutantName = (aqiQuery.data?.dominant_pollutant || adviceQuery.data?.dominant_pollutant || 'PM2.5').toUpperCase();
  const observationTimestamp = aqiQuery.data?.timestamp || '';

  const formatTimestamp = (raw: string) => {
    if (!raw) return 'Live observation';
    try {
      const d = new Date(raw);
      if (isNaN(d.getTime())) return raw;
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
    } catch {
      return raw;
    }
  };

  return (
    <div className="space-y-6">
      {/* Context Bar — Clean Frosted Light Navigation with Location & Profile */}
      <header className="rounded-2xl bg-white border border-slateInk/15 p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-clearSky/15 border border-clearSky/30 flex items-center justify-center text-clearSky shadow-xs">
              <Wind className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-display font-bold text-lg text-deepAtmosphere tracking-tight">AirSense Dashboard</h1>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold bg-clearSky/15 text-clearSky border border-clearSky/30">
                  Health Reasoning
                </span>
              </div>
              <p className="text-xs text-slateInk">Context: {user?.email || 'User'}</p>
            </div>
          </div>

          {/* Location & Health Profile Controls */}
          <div className="flex flex-wrap items-center gap-2.5">
            <LocationSelector />

            <div className="flex items-center gap-1.5 bg-mistWhite border border-slateInk/20 rounded-xl px-3 py-1.5 min-h-[38px]">
              <span className="text-[11px] text-slateInk font-sans hidden sm:inline font-medium">Profile:</span>
              <select
                value={healthProfile}
                onChange={(e) => handleProfileChange(e.target.value as HealthProfile)}
                className="bg-transparent text-xs text-deepAtmosphere font-semibold focus:outline-none capitalize cursor-pointer"
                aria-label="Select Health Profile"
              >
                <option value="none">General Population</option>
                <option value="asthma">Asthma / Respiratory</option>
                <option value="elderly">Older Adults</option>
                <option value="child">Child / Pediatric</option>
                <option value="outdoor_worker">Outdoor Worker</option>
              </select>
            </div>

            <Button
              variant="ghost"
              size="sm"
              onClick={logout}
              leftIcon={<LogOut className="w-4 h-4 text-alertRust" />}
              className="text-xs text-slateInk hover:text-alertRust min-h-[38px]"
            >
              Sign Out
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content Sections */}
      <div className="space-y-6">

        {/* Observation Freshness & System Pipeline Status Bar */}
        <div className="flex flex-wrap items-center justify-between p-3.5 rounded-2xl bg-white border border-slateInk/15 shadow-xs text-xs font-mono gap-2">
          <div className="flex items-center gap-2 flex-wrap">
            <div className="flex items-center gap-1.5 text-slateInk">
              <MapPin className="w-3.5 h-3.5 text-clearSky shrink-0" />
              <span>Location: <strong className="text-deepAtmosphere font-sans font-semibold">{selectedLocation.name}{selectedLocation.country ? `, ${selectedLocation.country}` : ''}</strong></span>
              <span className="text-[10px] text-slateInk">({selectedLocation.latitude.toFixed(2)}°, {selectedLocation.longitude.toFixed(2)}°)</span>
            </div>

            {observationTimestamp && (
              <div className="flex items-center gap-1 text-slateInk pl-2 border-l border-slateInk/20">
                <Clock className="w-3.5 h-3.5 text-hazyAmber shrink-0" />
                <span>Observed: <strong className="text-deepAtmosphere">{formatTimestamp(observationTimestamp)}</strong></span>
                {selectedLocation.timezone && <span className="text-[10px] text-slateInk">({selectedLocation.timezone})</span>}
              </div>
            )}
          </div>

          <div className="flex items-center gap-2">
            {healthQuery.isSuccess ? (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[11px] font-medium">
                <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                Live Atmospheric Pipeline Active
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 text-[11px] font-medium">
                <Info className="w-3 h-3 text-amber-600" />
                Syncing Network...
              </span>
            )}
          </div>
        </div>

        {/* ERROR STATE */}
        {isCityError ? (
          <Card className="p-8 text-center space-y-4 border-alertRust/30 bg-red-50/50" variant="light">
            <AlertTriangle className="w-10 h-10 text-alertRust mx-auto" />
            <div>
              <h3 className="font-display font-bold text-lg text-deepAtmosphere">Location Telemetry Temporarily Unavailable</h3>
              <p className="text-xs text-slateInk max-w-md mx-auto mt-1">
                Unable to retrieve real-time atmospheric measurements for "{selectedLocation.name}". Please verify your network connection or select another global location.
              </p>
            </div>
            <div className="flex justify-center pt-2">
              <LocationSelector />
            </div>
          </Card>
        ) : (
          <>
            {/* Activity Context Selector Bar */}
            <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
              <span className="text-slateInk font-sans text-[11px] font-medium shrink-0">What's your plan?</span>
              {[
                { id: undefined, label: 'General / Routine' },
                { id: 'rest' as ActivityContext, label: '🏠 Stay Indoors' },
                { id: 'walk' as ActivityContext, label: '🚶 Walk' },
                { id: 'exercise' as ActivityContext, label: '🏃 Exercise / Run' },
                { id: 'outdoor_work' as ActivityContext, label: '🔨 Work Outdoors' },
              ].map((act) => (
                <button
                  key={act.id || 'default'}
                  onClick={() => setActivity(act.id)}
                  className={`px-3 py-1 rounded-full border text-xs font-medium transition-all shrink-0 cursor-pointer ${
                    activity === act.id
                      ? 'bg-clearSky text-white border-clearSky shadow-xs'
                      : 'bg-white text-slateInk border-slateInk/20 hover:border-slateInk/40 hover:text-deepAtmosphere'
                  }`}
                >
                  {act.label}
                </button>
              ))}
            </div>

            {/* LEVEL 1: Primary AI Health Reasoning Hero Element */}
            <section aria-label="AI Health Guidance">
              {adviceQuery.isLoading || aqiQuery.isLoading ? (
                <RecommendationHeroSkeleton />
              ) : adviceQuery.data ? (
                <RecommendationHero
                  recommendation={adviceQuery.data.recommendation}
                  why={adviceQuery.data.why}
                  sources={adviceQuery.data.sources}
                  aqiValue={adviceQuery.data.aqi_value}
                  aqiCategory={adviceQuery.data.aqi_category}
                  city={selectedLocation.name}
                  usedAiGeneration={adviceQuery.data.used_ai_generation}
                  healthProfile={healthProfile}
                />
              ) : aqiQuery.data ? (
                <RecommendationHero
                  recommendation={`Air quality in ${selectedLocation.name} is currently ${aqiQuery.data.category.toLowerCase()}. Consider standard respiratory precautions if engaging in outdoor activities.`}
                  why="Particulate and gas concentrations are continuously evaluated under WHO and US EPA air quality standards."
                  sources={['WHO Global Air Quality Guidelines (2021)', 'US EPA Air Quality Index Guidance']}
                  aqiValue={aqiQuery.data.aqi}
                  aqiCategory={aqiQuery.data.category}
                  city={selectedLocation.name}
                  usedAiGeneration={true}
                  healthProfile={healthProfile}
                />
              ) : null}
            </section>

            {/* LEVEL 2 & 3: Atmospheric Context & Dominant Pollutant Focus Strip */}
            <section className="grid grid-cols-1 md:grid-cols-3 gap-3.5" aria-label="Atmospheric Context">
              {/* Dominant Pollutant Focus Card */}
              <div className="p-4 rounded-2xl bg-white border border-slateInk/15 shadow-xs flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-amber-500/10 border border-amber-500/25 flex items-center justify-center shrink-0">
                    <ShieldAlert className="w-4.5 h-4.5 text-hazyAmber" />
                  </div>
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slateInk">Key Driver</span>
                    <h3 className="font-display font-bold text-sm text-deepAtmosphere">
                      {dominantPollutantName}
                    </h3>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full text-xs font-mono font-semibold bg-hazyAmber/15 text-hazyAmber border border-hazyAmber/30">
                  Primary Concern
                </span>
              </div>

              {/* AQI Supporting Evidence Card */}
              <div className="p-4 rounded-2xl bg-white border border-slateInk/15 shadow-xs flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-clearSky/10 border border-clearSky/25 flex items-center justify-center shrink-0">
                    <Activity className="w-4.5 h-4.5 text-clearSky" />
                  </div>
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slateInk">Technical AQI</span>
                    <div className="flex items-baseline gap-1.5">
                      <span className="font-mono font-bold text-lg text-deepAtmosphere">
                        {aqiQuery.data?.aqi ?? adviceQuery.data?.aqi_value ?? '—'}
                      </span>
                      <span className="text-xs text-slateInk font-sans font-medium">
                        ({aqiQuery.data?.category ?? adviceQuery.data?.aqi_category ?? 'Moderate'})
                      </span>
                    </div>
                  </div>
                </div>
                {aqiQuery.data && (
                  <AQIBadge aqi={aqiQuery.data.aqi} category={aqiQuery.data.category} size="sm" />
                )}
              </div>

              {/* Health Profile Alignment Card */}
              <div className="p-4 rounded-2xl bg-white border border-slateInk/15 shadow-xs flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-blue-500/10 border border-blue-500/25 flex items-center justify-center shrink-0">
                    <BrainCircuit className="w-4.5 h-4.5 text-blue-600" />
                  </div>
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slateInk">Target Sensitivity</span>
                    <h3 className="font-display font-bold text-sm text-deepAtmosphere capitalize">
                      {healthProfile === 'none' ? 'General Population' : `${healthProfile} Care`}
                    </h3>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full text-xs font-sans font-medium bg-blue-50 text-blue-700 border border-blue-200">
                  Active
                </span>
              </div>
            </section>

            {/* LEVEL 4: Real Pollutant Measurements Grid (Dynamic WHO/EPA Severity) */}
            <section className="space-y-3.5" aria-label="Pollutant Measurements">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Sliders className="w-4 h-4 text-clearSky" />
                  <h2 className="font-display font-semibold text-base text-deepAtmosphere">
                    Pollutant Concentrations & Breakdowns
                  </h2>
                </div>
                {aqiQuery.data && (
                  <span className="text-xs font-mono text-slateInk">Data Source: {aqiQuery.data.data_source}</span>
                )}
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                <PollutantCard
                  name="PM2.5"
                  chemicalFormula="Fine Particles"
                  value={pollutants?.pm2_5 ?? 0}
                  unit="µg/m³"
                  status={getPollutantSeverity('pm2_5', pollutants?.pm2_5).category}
                  description="Alveolar respiratory penetration"
                  isDominant={dominantPollutantName.includes('PM2.5') || dominantPollutantName.includes('PM2_5')}
                />
                <PollutantCard
                  name="PM10"
                  chemicalFormula="Coarse Dust"
                  value={pollutants?.pm10 ?? 0}
                  unit="µg/m³"
                  status={getPollutantSeverity('pm10', pollutants?.pm10).category}
                  description="Inhalable particulate matter"
                  isDominant={dominantPollutantName.includes('PM10')}
                />
                <PollutantCard
                  name="O3"
                  chemicalFormula="Ozone"
                  value={pollutants?.o3 ?? 0}
                  unit="µg/m³"
                  status={getPollutantSeverity('o3', pollutants?.o3).category}
                  description="Photochemical ground ozone"
                  isDominant={dominantPollutantName.includes('O3') || dominantPollutantName.includes('OZONE')}
                />
                <PollutantCard
                  name="NO2"
                  chemicalFormula="Nitrogen Dioxide"
                  value={pollutants?.no2 ?? 0}
                  unit="µg/m³"
                  status={getPollutantSeverity('no2', pollutants?.no2).category}
                  description="Combustion & traffic emissions"
                  isDominant={dominantPollutantName.includes('NO2')}
                />
                <PollutantCard
                  name="SO2"
                  chemicalFormula="Sulfur Dioxide"
                  value={pollutants?.so2 ?? 0}
                  unit="µg/m³"
                  status={getPollutantSeverity('so2', pollutants?.so2).category}
                  description="Industrial sulfur emissions"
                  isDominant={dominantPollutantName.includes('SO2')}
                />
                <PollutantCard
                  name="CO"
                  chemicalFormula="Carbon Monoxide"
                  value={pollutants?.co ?? 0}
                  unit="µg/m³"
                  status={getPollutantSeverity('co', pollutants?.co).category}
                  description="Vehicle combustion byproducts"
                  isDominant={dominantPollutantName.includes('CO') && !dominantPollutantName.includes('PM')}
                />
              </div>
            </section>

            {/* LEVEL 5: Real Historical Telemetry or Honest Initial Logging Notice */}
            <section aria-label="Historical Telemetry">
              {trendPoints.length > 0 ? (
                <TrendChart data={trendPoints} days={30} title={`${selectedLocation.name} — 30-Day AQI Trend & Spikes`} />
              ) : (
                <Card className="p-6 text-center space-y-2 border-slateInk/15 bg-white" variant="light">
                  <div className="w-8 h-8 rounded-full bg-slateInk/10 flex items-center justify-center mx-auto text-slateInk">
                    <Clock className="w-4 h-4" />
                  </div>
                  <h4 className="font-display font-semibold text-sm text-deepAtmosphere">
                    Historical Telemetry Logging for {selectedLocation.name}
                  </h4>
                  <p className="text-xs text-slateInk max-w-md mx-auto leading-relaxed">
                    AirSense records atmospheric observations continuously as you monitor {selectedLocation.name}. Statistical rolling averages and anomaly spike detection will graph here as telemetry builds.
                  </p>
                </Card>
              )}
            </section>
          </>
        )}
      </div>
    </div>
  );
};
