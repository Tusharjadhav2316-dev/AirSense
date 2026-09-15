import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Scale,
  Trash2,
  BrainCircuit,
  MapPin,
  Sliders,
  CheckCircle2,
  ArrowRight,
  TrendingDown,
  Clock
} from 'lucide-react';
import {
  Card,
  AQIBadge,
  PollutantCard,
  SourcesPill,
} from '../components';
import { fetchCompare, fetchAQICurrent, searchLocations } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useLocation } from '../context/LocationContext';
import { getPollutantSeverity } from '../utils/pollutant-severity';
import type { LocationItem } from '../types';

export const ComparePage: React.FC = () => {
  const { healthProfile } = useAuth();
  const { selectedLocation } = useLocation();

  // Locations state: default with selectedLocation + London
  const [locations, setLocations] = useState<LocationItem[]>([
    selectedLocation,
    {
      name: 'London',
      country: 'United Kingdom',
      country_code: 'GB',
      latitude: 51.5074,
      longitude: -0.1278,
      display_name: 'London, United Kingdom'
    }
  ]);

  const [searchInput, setSearchInput] = useState<string>('');
  const [searchResults, setSearchResults] = useState<LocationItem[]>([]);

  // 1. Comparative AI query
  const compareQuery = useQuery({
    queryKey: ['compare', locations.map((l) => `${l.name}:${l.latitude}:${l.longitude}`), healthProfile],
    queryFn: () => fetchCompare(locations, healthProfile),
    enabled: locations.length >= 2,
  });

  // 2. Per-location detailed live atmospheric queries
  const locationAQIQueries = locations.map((loc) =>
    useQuery({
      queryKey: ['aqiCurrent', loc.name, loc.latitude, loc.longitude],
      queryFn: () => fetchAQICurrent(loc.name, loc.latitude, loc.longitude),
    })
  );

  const handleSearchChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setSearchInput(val);
    if (val.trim().length >= 2) {
      try {
        const results = await searchLocations(val);
        setSearchResults(results);
      } catch {
        setSearchResults([]);
      }
    } else {
      setSearchResults([]);
    }
  };

  const handleAddLocation = (loc: LocationItem) => {
    if (locations.length < 3 && !locations.some((l) => l.name.toLowerCase() === loc.name.toLowerCase())) {
      setLocations([...locations, loc]);
      setSearchInput('');
      setSearchResults([]);
    }
  };

  const handleRemoveLocation = (locToRemove: LocationItem) => {
    if (locations.length > 2) {
      setLocations(locations.filter((l) => l.name !== locToRemove.name));
    }
  };

  const compareData = compareQuery.data;

  return (
    <div className="space-y-6">
      {/* Top Header Card */}
      <header className="rounded-2xl bg-white border border-slateInk/15 p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-clearSky/15 border border-clearSky/30 flex items-center justify-center text-clearSky shadow-xs">
              <Scale className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-display font-bold text-lg text-deepAtmosphere tracking-tight">
                Cross-Location Air Comparison
              </h1>
              <p className="text-xs text-slateInk">Side-by-side atmospheric divergence & grounded health insights</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-slateInk font-sans hidden sm:inline font-medium">Health Profile:</span>
            <span className="text-xs font-semibold text-clearSky capitalize px-2.5 py-1 rounded-xl bg-clearSky/15 border border-clearSky/30">
              {healthProfile === 'none' ? 'General' : healthProfile.replace('_', ' ')}
            </span>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <div className="space-y-6">

        {/* 1. TOP AI COMPARATIVE INSIGHT HERO BANNER */}
        <section>
          <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-white via-slate-50 to-blue-50/40 border border-slate-200/80 p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-2 text-clearSky text-xs font-semibold uppercase tracking-wider flex-wrap">
                <div className="flex items-center gap-1.5">
                  <BrainCircuit className="w-4 h-4 text-clearSky" />
                  <span>AI Comparative Health Reasoning</span>
                </div>
                {healthProfile && healthProfile !== 'none' && (
                  <span className="px-2 py-0.5 rounded-full bg-slate-200/80 text-slate-700 text-[10px] font-sans font-medium capitalize">
                    Tailored for {healthProfile.replace('_', ' ')}
                  </span>
                )}
              </div>

              {compareData?.winner_city && (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                  <TrendingDown className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Cleaner Air: <strong>{compareData.winner_city}</strong></span>
                </span>
              )}
            </div>

            {compareQuery.isLoading ? (
              <div className="space-y-2 animate-pulse py-2">
                <div className="h-6 w-5/6 bg-slate-200 rounded-lg" />
                <div className="h-4 w-2/3 bg-slate-100 rounded-md" />
              </div>
            ) : compareData ? (
              <>
                <h2 className="font-display font-bold text-xl md:text-2xl text-deepAtmosphere leading-snug mb-3">
                  "{compareData.comparative_insight}"
                </h2>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4 pt-4 border-t border-slate-200/70 text-xs">
                  <div className="space-y-1">
                    <span className="font-semibold text-slate-500 uppercase tracking-wider text-[10px]">Why Conditions Diverge</span>
                    <p className="text-slate-800 leading-relaxed font-sans">
                      {compareData.why_explanation || 'Atmospheric pollutant concentrations vary according to regional emissions and dispersion.'}
                    </p>
                  </div>

                  <div className="space-y-1">
                    <span className="font-semibold text-slate-500 uppercase tracking-wider text-[10px]">Health Interpretation & Action</span>
                    <p className="text-slate-800 leading-relaxed font-sans">
                      {compareData.health_interpretation || compareData.recommended_action || 'Prioritize outdoor recreational workouts in the location with lower particulate exposure.'}
                    </p>
                  </div>
                </div>
              </>
            ) : null}
          </div>
        </section>

        {/* 2. LOCATION MANAGEMENT BAR */}
        <section className="p-4 rounded-2xl bg-white border border-slate-200 shadow-xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <MapPin className="w-4 h-4 text-clearSky" />
              <span>Active Comparison Locations ({locations.length}/3):</span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {locations.map((loc) => (
                <span
                  key={loc.name}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-clearSky/10 text-clearSky text-xs font-semibold border border-clearSky/25"
                >
                  <span className="text-deepAtmosphere">{loc.name}</span>
                  {loc.country && <span className="text-slate-400 text-[10px]">({loc.country_code || loc.country})</span>}
                  {locations.length > 2 && (
                    <button
                      onClick={() => handleRemoveLocation(loc)}
                      className="ml-1 text-slate-400 hover:text-alertRust cursor-pointer"
                      title="Remove location"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </span>
              ))}
            </div>
          </div>

          {/* Add Global Location Search Input */}
          {locations.length < 3 && (
            <div className="relative pt-1 border-t border-slate-100">
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  placeholder="Search and add global location (e.g. Tokyo, New York, Paris)..."
                  value={searchInput}
                  onChange={handleSearchChange}
                  className="flex-1 px-3 py-1.5 rounded-xl bg-slate-50 border border-slate-200 text-xs text-deepAtmosphere placeholder-slate-400 focus:outline-none focus:border-clearSky focus:bg-white"
                />
              </div>

              {/* Search Dropdown Results */}
              {searchResults.length > 0 && (
                <div className="absolute top-full left-0 right-0 z-40 mt-1 bg-white border border-slate-200 rounded-xl shadow-lg max-h-48 overflow-y-auto">
                  {searchResults.map((res, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleAddLocation(res)}
                      className="w-full text-left px-3 py-2 text-xs hover:bg-clearSky/10 flex items-center justify-between border-b border-slate-100 last:border-0 cursor-pointer"
                    >
                      <div>
                        <strong className="text-deepAtmosphere">{res.name}</strong>
                        {res.admin1 && <span className="text-slate-500">, {res.admin1}</span>}
                        {res.country && <span className="text-slate-400"> ({res.country})</span>}
                      </div>
                      <span className="text-[10px] font-mono text-slate-400">
                        {res.latitude.toFixed(2)}°, {res.longitude.toFixed(2)}°
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>

        {/* 3. KEY POLLUTANT DIFFERENCES SECTION */}
        {compareData?.pollutant_differences && compareData.pollutant_differences.length > 0 && (
          <section className="p-6 rounded-3xl bg-white border border-slate-200 shadow-xs space-y-4">
            <h3 className="font-display font-semibold text-base text-deepAtmosphere flex items-center gap-2">
              <Sliders className="w-4 h-4 text-clearSky" />
              <span>Pollutant Concentration Divergence ({locations[0].name} vs {locations[1].name})</span>
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {compareData.pollutant_differences.map((diff, idx) => (
                <div key={idx} className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-xs text-deepAtmosphere">{diff.pollutant}</span>
                    <span className="font-mono text-xs font-semibold text-clearSky bg-clearSky/10 px-2 py-0.5 rounded-md">
                      Δ {diff.difference} {diff.unit}
                    </span>
                  </div>

                  <div className="flex items-center justify-between text-xs font-mono text-slate-600">
                    <span>{diff.city_a_name}: <strong>{diff.city_a_val}</strong></span>
                    <ArrowRight className="w-3.5 h-3.5 text-slate-300" />
                    <span>{diff.city_b_name}: <strong>{diff.city_b_val}</strong></span>
                  </div>

                  <p className="text-[11px] text-slate-500 font-sans leading-tight">
                    {diff.interpretation}
                  </p>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* 4. SIDE-BY-SIDE LOCATION DETAIL CARDS GRID */}
        <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {locations.map((loc, idx) => {
            const query = locationAQIQueries[idx];
            const compareSummary = compareData?.cities_data.find((c) => c.city.toLowerCase() === loc.name.toLowerCase());
            const pollutants = query?.data?.pollutants;
            const aqiVal = compareSummary?.aqi_value ?? query?.data?.aqi ?? 0;
            const aqiCat = compareSummary?.aqi_category ?? query?.data?.category ?? 'Good';
            const domPol = compareSummary?.dominant_pollutant ?? query?.data?.dominant_pollutant ?? 'PM2.5';
            const timestamp = compareSummary?.timestamp ?? query?.data?.timestamp;

            return (
              <Card key={loc.name} className="p-6 space-y-5 bg-white border-slate-200 shadow-xs hover:border-clearSky/40 transition-all">
                {/* Location Header */}
                <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                  <div>
                    <h3 className="font-display font-bold text-xl text-deepAtmosphere">{loc.name}</h3>
                    <div className="flex items-center gap-1.5 text-xs text-slate-400 font-mono">
                      <span>{loc.latitude.toFixed(2)}°N, {loc.longitude.toFixed(2)}°E</span>
                      {loc.country && <span>· {loc.country}</span>}
                    </div>
                  </div>
                  <AQIBadge aqi={aqiVal} category={aqiCat} size="md" />
                </div>

                {/* Personalized Health Recommendation */}
                <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-2">
                  <div className="flex items-center justify-between text-xs text-clearSky font-medium">
                    <div className="flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Health Recommendation</span>
                    </div>
                    <span className="text-[10px] font-mono text-slate-400 bg-white px-2 py-0.5 rounded-md border border-slate-200">
                      Dominant: {domPol}
                    </span>
                  </div>
                  <p className="text-xs text-slate-700 font-sans leading-relaxed">
                    {compareSummary?.recommendation ||
                      `Air quality in ${loc.name} is currently evaluated against WHO and EPA guidelines.`}
                  </p>
                </div>

                {/* Pollutants Breakdown */}
                <div className="space-y-3 pt-1">
                  <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                    <Sliders className="w-3.5 h-3.5 text-clearSky" />
                    Key Pollutants
                  </h4>

                  <div className="grid grid-cols-2 gap-2">
                    <PollutantCard
                      name="PM2.5"
                      chemicalFormula="Fine"
                      value={pollutants?.pm2_5 ?? compareSummary?.pm25 ?? 0}
                      unit="µg/m³"
                      status={getPollutantSeverity('pm2_5', pollutants?.pm2_5 ?? compareSummary?.pm25).category}
                    />
                    <PollutantCard
                      name="PM10"
                      chemicalFormula="Dust"
                      value={pollutants?.pm10 ?? compareSummary?.pm10 ?? 0}
                      unit="µg/m³"
                      status={getPollutantSeverity('pm10', pollutants?.pm10 ?? compareSummary?.pm10).category}
                    />
                    <PollutantCard
                      name="O3"
                      chemicalFormula="Ozone"
                      value={pollutants?.o3 ?? compareSummary?.o3 ?? 0}
                      unit="µg/m³"
                      status={getPollutantSeverity('o3', pollutants?.o3 ?? compareSummary?.o3).category}
                    />
                    <PollutantCard
                      name="NO2"
                      chemicalFormula="Nitrogen"
                      value={pollutants?.no2 ?? compareSummary?.no2 ?? 0}
                      unit="µg/m³"
                      status={getPollutantSeverity('no2', pollutants?.no2 ?? compareSummary?.no2).category}
                    />
                  </div>
                </div>

                {/* Timestamp footer */}
                {timestamp && (
                  <div className="flex items-center gap-1.5 text-[11px] text-slate-400 font-mono pt-2 border-t border-slate-100">
                    <Clock className="w-3.5 h-3.5" />
                    <span>Observation: {new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                  </div>
                )}
              </Card>
            );
          })}
        </section>

        {/* 5. PROVENANCE FOOTER */}
        <section className="pt-2">
          <SourcesPill sources={['Open-Meteo Atmospheric Telemetry', 'WHO Global Air Quality Guidelines (2021)', 'US EPA Technical Guidance']} />
        </section>
      </div>
    </div>
  );
};
