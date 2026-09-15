import React, { createContext, useContext, useState, useEffect } from 'react';
import type { LocationItem } from '../types';
import { searchLocations as apiSearchLocations } from '../api/client';
import { useAuth } from './AuthContext';

export const DEFAULT_PUNE_LOCATION: LocationItem = {
  name: 'Pune',
  admin1: 'Maharashtra',
  country: 'India',
  country_code: 'IN',
  latitude: 18.5204,
  longitude: 73.8567,
  timezone: 'Asia/Kolkata',
  display_name: 'Pune, Maharashtra, India',
};

interface LocationContextType {
  homeLocation: LocationItem;
  selectedLocation: LocationItem;
  alertMonitoringLocation: LocationItem;
  setSelectedLocation: (location: LocationItem) => void;
  setHomeLocation: (location: LocationItem) => void;
  setAlertMonitoringLocation: (location: LocationItem) => void;
  searchLocations: (query: string) => Promise<LocationItem[]>;
}

const SELECTED_LOC_KEY = 'airsense_selected_location';
const ALERT_MONITORING_LOC_KEY = 'airsense_alert_monitoring_location';

const LocationContext = createContext<LocationContextType | undefined>(undefined);

export const LocationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { homeLocation: userHomeLocationStr } = useAuth();

  // 1. Home Location (User's saved permanent preference)
  const [homeLocation, setHomeLocationState] = useState<LocationItem>(() => {
    if (userHomeLocationStr && userHomeLocationStr.toLowerCase().includes('delhi')) {
      return {
        name: 'Delhi',
        country: 'India',
        latitude: 28.6139,
        longitude: 77.2090,
        display_name: 'Delhi, India',
      };
    }
    return DEFAULT_PUNE_LOCATION;
  });

  // 2. Currently Selected Viewing Location (Dashboard, Chat, Trends, Compare)
  const [selectedLocation, setSelectedLocationState] = useState<LocationItem>(() => {
    try {
      const saved = localStorage.getItem(SELECTED_LOC_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed && typeof parsed.latitude === 'number' && typeof parsed.longitude === 'number') {
          return parsed;
        }
      }
    } catch {
      // Fallback
    }
    return DEFAULT_PUNE_LOCATION;
  });

  // 3. Alert Monitoring Location (Evaluated for personal threshold alerts)
  const [alertMonitoringLocation, setAlertMonitoringLocationState] = useState<LocationItem>(() => {
    try {
      const saved = localStorage.getItem(ALERT_MONITORING_LOC_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed && typeof parsed.latitude === 'number' && typeof parsed.longitude === 'number') {
          return parsed;
        }
      }
    } catch {
      // Fallback
    }
    return DEFAULT_PUNE_LOCATION;
  });

  // Sync homeLocation state when AuthContext loads user profile
  useEffect(() => {
    if (userHomeLocationStr && userHomeLocationStr.trim()) {
      const name = userHomeLocationStr.split(',')[0].trim();
      setHomeLocationState((prev) => ({
        ...prev,
        name: name || prev.name,
        display_name: userHomeLocationStr,
      }));
    }
  }, [userHomeLocationStr]);

  const setSelectedLocation = (location: LocationItem) => {
    setSelectedLocationState(location);
    try {
      localStorage.setItem(SELECTED_LOC_KEY, JSON.stringify(location));
    } catch {
      // Ignore storage quota errors
    }
  };

  const setHomeLocation = (location: LocationItem) => {
    setHomeLocationState(location);
  };

  const setAlertMonitoringLocation = (location: LocationItem) => {
    setAlertMonitoringLocationState(location);
    try {
      localStorage.setItem(ALERT_MONITORING_LOC_KEY, JSON.stringify(location));
    } catch {
      // Ignore
    }
  };

  const searchLocations = async (query: string): Promise<LocationItem[]> => {
    return apiSearchLocations(query);
  };

  return (
    <LocationContext.Provider
      value={{
        homeLocation,
        selectedLocation,
        alertMonitoringLocation,
        setSelectedLocation,
        setHomeLocation,
        setAlertMonitoringLocation,
        searchLocations,
      }}
    >
      {children}
    </LocationContext.Provider>
  );
};

export const useLocation = (): LocationContextType => {
  const context = useContext(LocationContext);
  if (!context) {
    throw new Error('useLocation must be used within a LocationProvider');
  }
  return context;
};
