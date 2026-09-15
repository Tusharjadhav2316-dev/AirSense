import React from 'react';
import { NavLink } from 'react-router-dom';
import { Home, LineChart, GitCompare, MessageSquare, Bell, Settings } from 'lucide-react';

export type NavTab = 'home' | 'trends' | 'compare' | 'chat' | 'alerts' | 'settings';

export interface BottomNavProps {
  activeTab?: NavTab;
  onTabChange?: (tab: NavTab) => void;
  className?: string;
}

export const BottomNav: React.FC<BottomNavProps> = ({
  activeTab,
  onTabChange,
  className = '',
}) => {
  const tabs: Array<{ id: NavTab; to: string; label: string; icon: React.ComponentType<{ className?: string }> }> = [
    { id: 'home', to: '/dashboard', label: 'Home', icon: Home },
    { id: 'trends', to: '/trends', label: 'Trends', icon: LineChart },
    { id: 'compare', to: '/compare', label: 'Compare', icon: GitCompare },
    { id: 'chat', to: '/chat', label: 'Chat', icon: MessageSquare },
    { id: 'alerts', to: '/alerts', label: 'Alerts', icon: Bell },
    { id: 'settings', to: '/settings', label: 'Settings', icon: Settings },
  ];

  return (
    <nav
      aria-label="Mobile Navigation"
      className={`fixed bottom-0 left-0 right-0 z-40 bg-white/95 backdrop-blur-md border-t border-slateInk/15 px-2 py-1 shadow-lg md:hidden ${className}`}
    >
      <div className="max-w-md mx-auto flex items-center justify-between">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          return (
            <NavLink
              key={tab.id}
              to={tab.to}
              onClick={() => {
                if (onTabChange) onTabChange(tab.id);
              }}
              className={({ isActive }) => {
                const active = activeTab ? activeTab === tab.id : isActive;
                return `flex flex-col items-center justify-center gap-0.5 min-h-[46px] min-w-[44px] py-1 px-1.5 rounded-xl transition-all cursor-pointer ${
                  active
                    ? 'text-clearSky font-semibold bg-clearSky/10'
                    : 'text-slateInk hover:text-deepAtmosphere hover:bg-mistWhite'
                }`;
              }}
            >
              <Icon className="w-4.5 h-4.5 shrink-0" />
              <span className="text-[10px] tracking-tight">{tab.label}</span>
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
};
