import React, { useState, useRef, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  MessageSquare,
  Send,
  PlusCircle,
  BrainCircuit,
  Bot,
  User as UserIcon,
  Sparkles,
  Info,
  MapPin,
  Clock,
  HelpCircle
} from 'lucide-react';
import {
  Button,
  SourcesPill,
  LocationSelector,
} from '../components';
import { sendChatMessage, fetchAQICurrent } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useLocation } from '../context/LocationContext';
import type { ChatMessageItem } from '../types';

interface MessageState {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  sources?: string[];
  timestamp: string;
  locationContext?: string;
}

const SUGGESTED_PROMPTS = [
  'Should I go for a run right now?',
  'What precautions should sensitive groups take?',
  'Why is the air quality at this level?',
  'What is the primary pollutant concern?'
];

export const ChatPage: React.FC = () => {
  const { healthProfile } = useAuth();
  const { selectedLocation } = useLocation();
  const [inputMessage, setInputMessage] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);

  // Query current live environmental telemetry for the active location context header
  const aqiQuery = useQuery({
    queryKey: ['aqiCurrent', selectedLocation.latitude, selectedLocation.longitude, selectedLocation.name],
    queryFn: () => fetchAQICurrent(selectedLocation.name, selectedLocation.latitude, selectedLocation.longitude),
    staleTime: 1000 * 60 * 3, // 3 minutes
  });

  const [messages, setMessages] = useState<MessageState[]>([
    {
      id: 'init-1',
      sender: 'assistant',
      text: `Hello! I am AirSense AI, your WHO and EPA grounded health reasoning assistant for ${selectedLocation.name}. How can I assist you with outdoor safety, activity timing, or respiratory precautions today?`,
      sources: ['WHO Global Air Quality Guidelines (2021)', 'US EPA Air Quality Index Guidance'],
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false }),
      locationContext: selectedLocation.name,
    },
  ]);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const prevLocRef = useRef<string>(selectedLocation.name);
  const prevProfileRef = useRef<string>(healthProfile);

  // When health profile changes, announce context switch
  useEffect(() => {
    if (prevProfileRef.current !== healthProfile) {
      const timeNow = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
      const profileLabel = healthProfile === 'none' ? 'General Population' : healthProfile.replace('_', ' ');
      setMessages((prev) => [
        ...prev,
        {
          id: `prof-switch-${Date.now()}`,
          sender: 'assistant',
          text: `Health context updated to ${profileLabel}. All subsequent health guidance and precautions will be tailored to this profile.`,
          sources: ['WHO Global Air Quality Guidelines (2021)', 'US EPA Air Quality Index Guidance'],
          timestamp: timeNow,
          locationContext: selectedLocation.name,
        },
      ]);
      prevProfileRef.current = healthProfile;
    }
  }, [healthProfile, selectedLocation.name]);

  // When location changes, add contextual notice or refresh welcome
  useEffect(() => {
    if (prevLocRef.current !== selectedLocation.name) {
      const timeNow = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
      setMessages((prev) => [
        ...prev,
        {
          id: `loc-switch-${Date.now()}`,
          sender: 'assistant',
          text: `Active location switched to ${selectedLocation.name}${selectedLocation.country ? `, ${selectedLocation.country}` : ''}. All new responses are grounded in real-time ${selectedLocation.name} atmospheric measurements.`,
          sources: ['Open-Meteo Air Quality API', 'WHO Global Air Quality Guidelines (2021)'],
          timestamp: timeNow,
          locationContext: selectedLocation.name,
        },
      ]);
      prevLocRef.current = selectedLocation.name;
    }
  }, [selectedLocation.name, selectedLocation.country]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const executeSend = async (textToSend: string) => {
    const userText = textToSend.trim();
    if (!userText || loading) return;

    const timeNow = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
    const userMsgId = `user-${Date.now()}`;
    const newMsg: MessageState = {
      id: userMsgId,
      sender: 'user',
      text: userText,
      timestamp: timeNow,
      locationContext: selectedLocation.name,
    };

    setMessages((prev) => [...prev, newMsg]);
    setInputMessage('');
    setLoading(true);

    try {
      const historyPayload: ChatMessageItem[] = messages.slice(-6).map((m) => ({
        role: m.sender,
        content: m.text,
      }));

      const res = await sendChatMessage(
        selectedLocation.name,
        healthProfile,
        userText,
        historyPayload,
        selectedLocation.latitude,
        selectedLocation.longitude
      );

      setMessages((prev) => [
        ...prev,
        {
          id: `asst-${Date.now()}`,
          sender: 'assistant',
          text: res.response,
          sources: res.sources,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false }),
          locationContext: selectedLocation.name,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          sender: 'assistant',
          text: `I encountered an issue processing your query for ${selectedLocation.name}: ${err.message || 'Server notice'}. Based on standard WHO guidelines, limit prolonged intense exertion if particulate levels are elevated.`,
          sources: ['WHO Global Air Quality Guidelines (2021)'],
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false }),
          locationContext: selectedLocation.name,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    executeSend(inputMessage);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      executeSend(inputMessage);
    }
  };

  const handleNewChat = () => {
    setMessages([
      {
        id: `init-${Date.now()}`,
        sender: 'assistant',
        text: `New conversation started for ${selectedLocation.name}. How can I assist you with outdoor safety, activity timing, or respiratory precautions today?`,
        sources: ['WHO Global Air Quality Guidelines (2021)', 'US EPA Air Quality Index Guidance'],
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false }),
        locationContext: selectedLocation.name,
      },
    ]);
  };

  const currentAQI = aqiQuery.data?.aqi;
  const currentCategory = aqiQuery.data?.category || 'Moderate';
  const dominantPollutant = aqiQuery.data?.dominant_pollutant || 'PM2.5';
  const rawTimestamp = aqiQuery.data?.timestamp;

  const formattedObservationTime = rawTimestamp
    ? (() => {
        try {
          const d = new Date(rawTimestamp);
          return isNaN(d.getTime()) ? rawTimestamp : d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
        } catch {
          return rawTimestamp;
        }
      })()
    : null;

  return (
    <div className="space-y-4 flex flex-col min-h-[calc(100vh-140px)]">
      {/* Top Header Bar — Clean Light Card */}
      <header className="rounded-2xl bg-white border border-slateInk/15 p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-clearSky/15 border border-clearSky/30 flex items-center justify-center text-clearSky shadow-xs">
              <MessageSquare className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-display font-bold text-lg text-deepAtmosphere tracking-tight">
                  AirSense AI Health Chat
                </h1>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold bg-clearSky/15 text-clearSky border border-clearSky/30">
                  WHO / EPA Grounded
                </span>
              </div>
              <p className="text-xs text-slateInk">
                Evidence-grounded conversational reasoning engine
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <LocationSelector />

            <Button
              variant="secondary"
              size="sm"
              onClick={handleNewChat}
              leftIcon={<PlusCircle className="w-3.5 h-3.5" />}
              className="text-xs min-h-[38px]"
            >
              New Chat
            </Button>
          </div>
        </div>
      </header>

      {/* Atmospheric Context Sub-Bar */}
      <div className="bg-white border border-slateInk/15 rounded-xl py-2.5 px-4 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-mono">
          <div className="flex items-center gap-2 text-slateInk flex-wrap">
            <span className="flex items-center gap-1 text-deepAtmosphere font-sans font-semibold">
              <MapPin className="w-3.5 h-3.5 text-clearSky" />
              {selectedLocation.name}{selectedLocation.country ? `, ${selectedLocation.country}` : ''}
            </span>
            <span className="text-[11px] text-slateInk">
              ({selectedLocation.latitude.toFixed(2)}°, {selectedLocation.longitude.toFixed(2)}°)
            </span>

            {formattedObservationTime && (
              <span className="flex items-center gap-1 text-slateInk pl-2 border-l border-slateInk/20">
                <Clock className="w-3 h-3 text-hazyAmber" />
                Observed: <strong className="text-deepAtmosphere">{formattedObservationTime}</strong>
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {currentAQI !== undefined && (
              <div className="flex items-center gap-1.5">
                <span className="text-slateInk font-sans text-[11px]">Live AQI:</span>
                <span className="font-mono font-bold text-deepAtmosphere">{currentAQI}</span>
                <span className="text-slateInk text-[10px]">({currentCategory} • {dominantPollutant})</span>
              </div>
            )}
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-sans font-medium bg-blue-50 text-blue-700 border border-blue-200 capitalize">
              {healthProfile === 'none' ? 'General' : healthProfile.replace('_', ' ')}
            </span>
          </div>
        </div>
      </div>

      {/* Main Conversation Flow Container */}
      <div className="w-full flex-1 space-y-4 overflow-y-auto min-h-[340px]" aria-label="Conversation Messages">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex items-start gap-3 ${msg.sender === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
          >
            {/* Avatar */}
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 border ${
                msg.sender === 'user'
                  ? 'bg-deepAtmosphere text-white border-deepAtmosphere shadow-xs'
                  : 'bg-clearSky/15 border-clearSky/30 text-clearSky shadow-xs'
              }`}
            >
              {msg.sender === 'user' ? <UserIcon className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            {/* Bubble Container */}
            <div className="max-w-[88%] sm:max-w-[78%] space-y-1.5">
              <div
                className={`p-4 rounded-2xl shadow-xs ${
                  msg.sender === 'user'
                    ? 'bg-deepAtmosphere text-white rounded-tr-none'
                    : 'bg-white border border-slateInk/15 text-deepAtmosphere rounded-tl-none'
                }`}
              >
                <p className="text-sm font-sans leading-relaxed whitespace-pre-wrap">{msg.text}</p>

                {/* Grounding Source Citations */}
                {msg.sender === 'assistant' && msg.sources && msg.sources.length > 0 && (
                  <div className="mt-3 pt-2.5 border-t border-slateInk/10">
                    <SourcesPill sources={msg.sources} />
                  </div>
                )}
              </div>

              <div className={`flex items-center gap-2 text-[10px] font-mono text-slateInk ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                <span>{msg.timestamp}</span>
                {msg.locationContext && (
                  <span>• {msg.locationContext}</span>
                )}
              </div>
            </div>
          </div>
        ))}

        {/* Loading Indicator */}
        {loading && (
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-clearSky/15 border border-clearSky/30 text-clearSky flex items-center justify-center animate-spin">
              <Sparkles className="w-4 h-4" />
            </div>
            <div className="p-4 rounded-2xl bg-white border border-clearSky/40 text-xs text-clearSky font-medium shadow-xs animate-pulse flex items-center gap-2">
              <BrainCircuit className="w-4 h-4" />
              <span>Grounded reasoning for {selectedLocation.name} via WHO & EPA standards...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Prompt Chips */}
      <div className="w-full pt-2">
        <div className="flex items-center gap-1.5 overflow-x-auto py-1 scrollbar-none">
          <span className="text-[11px] text-slateInk font-medium flex items-center gap-1 shrink-0">
            <HelpCircle className="w-3.5 h-3.5 text-clearSky" />
            Quick:
          </span>
          {SUGGESTED_PROMPTS.map((prompt, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => executeSend(prompt)}
              disabled={loading}
              className="px-3 py-1.5 rounded-full text-xs bg-white border border-slateInk/20 text-slateInk hover:text-deepAtmosphere hover:border-clearSky transition-colors shrink-0 shadow-2xs disabled:opacity-50 cursor-pointer"
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>

      {/* Composer Container */}
      <div className="bg-white rounded-2xl border border-slateInk/15 p-3.5 shadow-xs space-y-2">
        {/* Medical & Environmental Disclaimer */}
        <div className="flex items-center justify-center gap-1.5 text-[11px] text-slateInk text-center">
          <Info className="w-3 h-3 text-hazyAmber shrink-0" />
          <span>AirSense guidance is grounded in public health standards and does not constitute individual medical diagnosis.</span>
        </div>

        <form onSubmit={handleFormSubmit} className="flex items-center gap-2">
          <input
            type="text"
            placeholder={`Ask a question about air quality in ${selectedLocation.name}...`}
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={loading}
            className="flex-1 px-4 py-2.5 rounded-xl bg-mistWhite border border-slateInk/20 text-sm text-deepAtmosphere placeholder-slateInk focus:outline-none focus:border-clearSky focus:bg-white disabled:opacity-50 transition-colors"
            aria-label="Ask a question about air quality"
          />
          <Button
            type="submit"
            variant="primary"
            size="md"
            disabled={loading || !inputMessage.trim()}
            leftIcon={<Send className="w-4 h-4" />}
            className="min-h-[42px]"
          >
            Send
          </Button>
        </form>
      </div>
    </div>
  );
};
