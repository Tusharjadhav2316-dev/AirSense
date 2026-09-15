import React, { useState, useEffect, useRef } from 'react';
import { MapPin, ChevronDown, Check, Search, Loader2, Globe } from 'lucide-react';
import type { LocationItem } from '../types';
import { useLocation } from '../context/LocationContext';

export interface LocationSelectorProps {
  className?: string;
  onLocationSelect?: (location: LocationItem) => void;
}

const QUICK_LOCATIONS: LocationItem[] = [
  { name: 'Pune', admin1: 'Maharashtra', country: 'India', latitude: 18.5204, longitude: 73.8567, display_name: 'Pune, Maharashtra, India' },
  { name: 'Mumbai', admin1: 'Maharashtra', country: 'India', latitude: 19.0760, longitude: 72.8777, display_name: 'Mumbai, Maharashtra, India' },
  { name: 'Delhi', country: 'India', latitude: 28.6139, longitude: 77.2090, display_name: 'Delhi, India' },
  { name: 'Bengaluru', admin1: 'Karnataka', country: 'India', latitude: 12.9716, longitude: 77.5946, display_name: 'Bengaluru, Karnataka, India' },
  { name: 'London', country: 'United Kingdom', latitude: 51.5074, longitude: -0.1278, display_name: 'London, United Kingdom' },
  { name: 'New York', admin1: 'New York', country: 'United States', latitude: 40.7128, longitude: -74.0060, display_name: 'New York, United States' },
  { name: 'Tokyo', country: 'Japan', latitude: 35.6762, longitude: 139.6503, display_name: 'Tokyo, Japan' },
  { name: 'Sydney', admin1: 'New South Wales', country: 'Australia', latitude: -33.8688, longitude: 151.2093, display_name: 'Sydney, Australia' },
];

export const LocationSelector: React.FC<LocationSelectorProps> = ({
  className = '',
  onLocationSelect,
}) => {
  const { selectedLocation, setSelectedLocation, searchLocations } = useLocation();
  const [isOpen, setIsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<LocationItem[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // 300ms Debounced Geocoding Search
  useEffect(() => {
    const trimmed = searchQuery.trim();
    if (trimmed.length < 2) {
      setSearchResults([]);
      setIsSearching(false);
      return;
    }

    setIsSearching(true);
    const timer = setTimeout(async () => {
      try {
        const results = await searchLocations(trimmed);
        setSearchResults(results);
      } catch (err) {
        console.warn('Geocoding search failed:', err);
        setSearchResults([]);
      } finally {
        setIsSearching(false);
      }
    }, 300);

    return () => clearTimeout(timer);
  }, [searchQuery, searchLocations]);

  const handleSelect = (loc: LocationItem) => {
    setSelectedLocation(loc);
    if (onLocationSelect) {
      onLocationSelect(loc);
    }
    setIsOpen(false);
    setSearchQuery('');
  };

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      <button
        type="button"
        aria-label={`Select location, current: ${selectedLocation.name}`}
        aria-expanded={isOpen}
        onClick={() => setIsOpen(!isOpen)}
        className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slateInk/20 text-deepAtmosphere hover:border-clearSky/60 hover:bg-white/80 transition-all text-xs font-medium cursor-pointer shadow-xs focus:outline-none focus:ring-2 focus:ring-clearSky/30 min-h-[38px]"
      >
        <MapPin className="w-4 h-4 text-clearSky shrink-0" />
        <span className="font-semibold truncate max-w-[140px] md:max-w-[180px]">
          {selectedLocation.name}
          {selectedLocation.country ? `, ${selectedLocation.country}` : ''}
        </span>
        <ChevronDown
          className={`w-3.5 h-3.5 text-slateInk transition-transform duration-200 shrink-0 ${
            isOpen ? 'rotate-180' : ''
          }`}
        />
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-2 w-72 md:w-84 py-2 bg-white border border-slateInk/15 rounded-2xl shadow-2xl z-50 animate-in fade-in zoom-in-95 duration-150">
          {/* Search Input */}
          <div className="px-3 pb-2 border-b border-slateInk/10">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slateInk absolute left-2.5 top-2.5" />
              <input
                type="text"
                placeholder="Search any global city, town..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                autoFocus
                className="w-full pl-8 pr-8 py-2 rounded-xl bg-mistWhite border border-slateInk/20 text-xs text-deepAtmosphere placeholder-slateInk focus:outline-none focus:border-clearSky focus:ring-1 focus:ring-clearSky/30"
              />
              {isSearching && (
                <Loader2 className="w-3.5 h-3.5 text-clearSky absolute right-2.5 top-2.5 animate-spin" />
              )}
            </div>
          </div>

          <div className="max-h-64 overflow-y-auto py-1">
            {/* Search Results */}
            {searchQuery.trim().length >= 2 ? (
              <div>
                <div className="px-3 py-1.5 text-[10px] uppercase font-mono font-semibold text-slateInk tracking-wider">
                  Matching Locations
                </div>
                {searchResults.length > 0 ? (
                  searchResults.map((loc, idx) => (
                    <button
                      type="button"
                      key={`${loc.name}-${loc.latitude}-${loc.longitude}-${idx}`}
                      onClick={() => handleSelect(loc)}
                      className="w-full text-left px-3 py-2.5 text-xs flex items-center justify-between hover:bg-clearSky/10 transition-colors cursor-pointer text-deepAtmosphere"
                    >
                      <div className="truncate pr-2">
                        <div className="font-semibold text-deepAtmosphere">{loc.name}</div>
                        <div className="text-[11px] text-slateInk truncate">
                          {[loc.admin1, loc.country].filter(Boolean).join(', ')}
                        </div>
                      </div>
                      {loc.name.toLowerCase() === selectedLocation.name.toLowerCase() && (
                        <Check className="w-3.5 h-3.5 text-clearSky shrink-0" />
                      )}
                    </button>
                  ))
                ) : !isSearching ? (
                  <div className="px-3 py-4 text-center text-xs text-slateInk">
                    No matching location found.
                  </div>
                ) : null}
              </div>
            ) : (
              /* Quick Picks */
              <div>
                <div className="px-3 py-1.5 text-[10px] uppercase font-mono font-semibold text-slateInk tracking-wider flex items-center gap-1.5">
                  <Globe className="w-3 h-3 text-clearSky" />
                  <span>Popular Locations</span>
                </div>
                {QUICK_LOCATIONS.map((loc) => {
                  const isSelected =
                    loc.name.toLowerCase() === selectedLocation.name.toLowerCase();
                  return (
                    <button
                      type="button"
                      key={loc.name}
                      onClick={() => handleSelect(loc)}
                      className={`w-full text-left px-3 py-2.5 text-xs flex items-center justify-between hover:bg-clearSky/10 transition-colors cursor-pointer ${
                        isSelected ? 'bg-clearSky/10 text-clearSky font-semibold' : 'text-deepAtmosphere'
                      }`}
                    >
                      <div>
                        <span className="font-semibold">{loc.name}</span>
                        <span className="text-[11px] text-slateInk ml-1.5">
                          {[loc.admin1, loc.country].filter(Boolean).join(', ')}
                        </span>
                      </div>
                      {isSelected && <Check className="w-3.5 h-3.5 text-clearSky shrink-0" />}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
