import React from 'react';
import { Calendar, MapPin, Compass, Eye, ShieldAlert } from 'lucide-react';

export default function VerticalTimeline({ itinerary, hoveredDay, setHoveredDay }) {
  if (!itinerary || !itinerary.timeline || itinerary.timeline.length === 0) {
    return (
      <div className="glass-panel p-8 rounded-xl h-full flex flex-col items-center justify-center text-center text-slate-500 min-h-[220px]">
        <Compass className="w-12 h-12 text-safari-500 mb-3 animate-pulse" />
        <h3 className="text-lg font-semibold text-slate-700 mb-1">No Active Itinerary</h3>
        <p className="text-sm max-w-md">
          Ask the chat assistant to plan a safari or highlight spots in Zimbabwe (e.g., "Plan a 3-day Hwange safari") to see your interactive timeline and map route populate.
        </p>
      </div>
    );
  }

  return (
    <div className="glass-panel p-6 rounded-xl flex flex-col h-full overflow-hidden border border-slate-200/60 shadow-lg">
      {/* Header section with destination info */}
      <div className="flex items-center justify-between border-b border-slate-200/60 pb-4 mb-4">
        <div>
          <div className="text-xs uppercase tracking-widest text-safari-600 font-bold">Planned Itinerary</div>
          <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2 mt-1">
            <Calendar className="w-5 h-5 text-safari-500" />
            {itinerary.destination || "Zimbabwe Journey"}
          </h2>
        </div>
        <div className="text-xs bg-safari-50 border border-safari-200 px-3 py-1.5 rounded-full text-safari-700 font-bold shadow-sm">
          {itinerary.timeline.length} Days
        </div>
      </div>

      {/* Scrollable timeline container */}
      <div className="flex-1 overflow-y-auto pr-1 space-y-4 max-h-[350px]">
        <div className="relative border-l-2 border-dashed border-slate-200 ml-4 pl-6 space-y-6 py-2">
          {itinerary.timeline.map((dayItem, index) => {
            const isHovered = hoveredDay === dayItem.day;
            
            return (
              <div 
                key={`${dayItem.day}-${index}`}
                className="relative group transition-all duration-300"
                onMouseEnter={() => setHoveredDay(dayItem.day)}
                onMouseLeave={() => setHoveredDay(null)}
              >
                {/* Timeline circle pin */}
                <div 
                  className={`absolute -left-[35px] top-1 w-6 h-6 rounded-full border-2 flex items-center justify-center text-[10px] font-bold transition-all duration-300 ${
                    isHovered 
                      ? 'bg-amber-500 border-white text-white scale-110 shadow-lg shadow-amber-500/20' 
                      : 'bg-white border-slate-300 text-slate-500 group-hover:border-safari-500 group-hover:text-safari-700 shadow-sm'
                  }`}
                >
                  {dayItem.day}
                </div>

                {/* Day Card details */}
                <div 
                  className={`p-4 rounded-lg transition-all duration-300 border ${
                    isHovered 
                      ? 'bg-safari-50 border-safari-200 shadow-md translate-x-1' 
                      : 'bg-white/40 border-slate-200/40 hover:border-slate-300 hover:bg-white/80'
                  }`}
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 mb-2">
                    <span className="text-xs text-amber-600 font-bold uppercase tracking-wider">
                      Day {dayItem.day} &bull; {dayItem.activity_title}
                    </span>
                    <span className="text-xs text-slate-500 flex items-center gap-1 font-medium">
                      <MapPin className="w-3 h-3 text-safari-500" />
                      {dayItem.location_name}
                    </span>
                  </div>
                  <h3 className="text-sm font-semibold text-slate-800 mb-1">
                    {dayItem.activity_title}
                  </h3>
                  <p className="text-xs text-slate-600 leading-relaxed">
                    {dayItem.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
