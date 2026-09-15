import React, { createContext, useContext, useState, useEffect } from 'react';
import type { User, HealthProfile, LoginRequest, RegisterRequest } from '../types';
import {
  loginUser as apiLogin,
  registerUser as apiRegister,
  oauthLoginUser as apiOAuthLogin,
  getCurrentUser,
  updateUserProfile,
} from '../api/client';
import { authenticateWithGoogle } from '../api/google-auth';

interface AuthContextType {
  user: User | null;
  token: string | null;
  healthProfile: HealthProfile;
  homeLocation: string;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (credentials: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  signInWithGoogle: (options?: { healthProfile?: HealthProfile; homeLocation?: string }) => Promise<void>;
  signInWithApple: (options?: { healthProfile?: HealthProfile; homeLocation?: string }) => Promise<void>;
  logout: () => void;
  setHealthProfile: (profile: HealthProfile) => Promise<void>;
  setHomeLocation: (location: string) => Promise<void>;
}

const TOKEN_KEY = 'airsense_auth_token';

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState<User | null>(null);
  const [healthProfile, setHealthProfileState] = useState<HealthProfile>('none');
  const [homeLocation, setHomeLocationState] = useState<string>('Pune');
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Initialize user from stored token on app load
  useEffect(() => {
    async function initAuth() {
      if (token) {
        try {
          const userData = await getCurrentUser(token);
          setUser(userData);
          setHealthProfileState(userData.health_profile || 'none');
          setHomeLocationState(userData.home_location || 'Pune');
        } catch (err) {
          console.warn('Invalid or expired token, logging out.');
          localStorage.removeItem(TOKEN_KEY);
          setToken(null);
          setUser(null);
        }
      }
      setIsLoading(false);
    }
    initAuth();
  }, [token]);

  const login = async (credentials: LoginRequest) => {
    const res = await apiLogin(credentials);
    localStorage.setItem(TOKEN_KEY, res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    setHealthProfileState(res.user.health_profile || 'none');
    setHomeLocationState(res.user.home_location || 'Pune');
  };

  const register = async (data: RegisterRequest) => {
    const res = await apiRegister(data);
    localStorage.setItem(TOKEN_KEY, res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    setHealthProfileState(res.user.health_profile || 'none');
    setHomeLocationState(res.user.home_location || 'Pune');
  };

  const signInWithGoogle = async (options?: { healthProfile?: HealthProfile; homeLocation?: string }) => {
    const { idToken } = await authenticateWithGoogle();
    const res = await apiOAuthLogin({
      provider: 'google',
      id_token: idToken,
      health_profile: options?.healthProfile || healthProfile,
      home_location: options?.homeLocation || homeLocation,
    });
    localStorage.setItem(TOKEN_KEY, res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    setHealthProfileState(res.user.health_profile || 'none');
    setHomeLocationState(res.user.home_location || 'Pune');
  };

  const signInWithApple = async (_options?: { healthProfile?: HealthProfile; homeLocation?: string }) => {
    throw new Error('Apple Sign-In is not currently configured on this server.');
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setHealthProfileState('none');
  };

  const setHealthProfile = async (profile: HealthProfile) => {
    setHealthProfileState(profile);
    if (user) {
      setUser({ ...user, health_profile: profile });
    }
    if (token) {
      try {
        const updated = await updateUserProfile(token, { health_profile: profile });
        setUser(updated);
      } catch (err) {
        console.warn('Failed to persist health profile update to backend:', err);
      }
    }
  };

  const setHomeLocation = async (location: string) => {
    setHomeLocationState(location);
    if (user) {
      setUser({ ...user, home_location: location });
    }
    if (token) {
      try {
        const updated = await updateUserProfile(token, { home_location: location });
        setUser(updated);
      } catch (err) {
        console.warn('Failed to persist home location update to backend:', err);
      }
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        healthProfile,
        homeLocation,
        isAuthenticated: !!token && !!user,
        isLoading,
        login,
        register,
        signInWithGoogle,
        signInWithApple,
        logout,
        setHealthProfile,
        setHomeLocation,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
