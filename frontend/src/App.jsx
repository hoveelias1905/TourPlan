import React, { useState } from 'react';
import ChatInterface from './components/ChatInterface';
import VerticalTimeline from './components/VerticalTimeline';
import ItineraryMap from './components/ItineraryMap';
import { Compass, Palmtree, Map, Trees } from 'lucide-react';

export default function App() {
  const [itinerary, setItinerary] = useState(null);
  const [hoveredDay, setHoveredDay] = useState(null);
  const [activeSessionId, setActiveSessionId] = useState('');

  // Handle itinerary updates from chat parser
  const handleItineraryUpdate = (newItinerary) => {
    setItinerary(newItinerary);
  };

  return (
    <div className="flex flex-col h-screen w-screen bg-[#f8fafc] text-slate-800 overflow-hidden font-sans">
      {/* Main Glass Header */}
      <header className="px-6 py-3 border-b border-slate-200/80 bg-white/80 backdrop-blur-md flex items-center justify-between z-10 shrink-0 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-safari-600 to-amber-400 flex items-center justify-center shadow-lg shadow-safari-500/20">
            <Compass className="w-6 h-6 text-white animate-spin-slow" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-slate-900 flex items-center gap-1.5 leading-none">
              TourPlan AI
              <span className="text-[10px] bg-amber-100 text-amber-800 font-bold border border-amber-200 px-2 py-0.5 rounded-md uppercase">Zimbabwe</span>
            </h1>
            <p className="text-[10px] text-slate-500 mt-1">Localized Safari Concierge & Itinerary Planner</p>
          </div>
        </div>
      </header>

      {/* Main Layout Area - Split Screen (Left 40%, Right 60% on desktop) */}
      <main className="flex-1 flex flex-col md:flex-row overflow-hidden p-4 gap-4">
        
        {/* Left Side: Sleek Scrollable Chat Interface (40% width) */}
        <div className="w-full md:w-[40%] flex flex-col h-[50%] md:h-full shrink-0">
          <ChatInterface 
            onItineraryUpdate={handleItineraryUpdate}
            activeSessionId={activeSessionId}
            setActiveSessionId={setActiveSessionId}
          />
        </div>

        {/* Right Side: Interactive Dashboard Map & Timeline (60% width) */}
        <div className="w-full md:w-[60%] flex flex-col h-[50%] md:h-full gap-4 overflow-hidden">
          
          {/* Vertical Timeline Card (Top Stack) */}
          <div className="h-[45%] shrink-0">
            <VerticalTimeline 
              itinerary={itinerary}
              hoveredDay={hoveredDay}
              setHoveredDay={setHoveredDay}
            />
          </div>

          {/* Dynamic Map Wrapper View (Bottom Stack) */}
          <div className="flex-1 min-h-0 relative">
            <ItineraryMap 
              coordinates={itinerary ? itinerary.timeline : []}
              hoveredDay={hoveredDay}
              setHoveredDay={setHoveredDay}
            />
          </div>

        </div>

      </main>
    </div>
  );
}
