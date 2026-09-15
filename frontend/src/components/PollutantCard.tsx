import React from 'react';
import { Card } from './Card';

export interface PollutantCardProps {
  name: string;
  chemicalFormula?: string;
  value: number | string;
  unit?: string;
  status?: 'Good' | 'Moderate' | 'Unhealthy for Sensitive Groups' | 'Unhealthy' | 'Very Unhealthy' | 'Hazardous' | 'High' | string;
  description?: string;
  isDominant?: boolean;
  className?: string;
}

export const PollutantCard: React.FC<PollutantCardProps> = ({
  name,
  chemicalFormula,
  value,
  unit = 'µg/m³',
  status = 'Moderate',
  description,
  isDominant = false,
  className = '',
}) => {
  const getStatusColor = (st: string) => {
    switch (st.toLowerCase()) {
      case 'good':
        return 'text-clearSky bg-clearSky/10 border-clearSky/25';
      case 'moderate':
        return 'text-hazyAmber bg-hazyAmber/10 border-hazyAmber/25';
      case 'unhealthy for sensitive groups':
        return 'text-amber-500 bg-amber-500/10 border-amber-500/25';
      case 'unhealthy':
        return 'text-alertRust bg-alertRust/10 border-alertRust/25';
      case 'very unhealthy':
      case 'hazardous':
        return 'text-purple-500 bg-purple-500/10 border-purple-500/25';
      default:
        return 'text-slateInk bg-slateInk/10 border-slateInk/25';
    }
  };

  return (
    <Card
      className={`p-4 transition-all duration-200 ${
        isDominant ? 'ring-2 ring-hazyAmber/50 bg-amber-50/40 border-hazyAmber/40' : 'hover:border-slateInk/30'
      } ${className}`}
      variant="light"
    >
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="font-display font-semibold text-sm text-deepAtmosphere">{name}</span>
          {chemicalFormula && (
            <span className="text-xs text-slateInk font-mono">({chemicalFormula})</span>
          )}
          {isDominant && (
            <span className="px-1.5 py-0.2 rounded text-[9px] font-semibold bg-hazyAmber/20 text-hazyAmber border border-hazyAmber/35">
              Key Driver
            </span>
          )}
        </div>
        <span className={`px-2 py-0.5 rounded-full text-[10px] font-medium border ${getStatusColor(status)}`}>
          {status}
        </span>
      </div>

      {/* Numerical Value in IBM Plex Mono font */}
      <div className="flex items-baseline gap-1 my-1">
        <span className="font-mono text-2xl font-bold text-deepAtmosphere tracking-tight">
          {typeof value === 'number' ? value.toFixed(1) : value}
        </span>
        <span className="text-xs font-mono text-slateInk">{unit}</span>
      </div>

      {description && (
        <p className="text-xs text-slateInk mt-2 line-clamp-2 leading-relaxed font-sans">{description}</p>
      )}
    </Card>
  );
};
