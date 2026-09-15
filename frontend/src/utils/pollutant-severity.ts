/**
 * AirSense — Dynamic Pollutant Severity Evaluator
 * Based on WHO and US EPA Air Quality Standards & Concentration Breakpoints
 */

export interface PollutantSeverity {
  category: 'Good' | 'Moderate' | 'Unhealthy for Sensitive Groups' | 'Unhealthy' | 'Very Unhealthy' | 'Hazardous';
  color: string;
  badgeClass: string;
}

export function getPollutantSeverity(
  pollutantName: string,
  value: number | undefined | null
): PollutantSeverity {
  if (value === undefined || value === null || isNaN(value)) {
    return {
      category: 'Good',
      color: '#4FA8E0',
      badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30',
    };
  }

  const name = pollutantName.toUpperCase().replace('.', '_').replace(' ', '');

  // PM2.5 (µg/m³) - 24h EPA Breakpoints
  if (name.includes('PM2_5') || name.includes('PM25')) {
    if (value <= 12.0) {
      return { category: 'Good', color: '#4FA8E0', badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30' };
    } else if (value <= 35.4) {
      return { category: 'Moderate', color: '#E0A458', badgeClass: 'text-hazyAmber bg-hazyAmber/15 border-hazyAmber/30' };
    } else if (value <= 55.4) {
      return { category: 'Unhealthy for Sensitive Groups', color: '#F97316', badgeClass: 'text-orange-400 bg-orange-400/15 border-orange-400/30' };
    } else if (value <= 150.4) {
      return { category: 'Unhealthy', color: '#D64545', badgeClass: 'text-alertRust bg-alertRust/15 border-alertRust/30' };
    } else if (value <= 250.4) {
      return { category: 'Very Unhealthy', color: '#A855F7', badgeClass: 'text-purple-400 bg-purple-400/15 border-purple-400/30' };
    } else {
      return { category: 'Hazardous', color: '#881337', badgeClass: 'text-rose-900 bg-rose-900/20 border-rose-900/40' };
    }
  }

  // PM10 (µg/m³) - 24h EPA Breakpoints
  if (name.includes('PM10')) {
    if (value <= 54.0) {
      return { category: 'Good', color: '#4FA8E0', badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30' };
    } else if (value <= 154.0) {
      return { category: 'Moderate', color: '#E0A458', badgeClass: 'text-hazyAmber bg-hazyAmber/15 border-hazyAmber/30' };
    } else if (value <= 254.0) {
      return { category: 'Unhealthy for Sensitive Groups', color: '#F97316', badgeClass: 'text-orange-400 bg-orange-400/15 border-orange-400/30' };
    } else if (value <= 354.0) {
      return { category: 'Unhealthy', color: '#D64545', badgeClass: 'text-alertRust bg-alertRust/15 border-alertRust/30' };
    } else {
      return { category: 'Very Unhealthy', color: '#A855F7', badgeClass: 'text-purple-400 bg-purple-400/15 border-purple-400/30' };
    }
  }

  // Ozone / O3 (µg/m³)
  if (name.includes('O3') || name.includes('OZONE')) {
    if (value <= 100.0) {
      return { category: 'Good', color: '#4FA8E0', badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30' };
    } else if (value <= 140.0) {
      return { category: 'Moderate', color: '#E0A458', badgeClass: 'text-hazyAmber bg-hazyAmber/15 border-hazyAmber/30' };
    } else if (value <= 180.0) {
      return { category: 'Unhealthy for Sensitive Groups', color: '#F97316', badgeClass: 'text-orange-400 bg-orange-400/15 border-orange-400/30' };
    } else {
      return { category: 'Unhealthy', color: '#D64545', badgeClass: 'text-alertRust bg-alertRust/15 border-alertRust/30' };
    }
  }

  // NO2 (µg/m³)
  if (name.includes('NO2') || name.includes('NITROGEN')) {
    if (value <= 53.0) {
      return { category: 'Good', color: '#4FA8E0', badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30' };
    } else if (value <= 100.0) {
      return { category: 'Moderate', color: '#E0A458', badgeClass: 'text-hazyAmber bg-hazyAmber/15 border-hazyAmber/30' };
    } else if (value <= 360.0) {
      return { category: 'Unhealthy', color: '#D64545', badgeClass: 'text-alertRust bg-alertRust/15 border-alertRust/30' };
    } else {
      return { category: 'Hazardous', color: '#881337', badgeClass: 'text-rose-900 bg-rose-900/20 border-rose-900/40' };
    }
  }

  // SO2 (µg/m³)
  if (name.includes('SO2') || name.includes('SULPHUR') || name.includes('SULFUR')) {
    if (value <= 35.0) {
      return { category: 'Good', color: '#4FA8E0', badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30' };
    } else if (value <= 75.0) {
      return { category: 'Moderate', color: '#E0A458', badgeClass: 'text-hazyAmber bg-hazyAmber/15 border-hazyAmber/30' };
    } else if (value <= 185.0) {
      return { category: 'Unhealthy', color: '#D64545', badgeClass: 'text-alertRust bg-alertRust/15 border-alertRust/30' };
    } else {
      return { category: 'Hazardous', color: '#881337', badgeClass: 'text-rose-900 bg-rose-900/20 border-rose-900/40' };
    }
  }

  // Carbon Monoxide (CO in µg/m³)
  if (name.includes('CO') || name.includes('CARBON')) {
    if (value <= 4400.0) {
      return { category: 'Good', color: '#4FA8E0', badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30' };
    } else if (value <= 9400.0) {
      return { category: 'Moderate', color: '#E0A458', badgeClass: 'text-hazyAmber bg-hazyAmber/15 border-hazyAmber/30' };
    } else {
      return { category: 'Unhealthy', color: '#D64545', badgeClass: 'text-alertRust bg-alertRust/15 border-alertRust/30' };
    }
  }

  return { category: 'Good', color: '#4FA8E0', badgeClass: 'text-clearSky bg-clearSky/15 border-clearSky/30' };
}
