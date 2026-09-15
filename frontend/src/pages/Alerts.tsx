import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Bell,
  AlertTriangle,
  CheckCircle2,
  Trash2,
  Sliders,
  ShieldAlert,
  MapPin,
  Clock,
  Compass,
  Search,
  ShieldCheck
} from 'lucide-react';
import {
  Button,
  Card,
  AQIBadge,
  SourcesPill,
} from '../components';
import { fetchAlerts, dismissAlert, searchLocations } from '../api/client';
import { useLocation } from '../context/LocationContext';
import { useAuth } from '../context/AuthContext';
import type { LocationItem } from '../types';

export const AlertsPage: React.FC = () => {
  const { alertMonitoringLocation, homeLocation, selectedLocation, setAlertMonitoringLocation } = useLocation();
  const { healthProfile } = useAuth();
  const queryClient = useQueryClient();
  const [thresholdAQI, setThresholdAQI] = useState<number>(100);

  // Search state for independent alert monitoring location selector
  const [isChangingLocation, setIsChangingLocation] = useState<boolean>(false);
  const [locationSearch, setLocationSearch] = useState<string>('');
  const [searchResults, setSearchResults] = useState<LocationItem[]>([]);

  // Query active threshold alerts & live evaluation against alertMonitoringLocation
  const alertsQuery = useQuery({
    queryKey: [
      'alerts',
      alertMonitoringLocation.name,
      alertMonitoringLocation.latitude,
      alertMonitoringLocation.longitude,
      thresholdAQI,
      healthProfile
    ],
    queryFn: () =>
      fetchAlerts(
        alertMonitoringLocation.name,
        alertMonitoringLocation.latitude,
        alertMonitoringLocation.longitude,
        thresholdAQI,
        healthProfile
      ),
  });

  // Dismiss alert mutation
  const dismissMutation = useMutation({
    mutationFn: (alertId: string) => dismissAlert(alertId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
  });

  const alerts = alertsQuery.data?.alerts || [];
  const evaluation = alertsQuery.data?.evaluation;

  const handleLocationSearch = async (val: string) => {
    setLocationSearch(val);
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

  const handleSelectMonitoringLocation = (loc: LocationItem) => {
    setAlertMonitoringLocation(loc);
    setIsChangingLocation(false);
    setLocationSearch('');
    setSearchResults([]);
  };

  return (
    <div className="space-y-6">
      {/* Top Header Card */}
      <header className="rounded-2xl bg-white border border-slateInk/15 p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-alertRust/15 border border-alertRust/30 flex items-center justify-center text-alertRust shadow-xs">
              <Bell className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-display font-bold text-lg text-deepAtmosphere tracking-tight">
                Air Quality Threshold Alerts
              </h1>
              <p className="text-xs text-slateInk">Real-time warning engine for monitored locations</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className={`px-3 py-1 rounded-full text-xs font-mono font-semibold border ${
              alerts.length > 0
                ? 'bg-red-50 text-alertRust border-red-200'
                : 'bg-emerald-50 text-emerald-700 border-emerald-200'
            }`}>
              {alerts.length} Active Alert{alerts.length === 1 ? '' : 's'}
            </span>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <div className="space-y-6">

        {/* 1. INDEPENDENT ALERT MONITORING LOCATION STATUS CARD */}
        <div className="p-5 rounded-3xl bg-white border border-slate-200 shadow-xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-xl bg-clearSky/10 flex items-center justify-center text-clearSky">
                <Compass className="w-4 h-4" />
              </div>
              <div>
                <span className="text-xs text-slate-400 uppercase tracking-wider font-semibold">Active Alert Monitoring Location</span>
                <div className="flex items-center gap-2 flex-wrap">
                  <h3 className="font-display font-bold text-base text-deepAtmosphere">
                    {alertMonitoringLocation.name}{alertMonitoringLocation.country ? `, ${alertMonitoringLocation.country}` : ''}
                  </h3>
                  <span className="text-[11px] font-mono text-slate-400">
                    ({alertMonitoringLocation.latitude.toFixed(2)}°N, {alertMonitoringLocation.longitude.toFixed(2)}°E)
                  </span>
                  {healthProfile && healthProfile !== 'none' && (
                    <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 text-[10px] font-sans font-medium capitalize">
                      Context: {healthProfile.replace('_', ' ')}
                    </span>
                  )}
                </div>
              </div>
            </div>

            <Button
              variant="secondary"
              size="sm"
              onClick={() => setIsChangingLocation(!isChangingLocation)}
            >
              {isChangingLocation ? 'Cancel' : 'Change Location'}
            </Button>
          </div>

          {/* Location Search Dropdown Drawer */}
          {isChangingLocation && (
            <div className="pt-3 border-t border-slate-100 space-y-2">
              <div className="relative">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  placeholder="Search global city for alert monitoring (e.g. London, Tokyo, Sydney)..."
                  value={locationSearch}
                  onChange={(e) => handleLocationSearch(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs text-deepAtmosphere placeholder-slate-400 focus:outline-none focus:border-clearSky focus:bg-white"
                />
              </div>

              {searchResults.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-xl shadow-lg max-h-48 overflow-y-auto">
                  {searchResults.map((loc, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSelectMonitoringLocation(loc)}
                      className="w-full text-left px-3 py-2 text-xs hover:bg-clearSky/10 flex items-center justify-between border-b border-slate-100 last:border-0 cursor-pointer"
                    >
                      <div>
                        <strong className="text-deepAtmosphere">{loc.name}</strong>
                        {loc.admin1 && <span className="text-slate-500">, {loc.admin1}</span>}
                        {loc.country && <span className="text-slate-400"> ({loc.country})</span>}
                      </div>
                      <span className="text-[10px] font-mono text-slate-400">
                        {loc.latitude.toFixed(2)}°, {loc.longitude.toFixed(2)}°
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Context Independence Badges */}
          <div className="flex flex-wrap items-center gap-3 pt-2 text-[11px] font-mono text-slate-400 border-t border-slate-100">
            <span>Home Default: <strong className="text-slate-600">{homeLocation.name}</strong></span>
            <span>·</span>
            <span>Dashboard Selected: <strong className="text-slate-600">{selectedLocation.name}</strong></span>
          </div>
        </div>

        {/* 2. REAL-TIME EVALUATION & REASONING HERO CARD */}
        {evaluation && (
          <section>
            <div className={`p-6 rounded-3xl border shadow-xs transition-all ${
              evaluation.alert_state === 'exceeded'
                ? 'bg-red-50/50 border-red-200'
                : evaluation.alert_state === 'approaching'
                ? 'bg-amber-50/50 border-amber-200'
                : 'bg-emerald-50/40 border-emerald-200'
            }`}>
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div className="flex items-center gap-2">
                  {evaluation.alert_state === 'exceeded' ? (
                    <ShieldAlert className="w-5 h-5 text-alertRust" />
                  ) : (
                    <ShieldCheck className="w-5 h-5 text-emerald-600" />
                  )}
                  <h3 className="font-display font-bold text-base text-deepAtmosphere">
                    Atmospheric Threshold Evaluation
                  </h3>
                </div>

                <div className="flex items-center gap-2 font-mono text-xs">
                  <span className={`px-2.5 py-1 rounded-full font-semibold capitalize ${
                    evaluation.alert_state === 'exceeded'
                      ? 'bg-alertRust text-white'
                      : evaluation.alert_state === 'approaching'
                      ? 'bg-hazyAmber text-white'
                      : 'bg-emerald-600 text-white'
                  }`}>
                    {evaluation.alert_state === 'exceeded' ? 'Threshold Exceeded' : evaluation.alert_state === 'approaching' ? 'Approaching Threshold' : 'Within Safe Range'}
                  </span>
                </div>
              </div>

              {/* Metrics Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 rounded-2xl bg-white border border-slate-200/80 mb-4 font-mono">
                <div>
                  <span className="text-[10px] text-slate-400 uppercase font-sans">Current AQI</span>
                  <div className="text-xl font-bold text-deepAtmosphere">{evaluation.current_aqi}</div>
                  <span className="text-[10px] text-slate-500 font-sans">{evaluation.category}</span>
                </div>

                <div>
                  <span className="text-[10px] text-slate-400 uppercase font-sans">Warning Limit</span>
                  <div className="text-xl font-bold text-slate-700">{evaluation.threshold}</div>
                  <span className="text-[10px] text-slate-500 font-sans">Trigger Level</span>
                </div>

                <div>
                  <span className="text-[10px] text-slate-400 uppercase font-sans">Divergence</span>
                  <div className={`text-xl font-bold ${evaluation.difference > 0 ? 'text-alertRust' : 'text-emerald-600'}`}>
                    {evaluation.difference > 0 ? `+${evaluation.difference}` : evaluation.difference}
                  </div>
                  <span className="text-[10px] text-slate-500 font-sans">AQI Difference</span>
                </div>

                <div>
                  <span className="text-[10px] text-slate-400 uppercase font-sans">Dominant</span>
                  <div className="text-xl font-bold text-deepAtmosphere">{evaluation.dominant_pollutant}</div>
                  <span className="text-[10px] text-slate-500 font-sans">Primary Factor</span>
                </div>
              </div>

              {/* Health Context & Action */}
              <div className="space-y-2 text-xs">
                <p className="text-slate-800 font-sans leading-relaxed">
                  <strong>Health Meaning: </strong>{evaluation.health_context}
                </p>
                <p className="text-slate-800 font-sans leading-relaxed">
                  <strong>Recommended Action: </strong>{evaluation.recommended_action}
                </p>
              </div>
            </div>
          </section>
        )}

        {/* 3. THRESHOLD CONFIGURATION CARD */}
        <section>
          <Card className="p-6 space-y-4 bg-white border-slate-200 shadow-xs">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sliders className="w-5 h-5 text-clearSky" />
                <h3 className="font-display font-semibold text-base text-deepAtmosphere">
                  Configure AQI Trigger Threshold
                </h3>
              </div>
              <span className="font-mono text-sm font-bold text-clearSky bg-clearSky/15 px-3 py-1 rounded-xl border border-clearSky/30">
                AQI &gt;= {thresholdAQI}
              </span>
            </div>

            <div className="space-y-2">
              <input
                type="range"
                min={30}
                max={200}
                step={10}
                value={thresholdAQI}
                onChange={(e) => setThresholdAQI(Number(e.target.value))}
                className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-clearSky"
              />
              <div className="flex justify-between text-[11px] text-slate-400 font-mono">
                <span>30 (Strict / Clean)</span>
                <span>50 (Good)</span>
                <span>100 (Moderate)</span>
                <span>150 (Sensitive Groups)</span>
                <span>200 (Unhealthy)</span>
              </div>
            </div>

            <p className="text-xs text-slate-500 font-sans">
              Evaluates live atmospheric conditions for {alertMonitoringLocation.name}. An active warning is issued whenever actual AQI meets or exceeds {thresholdAQI}.
            </p>
          </Card>
        </section>

        {/* 4. ACTIVE ALERT NOTIFICATIONS LIST */}
        <section className="space-y-4">
          <h2 className="font-display font-semibold text-base text-deepAtmosphere flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-alertRust" />
            <span>Active Triggered Warnings</span>
          </h2>

          {alerts.length > 0 ? (
            <div className="space-y-4">
              {alerts.map((alert) => (
                <Card
                  key={alert.id}
                  className="p-6 space-y-3 bg-white border-red-200 shadow-xs"
                >
                  {/* Card Top Row */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <MapPin className="w-4 h-4 text-clearSky" />
                      <h3 className="font-display font-bold text-lg text-deepAtmosphere">{alert.city}</h3>
                      <AQIBadge aqi={alert.aqi} category={alert.category} size="sm" />
                    </div>

                    <div className="flex items-center gap-2">
                      <div className="flex items-center gap-1 text-[11px] text-slate-400 font-mono">
                        <Clock className="w-3.5 h-3.5" />
                        <span>{new Date(alert.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                      </div>

                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => dismissMutation.mutate(alert.id)}
                        leftIcon={<Trash2 className="w-4 h-4 text-slate-400 hover:text-alertRust" />}
                      >
                        Dismiss
                      </Button>
                    </div>
                  </div>

                  {/* Warning Message Body */}
                  <p className="text-sm text-slate-800 font-sans leading-relaxed flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 text-alertRust shrink-0 mt-0.5" />
                    <span>{alert.message}</span>
                  </p>

                  {alert.action && (
                    <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-700 font-sans">
                      <strong>Recommended Action: </strong>{alert.action}
                    </div>
                  )}
                </Card>
              ))}
            </div>
          ) : (
            <Card className="p-10 text-center space-y-3 bg-white border-slate-200 shadow-xs">
              <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto" />
              <h3 className="font-display font-bold text-lg text-deepAtmosphere">All Clear — No Active Threshold Alerts</h3>
              <p className="text-xs text-slate-500 max-w-sm mx-auto font-sans">
                Air quality in {alertMonitoringLocation.name} is currently below your configured warning threshold of AQI {thresholdAQI}.
              </p>
            </Card>
          )}
        </section>

        {/* 5. PROVENANCE FOOTER */}
        <section className="pt-2">
          <SourcesPill sources={['Open-Meteo Atmospheric Telemetry', 'WHO Global Air Quality Guidelines (2021)', 'US EPA AQI Technical Guidance']} />
        </section>
      </div>
    </div>
  );
};
