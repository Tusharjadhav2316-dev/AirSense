import React, { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import {
  Settings,
  User as UserIcon,
  Heart,
  MapPin,
  Bell,
  Sliders,
  ShieldCheck,
  LogOut,
  CheckCircle2,
  Database,
  Plus,
  Trash2
} from 'lucide-react';
import {
  Button,
} from '../components';
import { useAuth } from '../context/AuthContext';
import { useLocation } from '../context/LocationContext';
import type { HealthProfile } from '../types';

export const SettingsPage: React.FC = () => {
  const { user, healthProfile, homeLocation, logout, setHealthProfile, setHomeLocation } = useAuth();
  const { selectedLocation } = useLocation();
  const queryClient = useQueryClient();

  const [savedLocations, setSavedLocations] = useState<string[]>(() => {
    const defaults = [homeLocation, selectedLocation?.name].filter(Boolean) as string[];
    return Array.from(new Set(defaults.length > 0 ? defaults : ['Pune']));
  });
  const [newCityInput, setNewCityInput] = useState<string>('');
  const [thresholdAQI, setThresholdAQI] = useState<number>(100);

  const handleProfileChange = async (profile: HealthProfile) => {
    await setHealthProfile(profile);
    // Invalidate reasoning caches so Dashboard, Chat, Trends, Compare, Alerts refresh immediately
    queryClient.invalidateQueries({ queryKey: ['agentAdvice'] });
    queryClient.invalidateQueries({ queryKey: ['aqiTrend'] });
    queryClient.invalidateQueries({ queryKey: ['compare'] });
    queryClient.invalidateQueries({ queryKey: ['alerts'] });
  };

  // Notification Preference Toggles
  const [emailAlerts, setEmailAlerts] = useState<boolean>(true);
  const [browserNotifications, setBrowserNotifications] = useState<boolean>(true);
  const [weeklyDigest, setWeeklyDigest] = useState<boolean>(false);

  const handleAddLocation = (e: React.FormEvent) => {
    e.preventDefault();
    const city = newCityInput.trim();
    if (city && !savedLocations.includes(city)) {
      setSavedLocations([...savedLocations, city]);
      setNewCityInput('');
    }
  };

  const handleRemoveLocation = (city: string) => {
    if (savedLocations.length > 1) {
      setSavedLocations(savedLocations.filter((c) => c !== city));
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <header className="rounded-2xl bg-white border border-slateInk/15 p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-clearSky/15 border border-clearSky/30 flex items-center justify-center text-clearSky shadow-xs">
              <Settings className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-display font-bold text-lg text-deepAtmosphere tracking-tight">
                Account & AirSense Preferences
              </h1>
              <p className="text-xs text-slateInk">Health profiles, locations, & alert triggers</p>
            </div>
          </div>

          <Button variant="danger" size="sm" onClick={logout} leftIcon={<LogOut className="w-4 h-4" />} className="min-h-[38px]">
            Sign Out
          </Button>
        </div>
      </header>

      {/* Main Sections */}
      <div className="space-y-6">

        {/* 1. USER ACCOUNT & HEALTH PROFILE SECTION */}
        <section className="space-y-4">
          <div className="bg-white border border-slateInk/15 rounded-2xl p-6 shadow-xs space-y-6">
            <div className="flex items-center justify-between border-b border-slateInk/10 pb-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-clearSky/15 border border-clearSky/30 flex items-center justify-center text-clearSky">
                  <UserIcon className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-display font-bold text-base text-deepAtmosphere">Account Session</h3>
                  <p className="text-xs font-mono text-slateInk">{user?.email || 'Logged in user'}</p>
                </div>
              </div>
              <span className="text-xs font-mono text-emerald-700 bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200">
                JWT Authenticated
              </span>
            </div>

            {/* Health Profile Picker */}
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <Heart className="w-5 h-5 text-hazyAmber" />
                <h4 className="font-display font-semibold text-sm text-deepAtmosphere">
                  HEALTH CONTEXT
                </h4>
              </div>
              <p className="text-xs text-slateInk">
                Help AirSense tailor environmental guidance to you.
              </p>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
                {[
                  { id: 'none', label: 'General', desc: "I don't need special health considerations." },
                  { id: 'asthma', label: 'Asthma / Respiratory Sensitivity', desc: 'Tailor guidance for sensitivity to air pollution.' },
                  { id: 'elderly', label: 'Older Adult', desc: 'Tailor guidance for older adults.' },
                  { id: 'child', label: 'Child', desc: 'Tailor guidance for children.' },
                  { id: 'outdoor_worker', label: 'Outdoor Worker', desc: 'Tailor guidance for prolonged outdoor exposure.' },
                ].map((p) => (
                  <button
                    type="button"
                    key={p.id}
                    onClick={() => handleProfileChange(p.id as HealthProfile)}
                    className={`p-4 rounded-2xl border text-left transition-all cursor-pointer ${
                      healthProfile === p.id
                        ? 'bg-clearSky/10 border-clearSky text-deepAtmosphere shadow-xs ring-1 ring-clearSky/30'
                        : 'bg-mistWhite border-slateInk/20 text-slateInk hover:text-deepAtmosphere hover:border-slateInk/40 hover:bg-white'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1.5">
                      <strong className="text-xs font-display font-bold text-deepAtmosphere">{p.label}</strong>
                      {healthProfile === p.id && <CheckCircle2 className="w-4 h-4 text-clearSky shrink-0" />}
                    </div>
                    <p className="text-[11px] text-slateInk leading-snug">{p.desc}</p>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* 2. SAVED LOCATIONS & HOME SETTING */}
        <section className="space-y-4">
          <div className="bg-white border border-slateInk/15 rounded-2xl p-6 shadow-xs space-y-5">
            <div className="flex items-center gap-2 border-b border-slateInk/10 pb-3">
              <MapPin className="w-5 h-5 text-clearSky" />
              <h3 className="font-display font-semibold text-base text-deepAtmosphere">
                Saved Locations Management
              </h3>
            </div>

            <div className="space-y-2">
              <label className="block text-xs font-semibold text-slateInk">Default Home Location:</label>
              <input
                type="text"
                value={homeLocation}
                onChange={(e) => setHomeLocation(e.target.value)}
                className="px-3.5 py-2.5 rounded-xl bg-mistWhite border border-slateInk/20 text-sm text-deepAtmosphere focus:outline-none focus:border-clearSky focus:bg-white w-full max-w-md"
              />
            </div>

            <div className="space-y-3 pt-2">
              <label className="block text-xs font-semibold text-slateInk">Saved Cities ({savedLocations.length}):</label>
              <div className="flex flex-wrap items-center gap-2">
                {savedLocations.map((loc) => (
                  <span
                    key={loc}
                    className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-mistWhite text-deepAtmosphere text-xs font-medium border border-slateInk/20"
                  >
                    {loc}
                    {savedLocations.length > 1 && (
                      <button type="button" onClick={() => handleRemoveLocation(loc)} className="hover:text-alertRust cursor-pointer" aria-label={`Remove ${loc}`}>
                        <Trash2 className="w-3.5 h-3.5 text-slateInk hover:text-alertRust" />
                      </button>
                    )}
                  </span>
                ))}
              </div>

              <form onSubmit={handleAddLocation} className="flex items-center gap-2 max-w-md pt-2">
                <input
                  type="text"
                  placeholder="Add location (e.g., London)..."
                  value={newCityInput}
                  onChange={(e) => setNewCityInput(e.target.value)}
                  className="flex-1 px-3.5 py-2 rounded-xl bg-mistWhite border border-slateInk/20 text-xs text-deepAtmosphere placeholder-slateInk focus:outline-none focus:border-clearSky focus:bg-white"
                />
                <Button type="submit" variant="secondary" size="sm" leftIcon={<Plus className="w-3.5 h-3.5" />} className="min-h-[36px]">
                  Add City
                </Button>
              </form>
            </div>
          </div>
        </section>

        {/* 3. ALERT THRESHOLD CONFIG & NOTIFICATIONS */}
        <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white border border-slateInk/15 rounded-2xl p-6 shadow-xs space-y-4">
            <div className="flex items-center gap-2 border-b border-slateInk/10 pb-3">
              <Sliders className="w-5 h-5 text-hazyAmber" />
              <h3 className="font-display font-semibold text-base text-deepAtmosphere">AQI Alert Threshold</h3>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs font-mono">
                <span className="text-slateInk">Warning Threshold:</span>
                <strong className="text-hazyAmber font-bold">AQI &gt; {thresholdAQI}</strong>
              </div>
              <input
                type="range"
                min={50}
                max={200}
                step={10}
                value={thresholdAQI}
                onChange={(e) => setThresholdAQI(Number(e.target.value))}
                className="w-full h-2 bg-slateInk/20 rounded-lg appearance-none cursor-pointer accent-hazyAmber"
                aria-label="AQI Alert Threshold slider"
              />
            </div>
            <p className="text-[11px] text-slateInk">
              Notifications trigger when your monitored location exceeds this threshold level.
            </p>
          </div>

          <div className="bg-white border border-slateInk/15 rounded-2xl p-6 shadow-xs space-y-4">
            <div className="flex items-center gap-2 border-b border-slateInk/10 pb-3">
              <Bell className="w-5 h-5 text-clearSky" />
              <h3 className="font-display font-semibold text-base text-deepAtmosphere">Notification Toggles</h3>
            </div>

            <div className="space-y-3 text-xs">
              <label className="flex items-center justify-between cursor-pointer">
                <span className="text-deepAtmosphere font-medium">Email Threshold Alerts</span>
                <input
                  type="checkbox"
                  checked={emailAlerts}
                  onChange={(e) => setEmailAlerts(e.target.checked)}
                  className="w-4 h-4 accent-clearSky cursor-pointer"
                />
              </label>

              <label className="flex items-center justify-between cursor-pointer">
                <span className="text-deepAtmosphere font-medium">Browser Push Warnings</span>
                <input
                  type="checkbox"
                  checked={browserNotifications}
                  onChange={(e) => setBrowserNotifications(e.target.checked)}
                  className="w-4 h-4 accent-clearSky cursor-pointer"
                />
              </label>

              <label className="flex items-center justify-between cursor-pointer">
                <span className="text-deepAtmosphere font-medium">Weekly AQI Digest</span>
                <input
                  type="checkbox"
                  checked={weeklyDigest}
                  onChange={(e) => setWeeklyDigest(e.target.checked)}
                  className="w-4 h-4 accent-clearSky cursor-pointer"
                />
              </label>
            </div>
          </div>
        </section>

        {/* 4. RESPONSIBLE AI & DATA SOURCES TRANSPARENCY */}
        <section>
          <div className="rounded-2xl p-6 space-y-3 border border-slateInk/15 bg-gradient-to-r from-white via-slate-50 to-blue-50/40 shadow-xs">
            <div className="flex items-center gap-2 text-clearSky">
              <ShieldCheck className="w-5 h-5 text-clearSky" />
              <h3 className="font-display font-semibold text-base text-deepAtmosphere">
                Data Sources & Responsible AI Transparency
              </h3>
            </div>

            <p className="text-xs text-deepAtmosphere/90 leading-relaxed font-sans">
              AirSense retrieves real-time atmospheric measurements from <strong>Open-Meteo's European Centre for Medium-Range Weather Forecasts (ECMWF)</strong> global reanalysis models. All AI health advice is strictly grounded in peer-reviewed vector-indexed medical guidelines from the <strong>World Health Organization (WHO)</strong> and <strong>US Environmental Protection Agency (EPA)</strong>.
            </p>

            <div className="flex items-center gap-2 text-[11px] font-mono text-slateInk pt-1">
              <Database className="w-3.5 h-3.5 text-clearSky" />
              <span>ChromaDB Vector Store • Open-Meteo API v1 • FastAPI Agent Pipeline</span>
            </div>
          </div>
        </section>

      </div>
    </div>
  );
};
