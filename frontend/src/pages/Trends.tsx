import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  TrendingUp,
  BrainCircuit,
  Calendar as CalendarIcon,
  Activity,
  AlertTriangle,
  Award,
  BarChart2,
  PieChart,
  Info,
  ArrowUpRight,
  ArrowDownRight,
  Minus
} from 'lucide-react';
import {
  Card,
  TrendChart,
  CalendarHeatmap,
  LocationSelector,
  SourcesPill,
} from '../components';
import { fetchAQITrend } from '../api/client';
import { useLocation } from '../context/LocationContext';
import { useAuth } from '../context/AuthContext';

type RangeDays = 1 | 7 | 30 | 90;
type TrendsSubTab = 'trend' | 'heatmap' | 'anomalies' | 'insights';

export const TrendsPage: React.FC = () => {
  const { selectedLocation } = useLocation();
  const { healthProfile } = useAuth();
  const [days, setDays] = useState<RangeDays>(30);
  const [subTab, setSubTab] = useState<TrendsSubTab>('trend');

  // Query historical trend data with coordinates and health profile
  const trendQuery = useQuery({
    queryKey: ['aqiTrend', selectedLocation.name, days, selectedLocation.latitude, selectedLocation.longitude, healthProfile],
    queryFn: () => fetchAQITrend(selectedLocation.name, days, selectedLocation.latitude, selectedLocation.longitude, healthProfile),
  });

  const data = trendQuery.data;
  const points = data?.trend || [];
  const hasData = points.length > 0 && data?.data_available !== false;
  const summary = data?.summary;
  const insight = data?.insight;

  const anomaliesCount = summary?.anomaly_count ?? points.filter((p) => p.is_anomaly).length;
  const avgAQI = summary?.average_aqi ?? (hasData ? Math.round(points.reduce((acc, p) => acc + p.aqi, 0) / points.length) : 0);
  const maxAQI = summary?.highest_aqi ?? (hasData ? Math.max(...points.map((p) => p.aqi)) : 0);
  const maxAQIDate = summary?.highest_aqi_date ?? (hasData ? points.reduce((prev, curr) => (curr.aqi > prev.aqi ? curr : prev), points[0]).date : 'N/A');
  const goodDaysCount = summary?.days_in_good_range_30d ?? points.filter((p) => p.aqi <= 50).length;

  const renderDirectionIcon = (dir?: string) => {
    if (dir === 'improving') return <ArrowDownRight className="w-4 h-4 text-emerald-600" />;
    if (dir === 'worsening') return <ArrowUpRight className="w-4 h-4 text-alertRust" />;
    return <Minus className="w-4 h-4 text-slateInk" />;
  };

  const getDirectionBadgeClass = (dir?: string) => {
    if (dir === 'improving') return 'bg-emerald-50 text-emerald-700 border-emerald-200';
    if (dir === 'worsening') return 'bg-red-50 text-alertRust border-red-200';
    return 'bg-slate-100 text-slateInk border-slate-200';
  };

  return (
    <div className="space-y-6">
      {/* Top Header Card */}
      <header className="rounded-2xl bg-white border border-slateInk/15 p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-clearSky/15 border border-clearSky/30 flex items-center justify-center text-clearSky shadow-xs">
              <TrendingUp className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-display font-bold text-lg text-deepAtmosphere tracking-tight">
                Trends & Pattern Analytics
              </h1>
              <p className="text-xs text-slateInk">Historical AQI trajectories, dominant drivers & anomaly detection</p>
            </div>
          </div>

          {/* Dynamic Global Location Selector & Time Range Controls */}
          <div className="flex items-center gap-2.5 flex-wrap">
            <LocationSelector />

            <div className="flex items-center bg-mistWhite border border-slateInk/20 rounded-xl p-1 min-h-[38px]">
              {([1, 7, 30, 90] as RangeDays[]).map((r) => (
                <button
                  type="button"
                  key={r}
                  onClick={() => setDays(r)}
                  className={`px-3 py-1 text-xs rounded-lg font-mono font-medium transition-all cursor-pointer ${
                    days === r ? 'bg-clearSky text-white font-bold shadow-xs' : 'text-slateInk hover:text-deepAtmosphere'
                  }`}
                >
                  {r === 1 ? '24H' : `${r}D`}
                </button>
              ))}
            </div>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <div className="space-y-6">

        {hasData ? (
          <>
            {/* 1. TOP AI-GENERATED TREND HEALTH REASONING HERO */}
            <section>
              <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-white via-slate-50 to-blue-50/40 border border-slate-200/80 p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                  <div className="flex items-center gap-2 text-clearSky text-xs font-semibold uppercase tracking-wider flex-wrap">
                    <div className="flex items-center gap-1.5">
                      <BrainCircuit className="w-4 h-4 text-clearSky" />
                      <span>Atmospheric Trend Health Insight — {selectedLocation.name}</span>
                    </div>
                    {healthProfile && healthProfile !== 'none' && (
                      <span className="px-2 py-0.5 rounded-full bg-slate-200/80 text-slate-700 text-[10px] font-sans font-medium capitalize">
                        Tailored for {healthProfile.replace('_', ' ')}
                      </span>
                    )}
                  </div>

                  {insight && (
                    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${getDirectionBadgeClass(insight.direction)}`}>
                      {renderDirectionIcon(insight.direction)}
                      <span className="capitalize">{insight.direction} Trajectory</span>
                    </span>
                  )}
                </div>

                <h2 className="font-display font-bold text-xl md:text-2xl text-deepAtmosphere leading-snug mb-3">
                  "{insight?.headline || `Over the past ${days} days, ${selectedLocation.name}'s air quality averaged AQI ${avgAQI}.`}"
                </h2>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4 pt-4 border-t border-slate-200/70 text-xs">
                  <div className="space-y-1">
                    <span className="font-semibold text-slate-500 uppercase tracking-wider text-[10px]">Health Interpretation</span>
                    <p className="text-slate-800 leading-relaxed font-sans">
                      {insight?.health_meaning || `Atmospheric conditions show persistent baseline concentrations with intermittent spikes.`}
                    </p>
                  </div>

                  <div className="space-y-1">
                    <span className="font-semibold text-slate-500 uppercase tracking-wider text-[10px]">Recommended Action</span>
                    <p className="text-slate-800 leading-relaxed font-sans">
                      {insight?.recommended_action || `Sensitive individuals should monitor live category changes before prolonged outdoor exertion.`}
                    </p>
                  </div>
                </div>

                {insight && (
                  <div className="flex flex-wrap items-center gap-3 mt-4 pt-3 border-t border-slate-200/60 font-mono text-xs">
                    <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white border border-slate-200">
                      <span className="text-slate-500">Change:</span>
                      <strong className={insight.absolute_change > 0 ? 'text-alertRust' : 'text-emerald-600'}>
                        {insight.absolute_change > 0 ? `+${insight.absolute_change}` : insight.absolute_change} AQI pts ({insight.percentage_change > 0 ? `+${insight.percentage_change}%` : `${insight.percentage_change}%`})
                      </strong>
                    </div>

                    <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white border border-slate-200">
                      <span className="text-slate-500">Primary Driver:</span>
                      <strong className="text-deepAtmosphere">{insight.dominant_driver}</strong>
                    </div>
                  </div>
                )}
              </div>
            </section>

            {/* 2. SUMMARY METRIC CARDS */}
            <section className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <Card className="p-4 bg-white border-slate-200 shadow-xs">
                <div className="flex items-center justify-between text-slate-500 text-xs mb-1">
                  <span>Average AQI</span>
                  <Activity className="w-4 h-4 text-clearSky" />
                </div>
                <div className="text-2xl font-bold font-mono text-deepAtmosphere">{avgAQI}</div>
                <span className="text-[11px] text-slate-400 font-sans">Rolling mean ({days}d)</span>
              </Card>

              <Card className="p-4 bg-white border-slate-200 shadow-xs">
                <div className="flex items-center justify-between text-slate-500 text-xs mb-1">
                  <span>Peak Anomaly AQI</span>
                  <AlertTriangle className="w-4 h-4 text-alertRust" />
                </div>
                <div className="text-2xl font-bold font-mono text-alertRust">{maxAQI}</div>
                <span className="text-[11px] text-slate-400 font-sans truncate block">{maxAQIDate}</span>
              </Card>

              <Card className="p-4 bg-white border-slate-200 shadow-xs">
                <div className="flex items-center justify-between text-slate-500 text-xs mb-1">
                  <span>Good AQI Days</span>
                  <Award className="w-4 h-4 text-emerald-600" />
                </div>
                <div className="text-2xl font-bold font-mono text-emerald-600">{goodDaysCount}</div>
                <span className="text-[11px] text-slate-400 font-sans">Days with AQI &le; 50</span>
              </Card>

              <Card className="p-4 bg-white border-slate-200 shadow-xs">
                <div className="flex items-center justify-between text-slate-500 text-xs mb-1">
                  <span>Spike Anomalies</span>
                  <BarChart2 className="w-4 h-4 text-hazyAmber" />
                </div>
                <div className="text-2xl font-bold font-mono text-hazyAmber">{anomaliesCount}</div>
                <span className="text-[11px] text-slate-400 font-sans">&gt;25% above baseline</span>
              </Card>
            </section>

            {/* 3. TABBED NAVIGATION */}
            <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
              {[
                { id: 'trend', label: 'Trajectory Chart', icon: TrendingUp },
                { id: 'heatmap', label: 'Calendar Heatmap', icon: CalendarIcon },
                { id: 'anomalies', label: 'Anomaly Spikes', icon: AlertTriangle },
                { id: 'insights', label: 'Statistical Breakdown', icon: PieChart },
              ].map((t) => {
                const IconComponent = t.icon;
                return (
                  <button
                    key={t.id}
                    onClick={() => setSubTab(t.id as TrendsSubTab)}
                    className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all cursor-pointer ${
                      subTab === t.id
                        ? 'bg-clearSky/15 text-clearSky border border-clearSky/30 font-bold'
                        : 'text-slate-500 hover:text-deepAtmosphere'
                    }`}
                  >
                    <IconComponent className="w-4 h-4" />
                    <span>{t.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Sub-tab Content Render */}
            {subTab === 'trend' && (
              <section>
                <TrendChart data={points} days={days} title={`${selectedLocation.name} — ${days}-Day AQI Trajectory & Rolling Average`} />
              </section>
            )}

            {subTab === 'heatmap' && (
              <section>
                <CalendarHeatmap data={points} title={`${selectedLocation.name} — Calendar Heatmap`} />
              </section>
            )}

            {subTab === 'anomalies' && (
              <section className="space-y-4">
                <Card className="p-6 space-y-4 bg-white border-slate-200 shadow-xs">
                  <h3 className="font-display font-semibold text-base text-deepAtmosphere flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-alertRust" />
                    <span>Detected Anomaly Events ({anomaliesCount})</span>
                  </h3>

                  {anomaliesCount > 0 ? (
                    <div className="space-y-2">
                      {points
                        .filter((p) => p.is_anomaly)
                        .map((p, idx) => (
                          <div
                            key={idx}
                            className="p-3.5 rounded-2xl bg-slate-50 border border-red-200/80 flex items-center justify-between text-xs"
                          >
                            <div className="flex items-center gap-3">
                              <span className="px-2.5 py-0.5 rounded-md bg-alertRust/15 text-alertRust font-mono font-bold">
                                AQI {p.aqi}
                              </span>
                              <div>
                                <strong className="text-deepAtmosphere font-mono">{p.date}</strong>
                                <p className="text-slate-500 text-[11px]">AQI spiked &gt;25% above rolling baseline ({Math.round(p.rolling_avg)})</p>
                              </div>
                            </div>
                            <span className="text-[11px] font-mono text-alertRust font-semibold">Anomaly Flagged</span>
                          </div>
                        ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500 font-sans">No significant anomaly spikes detected in this time range.</p>
                  )}
                </Card>
              </section>
            )}

            {subTab === 'insights' && (
              <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card className="p-6 space-y-3 bg-white border-slate-200 shadow-xs">
                  <h3 className="font-display font-semibold text-base text-deepAtmosphere">Statistical Distribution</h3>
                  <ul className="space-y-2 text-xs text-slate-600 font-sans">
                    <li className="flex justify-between border-b border-slate-100 pb-2">
                      <span>Total Data Points</span>
                      <strong className="text-deepAtmosphere font-mono">{points.length} Readings</strong>
                    </li>
                    <li className="flex justify-between border-b border-slate-100 pb-2">
                      <span>Days in Good AQI (&le;50)</span>
                      <strong className="text-emerald-600 font-mono">{goodDaysCount} Days ({Math.round((goodDaysCount / (points.length || 1)) * 100)}%)</strong>
                    </li>
                    <li className="flex justify-between border-b border-slate-100 pb-2">
                      <span>Days in Moderate/Unhealthy Range</span>
                      <strong className="text-hazyAmber font-mono">{points.length - goodDaysCount} Days</strong>
                    </li>
                    <li className="flex justify-between pb-1">
                      <span>Anomaly Spike Rate</span>
                      <strong className="text-alertRust font-mono">{Math.round((anomaliesCount / (points.length || 1)) * 100)}%</strong>
                    </li>
                  </ul>
                </Card>

                <Card className="p-6 space-y-3 bg-white border-slate-200 shadow-xs">
                  <h3 className="font-display font-semibold text-base text-deepAtmosphere">WHO / EPA Health Assessment</h3>
                  <p className="text-xs text-slate-700 leading-relaxed font-sans">
                    Atmospheric observations for {selectedLocation.name} show an average index of AQI {avgAQI}. Sensitive individuals with asthma or cardiovascular conditions should adjust prolonged outdoor exposure during detected anomaly spikes.
                  </p>
                  <div className="pt-2">
                    <SourcesPill sources={['WHO Global Air Quality Guidelines (2021)', 'US EPA AQI Technical Guidance', 'AirSense DB Telemetry']} />
                  </div>
                </Card>
              </section>
            )}
          </>
        ) : (
          /* HONEST EMPTY / INSUFFICIENT-HISTORY STATE (ZERO FAKE DATA) */
          <Card className="p-12 text-center space-y-4 border-slate-200 bg-white shadow-xs">
            <Info className="w-12 h-12 text-clearSky mx-auto opacity-80" />
            <div>
              <h3 className="font-display font-bold text-lg text-deepAtmosphere">
                Historical Data Logging in Progress for {selectedLocation.name}
              </h3>
              <p className="text-xs text-slate-500 max-w-md mx-auto mt-2 leading-relaxed">
                AirSense records authentic atmospheric readings for {selectedLocation.name}. As persistent live readings accumulate over time, multi-day rolling averages, statistical distributions, and anomaly spike detections will be charted here.
              </p>
            </div>
            <div className="pt-2">
              <span className="text-[11px] font-mono text-clearSky bg-clearSky/10 px-3 py-1 rounded-full border border-clearSky/20">
                Coordinates: {selectedLocation.latitude.toFixed(3)}°N, {selectedLocation.longitude.toFixed(3)}°E
              </span>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
};
