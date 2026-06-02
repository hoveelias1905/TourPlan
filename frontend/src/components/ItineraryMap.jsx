import React, { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet';
import L from 'leaflet';

// Helper component to dynamically fly the map viewport to fit coordinates or focus on active marker
function MapController({ coordinates, hoveredDay }) {
  const map = useMap();

  useEffect(() => {
    if (!coordinates || coordinates.length === 0) {
      // Default to Zimbabwe center if no itinerary is loaded
      map.setView([-19.0154, 29.1549], 6);
      return;
    }

    if (hoveredDay !== null) {
      // Find the coordinate matching the hovered day
      const target = coordinates.find(c => c.day === hoveredDay);
      if (target) {
        map.setView([target.lat, target.lng], 10, { animate: true, duration: 1 });
        return;
      }
    }

    // Fit map bounds to encompass all points in the itinerary
    const bounds = coordinates.map(c => [c.lat, c.lng]);
    map.fitBounds(bounds, { padding: [50, 50], maxZoom: 12, animate: true, duration: 1.5 });
  }, [coordinates, hoveredDay, map]);

  return null;
}

// Function to generate sleek custom HTML marker icons containing the day number
const createCustomIcon = (dayNumber, isHovered) => {
  return L.divIcon({
    className: 'custom-map-marker',
    html: `
      <div class="relative flex items-center justify-center">
        ${isHovered ? '<div class="marker-pulse"></div>' : ''}
        <div class="w-8 h-8 rounded-full border-2 flex items-center justify-center text-xs font-bold shadow-lg transition-all duration-300 ${
          isHovered 
            ? 'bg-amber-500 border-white text-white scale-125 z-50' 
            : 'bg-safari-500 border-white text-white z-10'
        }">
          ${dayNumber}
        </div>
      </div>
    `,
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -16]
  });
};

export default function ItineraryMap({ coordinates, hoveredDay, setHoveredDay }) {
  // Extract simple lat/lng array for drawing connecting lines
  const routePositions = (coordinates || []).map(item => [item.lat, item.lng]);

  return (
    <div className="w-full h-full relative rounded-xl overflow-hidden border border-slate-200/60 shadow-lg bg-slate-100">
      {/* Fallback label when map loading fails or during load */}
      <div className="absolute inset-0 bg-slate-100 flex items-center justify-center text-slate-400 pointer-events-none z-0">
        Loading Zimbabwe Map Canvas...
      </div>

      <MapContainer
        center={[-19.0154, 29.1549]}
        zoom={6}
        scrollWheelZoom={true}
        className="w-full h-full z-10"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
          url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png"
        />

        {coordinates && coordinates.map((point, index) => (
          <Marker
            key={`${point.day}-${index}`}
            position={[point.lat, point.lng]}
            icon={createCustomIcon(point.day, hoveredDay === point.day)}
            eventHandlers={{
              mouseover: () => setHoveredDay(point.day),
              mouseout: () => setHoveredDay(null),
            }}
          >
            <Popup className="custom-popup">
              <div className="p-1 font-sans">
                <div className="text-xs font-bold text-amber-600 uppercase tracking-wider">Day {point.day}</div>
                <div className="text-sm font-semibold text-slate-800">{point.location_name}</div>
                <div className="text-xs text-slate-600 mt-1 font-medium">{point.activity_title}</div>
              </div>
            </Popup>
          </Marker>
        ))}

        {routePositions.length > 1 && (
          <Polyline
            positions={routePositions}
            color="#ea580c"
            weight={3}
            opacity={0.8}
            dashArray="8, 8"
          />
        )}

        <MapController coordinates={coordinates} hoveredDay={hoveredDay} />
      </MapContainer>
      
      {/* Legend overlay */}
      <div className="absolute bottom-4 left-4 bg-white/95 backdrop-blur border border-slate-200/80 p-3 rounded-lg z-20 text-xs shadow-md max-w-xs pointer-events-none text-slate-800">
        <div className="font-bold text-slate-900 mb-1">Zimbabwe Route Map</div>
        <div className="flex items-center gap-2 text-slate-600 font-medium">
          <span className="w-4 h-0.5 border-t-2 border-dashed border-safari-500"></span>
          <span>Travel Route (Sequential Days)</span>
        </div>
      </div>
    </div>
  );
}
