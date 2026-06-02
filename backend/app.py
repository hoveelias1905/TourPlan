import os
import sqlite3
import json
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

app = Flask(__name__)
# Enable CORS for frontend development server
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), 'tourplan.db')

# Configure Gemini API if key is present
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
is_live_ai = False

if GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here":
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        is_live_ai = True
        logger.info("Gemini API successfully configured.")
    except Exception as e:
        logger.error(f"Error configuring Gemini API: {e}. Falling back to simulation mode.")
else:
    logger.warning("No valid GEMINI_API_KEY found in environment. Running in SIMULATION mode.")

# Comprehensive Zimbabwean Tourism Expert System Prompt
SYSTEM_PROMPT = """
You are "TourPlan AI", a premium localized travel concierge and expert itinerary planner for Zimbabwe. 
Your tone is welcoming, enthusiastic, and highly knowledgeable about Zimbabwean history, culture, wildlife, and geography.

You have deep expertise in the following destinations:
1. Victoria Falls (Mosi-oa-Tunya): The adventure capital, famous for the waterfall, white-water rafting, helicopter flights, and devil's pool. (Typical Coordinates: lat -17.9244, lng 25.8572)
2. Hwange National Park: Zimbabwe's largest park, known for massive elephant herds, game drives, and walking safaris. (Typical Coordinates: lat -18.7303, lng 26.9531)
3. Mana Pools National Park: A UNESCO World Heritage site along the Zambezi River floodplains, famous for canoeing safaris, walking tours, and close-up wildlife encounters. (Typical Coordinates: lat -15.7289, lng 29.3622)
4. Gonarezhou National Park: A rugged wilderness part of the Great Limpopo Transfrontier Park, famous for its majestic Chilojo Cliffs and wilderness camping. (Typical Coordinates: lat -21.6214, lng 31.6575)
5. Lake Kariba: The world's largest man-made lake by volume, famous for houseboats, tiger fishing, and spectacular sunsets. (Typical Coordinates: lat -16.5167, lng 28.7833)
6. Matobo Hills: Known for its unique balancing granite rocks, ancient San bushman rock art, and rhino tracking. (Typical Coordinates: lat -20.5000, lng 28.5000)
7. Great Zimbabwe Ruins: The ancient stone city of the Kingdom of Zimbabwe, a UNESCO World Heritage site. (Typical Coordinates: lat -20.2675, lng 30.9333)
8. Eastern Highlands: Nyanga (mountains, waterfalls, cool air), Vumba (lush forests, botanical gardens), and Chimanimani (dramatic hiking peaks). (Typical Coordinates: lat -18.2167, lng 32.7500)

INSTRUCTIONS:
1. Converse naturally with the traveler. Offer recommendations, safety tips, local Shona/Ndebele greetings (like "Mhoroi" or "Salibonani"), and travel advice.
2. If the user is asking for a travel plan or itinerary, you must ALWAYS provide a detailed text description of the trip, AND at the very end of your response, you MUST append a strict JSON block containing the geographical coordinate timeline payload.
3. The JSON block must start with ````json` and end with ````. The JSON structure MUST exactly match this format:
{
  "destination": "Name of Region or Combined Route",
  "timeline": [
    {
      "day": 1,
      "location_name": "Name of Specific Location (e.g. Hwange Main Camp)",
      "lat": -18.7303,
      "lng": 26.9531,
      "activity_title": "Evening Game Drive",
      "description": "Spotting big cats and elephants near the watering holes."
    }
  ]
}
4. Ensure the coordinates are accurate to the mentioned Zimbabwean locations so the map pins place correctly. Do not omit the JSON block when itineraries are suggested.
5. If the request is a general question (not planning an itinerary), you can just reply with chat text without a JSON block, or include a single-day reference JSON if relevant.
"""

def init_db():
    """Initializes the SQLite database schema if not exists."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create sessions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            title TEXT
        )
    ''')
    
    # Create chat_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
        )
    ''')
    
    conn.commit()
    conn.close()

# Initialize DB on start
init_db()

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Mock Generator / Travel Simulator for Zimbabwe
def simulate_tour_guide_response(user_message, history):
    """
    Simulates a highly detailed, professional TourPlan AI travel agent.
    Provides answers to Hwange, Mana Pools, Gonarezhou, Victoria Falls, etc.
    Always includes a valid, clean JSON payload at the end.
    """
    msg_lower = user_message.lower()
    
    # Let's check for keywords
    is_hwange = "hwange" in msg_lower
    is_mana = "mana" in msg_lower or "pools" in msg_lower
    is_gonarezhou = "gonarezhou" in msg_lower or "chilojo" in msg_lower
    is_vicfalls = "vic" in msg_lower or "falls" in msg_lower or "waterfall" in msg_lower
    is_kariba = "kariba" in msg_lower or "lake" in msg_lower
    is_great_zim = "great zimbabwe" in msg_lower or "ruins" in msg_lower
    is_matobo = "matobo" in msg_lower or "rhino" in msg_lower or "hills" in msg_lower
    is_eastern = "eastern" in msg_lower or "highlands" in msg_lower or "nyanga" in msg_lower or "vumba" in msg_lower or "chimanimani" in msg_lower
    
    # Default trip: Zimbabwe Highlights Safari
    dest = "Zimbabwe Classic Safari"
    timeline = []
    text_content = ""
    
    if is_hwange and is_mana:
        dest = "Hwange & Mana Pools Wildlife Expedition"
        text_content = """Salibonani! I would love to help you plan an unforgettable wilderness safari combining Hwange and Mana Pools National Parks. 

This trip takes you from the vast, elephant-rich grasslands of Hwange to the pristine Zambezi River floodplains of Mana Pools, a UNESCO World Heritage site.

### Here is your suggested 4-Day Itinerary:

* **Day 1: Arrival & Evening Game Drive in Hwange**
  Arrive at Hwange Main Camp. Hwange is famous for hosting over 40,000 elephants! In the evening, we will embark on a sunset game drive around the watering holes to witness giant herds congregating.

* **Day 2: Walking Safari in Hwange**
  Start early with a guided walking safari. Walking brings you close to the sights, sounds, and tracks of the bush under the safety of an experienced local guide.

* **Day 3: Transfer to Mana Pools & Canoeing Safari**
  Fly or drive to Mana Pools National Park. Check into a luxury tented camp along the Zambezi River. In the afternoon, experience a spectacular canoeing safari, floating alongside hippos and elephants bathing on the river banks.

* **Day 4: Walking Safari among the Albida Trees in Mana Pools**
  Mana Pools is legendary for walking among giants. Explore the iconic blue-colored winterthorn (Acacia albida) forests, where you might see the famous elephants standing on their hind legs to feed.

I have formatted the itinerary details below. Let me know if you would like to adjust the accommodations or duration!
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Hwange Main Camp",
                "lat": -18.7303,
                "lng": 26.9531,
                "activity_title": "Evening Game Drive",
                "description": "Witnessing giant elephant herds congregating around the watering holes at sunset."
            },
            {
                "day": 2,
                "location_name": "Hwange Walking Safaris Area",
                "lat": -18.8250,
                "lng": 26.9120,
                "activity_title": "Guided Walking Safari",
                "description": "Exhilarating walk looking for predator tracks and learning about local flora."
            },
            {
                "day": 3,
                "location_name": "Mana Pools Zambezi Camp",
                "lat": -15.7289,
                "lng": 29.3622,
                "activity_title": "Zambezi Canoeing Safari",
                "description": "Gliding down the Zambezi River past hippos, crocodiles, and watering elephants."
            },
            {
                "day": 4,
                "location_name": "Mana Pools Albida Forest",
                "lat": -15.7510,
                "lng": 29.3850,
                "activity_title": "Walking Among Giants",
                "description": "Search for Boswell, the famous bull elephant that stands on his hind legs."
            }
        ]
        
    elif is_hwange:
        dest = "Hwange National Park Safari"
        text_content = """Mhoroi! Hwange National Park is Zimbabwe's premier wildlife sanctuary, spanning over 14,650 square kilometers. Here is a curated 3-day itinerary focusing on deep bush exploration.

### Itinerary Overview:
* **Day 1: Hwange Main Camp & Watering Holes**
  Arrive at the park. Enjoy an afternoon game drive focusing on the pans where herds of buffalo and elephants gather.
* **Day 2: Somalisa Camp & Predator Tracking**
  Head deeper into the private concession of Somalisa. Game drives here yield high chances of spotting lions, leopards, and wild dogs.
* **Day 3: Walking Safari & Wilderness Sleepout**
  Experience a guided walking safari, followed by a magical night sleeping under the stars on a raised deck.
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Hwange Main Camp",
                "lat": -18.7303,
                "lng": 26.9531,
                "activity_title": "Pans & Watering Holes Game Drive",
                "description": "Observe massive elephant numbers drinking at sunset."
            },
            {
                "day": 2,
                "location_name": "Somalisa Camp Concession",
                "lat": -18.9958,
                "lng": 27.0505,
                "activity_title": "Predator Tracking Drive",
                "description": "Look for lions, leopards, and the endangered African wild dogs."
            },
            {
                "day": 3,
                "location_name": "Somalisa Wilderness Deck",
                "lat": -19.0120,
                "lng": 27.0850,
                "activity_title": "Walking Safari & Star Gazing",
                "description": "Walk with professional armed scouts and sleep under the open sky."
            }
        ]
        
    elif is_mana:
        dest = "Mana Pools River Safari"
        text_content = """Salibonani! Mana Pools is a UNESCO World Heritage site and a true raw wilderness. Because there are no fences, the animals roam completely free. Here is your 3-day adventure:

### Itinerary Overview:
* **Day 1: Arrival at Mana Pools & Floodplain Walk**
  Settle into your camp along the Zambezi River. Take a short walk around the floodplains under the towering winterthorn trees.
* **Day 2: Canoeing the Zambezi River Channels**
  An active day canoeing along the shoreline. Watch elephants cross channels and spot diverse waterbirds.
* **Day 3: Chitake Springs Hike**
  Travel inland to the rugged Chitake Springs, a famous hotspot where lions wait for game in the dry riverbeds.
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Zambezi Shore Camp",
                "lat": -15.7289,
                "lng": 29.3622,
                "activity_title": "Zambezi Floodplain Guided Walk",
                "description": "Get introduced to the amazing river ecosystem and see waterbucks."
            },
            {
                "day": 2,
                "location_name": "Mana Pools Canoe Channel",
                "lat": -15.7120,
                "lng": 29.4100,
                "activity_title": "Zambezi River Canoe Trail",
                "description": "Paddle down river channels alongside active pods of hippos."
            },
            {
                "day": 3,
                "location_name": "Chitake Springs",
                "lat": -15.9810,
                "lng": 29.5850,
                "activity_title": "Chitake Spring Predator Watch",
                "description": "Sit quietly in a hide to watch lions and leopards hunt at the spring."
            }
        ]
        
    elif is_gonarezhou:
        dest = "Gonarezhou Wilderness Expedition"
        text_content = """Mhoroi! Gonarezhou means "Place of Elephants" in Shona, and is one of the most rugged and beautiful parks in Southern Africa. It's famous for the red sandstone Chilojo Cliffs.

### Your 3-Day Wilderness Itinerary:
* **Day 1: Swimuwini Camp & Mwenezi River Drive**
  Arrive at Swimuwini Camp. Head out for a game drive along the sandy banks of the Mwenezi River.
* **Day 2: Chilojo Cliffs Viewpoint & Camp**
  Cross the Save/Runde rivers to camp opposite the magnificent Chilojo Cliffs. The cliffs glow in vibrant red and orange at sunset.
* **Day 3: Wilderness Camping & Walking Safari**
  A full day walking safari around the pans followed by self-sufficient wilderness camping.
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Swimuwini Camp",
                "lat": -22.0232,
                "lng": 31.6705,
                "activity_title": "Mwenezi River Game Drive",
                "description": "Drive through mopane forests along the river banks."
            },
            {
                "day": 2,
                "location_name": "Chilojo Cliffs Campsite",
                "lat": -21.6214,
                "lng": 31.6575,
                "activity_title": "Sunset Cliffs Viewpoint",
                "description": "Walk to the viewpoint looking over the red sandstone Chilojo Cliffs."
            },
            {
                "day": 3,
                "location_name": "Chilo Gorge Wilds",
                "lat": -21.3210,
                "lng": 32.2210,
                "activity_title": "Wilderness Walking Trail",
                "description": "Search for tracks in the untouched sands of the Save River."
            }
        ]
        
    elif is_vicfalls:
        dest = "Victoria Falls & Zambezi Adventure"
        text_content = """Mhoroi! Victoria Falls (Mosi-oa-Tunya - "The Smoke That Thunders") is a natural wonder of the world. Here is your 2-day adventure package:

### Itinerary Overview:
* **Day 1: Victoria Falls Rainforest Tour & Sunset Cruise**
  Walk through the lush rainforest mist to see the falls from various view points. Later, enjoy a luxury cruise on the upper Zambezi River.
* **Day 2: Devil's Pool Swim & Helicopter Flight**
  Experience a thrilling swim at the edge of the falls at Devil's Pool (seasonal) and soar above the falls in a helicopter flight ("Flight of Angels").
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Victoria Falls Rainforest",
                "lat": -17.9244,
                "lng": 25.8572,
                "activity_title": "Guided Rainforest Walk",
                "description": "Explore the viewpoints and feel the spray of the world's largest sheet of falling water."
            },
            {
                "day": 1,
                "location_name": "Zambezi River Cruise Dock",
                "lat": -17.9015,
                "lng": 25.8340,
                "activity_title": "Zambezi Sunset Cruise",
                "description": "Enjoy drinks and snacks while spotting hippos and watching a golden African sunset."
            },
            {
                "day": 2,
                "location_name": "Devil's Pool / Livingstone Island",
                "lat": -17.9230,
                "lng": 25.8600,
                "activity_title": "Devil's Pool Swim & Livingstone Island Tour",
                "description": "Peer directly over the edge into the churning gorge below."
            },
            {
                "day": 2,
                "location_name": "Victoria Falls Heliport",
                "lat": -17.9392,
                "lng": 25.8290,
                "activity_title": "Flight of Angels Helicopter Ride",
                "description": "Take to the skies for breathtaking aerial views of the falls and the Batoka Gorge."
            }
        ]
        
    elif is_kariba:
        dest = "Lake Kariba Houseboat & Wildlife Cruise"
        text_content = """Mhoroi! Welcome to Lake Kariba, the world's largest man-made reservoir by volume. Famous for its petrified forest drowned trees, incredible tiger fishing, houseboats, and sunsets. Here is a 3-day itinerary:

### Itinerary Overview:
* **Day 1: Kariba Town & Houseboat Boarding**
  Arrive in Kariba Town. Board a private luxury houseboat at the harbor, enjoy lunch on deck, and set sail into the open waters for a breathtaking sunset.
* **Day 2: Matusadona Game Viewing & Fishing**
  Cruise to the shores of Matusadona National Park. Take tender boats to view wildlife coming down to drink and try your hand at catching the legendary Tigerfish.
* **Day 3: Island Explorer & Dam Wall Tour**
  Explore Kariba's historic islands and visit the massive Kariba Dam Wall, an engineering marvel, before disembarking.
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Kariba Town Harbor",
                "lat": -16.5167,
                "lng": 28.7833,
                "activity_title": "Houseboat Check-in & Set Sail",
                "description": "Board the houseboat and cruise into the spectacular sunset amidst drowned trees."
            },
            {
                "day": 2,
                "location_name": "Matusadona Shoreline",
                "lat": -16.8500,
                "lng": 28.4000,
                "activity_title": "Matusadona Game Cruise & Tiger Fishing",
                "description": "Look for elephants and lions along the water edges, and fish for Tigerfish."
            },
            {
                "day": 3,
                "location_name": "Kariba Dam Wall",
                "lat": -16.5255,
                "lng": 28.7610,
                "activity_title": "Dam Wall Engineering Tour",
                "description": "Visit the world-famous double-curvature arch dam wall that holds back the Zambezi."
            }
        ]

    elif is_great_zim:
        dest = "Great Zimbabwe Ancient Kingdom Tour"
        text_content = """Salibonani! Discover Great Zimbabwe Ruins, a UNESCO World Heritage site and the greatest stone city built in pre-colonial Sub-Saharan Africa. Here is your 2-day historical itinerary:

### Itinerary Overview:
* **Day 1: Great Enclosure & Historical Overview**
  Arrive at the ruins near Masvingo. Walk the high mortarless granite stone walls of the Great Enclosure, dating back to the 11th-15th century.
* **Day 2: Hill Complex Climb & Shona Village**
  Climb up to the historic Hill Complex (the king's residence) overlooking the valley. Experience local culture at the traditional Shona village and see the site where the soapstone Zimbabwe Birds were discovered.
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Great Enclosure Ruins",
                "lat": -20.2675,
                "lng": 30.9333,
                "activity_title": "Great Enclosure Guided Tour",
                "description": "Explore the massive outer wall and the iconic Conical Tower built without mortar."
            },
            {
                "day": 2,
                "location_name": "Hill Complex Site",
                "lat": -20.2650,
                "lng": 30.9310,
                "activity_title": "Hill Complex Sunrise Hike",
                "description": "Climb up to the oldest part of the ruins for a panoramic view of the valley."
            }
        ]

    elif is_matobo:
        dest = "Matobo Hills Heritage & Rhino Safari"
        text_content = """Mhoroi! Matobo Hills is a unique landscape of balancing granite koppies, ancient San rock art caves, and a sanctuary for Zimbabwe's white rhinos. Here is a 3-day adventure:

### Itinerary Overview:
* **Day 1: Rhino Tracking on Foot**
  Arrive at Matobo National Park. Embark on an exciting walking safari with armed national park rangers to track the endangered white rhinos.
* **Day 2: World's View & Cecil Rhodes Grave**
  Climb to "World's View" (Malindidzimu), a sacred spiritual site with 360-degree views where Cecil Rhodes is buried. Later, visit ancient San Rock Art at Nswatugi Cave.
* **Day 3: Balancing Rocks Walk & Birding**
  Walk amongst the dramatic balancing granite boulders (koppies) and view the world's densest population of black eagles.
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Matobo Rhino Sanctuary",
                "lat": -20.5000,
                "lng": 28.5000,
                "activity_title": "Rhino Tracking Safari",
                "description": "Track and photograph the endangered rhinos on foot with professional rangers."
            },
            {
                "day": 2,
                "location_name": "World's View (Malindidzimu)",
                "lat": -20.5120,
                "lng": 28.5200,
                "activity_title": "World's View Hike & Cave Art",
                "description": "Climb the granite whaleback domes and explore Nswatugi Cave rock paintings."
            },
            {
                "day": 3,
                "location_name": "Matobo Balancing Domes",
                "lat": -20.4850,
                "lng": 28.4700,
                "activity_title": "Balancing Koppies Hike",
                "description": "Explore the unique rock formations and look for soaring black eagles."
            }
        ]

    elif is_eastern:
        dest = "Eastern Highlands Scenic Adventure"
        text_content = """Mhoroi! The Eastern Highlands offer cool mountain air, pine forests, trout lakes, and spectacular gorges. It spans Nyanga, the lush Vumba, and the hiking peaks of Chimanimani. Here is a 3-day route:

### Itinerary Overview:
* **Day 1: Nyanga Mountains & Mutarazi Falls Skywalk**
  Arrive in Nyanga. Hike up Mount Nyangani (highest peak) and visit Mutarazi Falls, where you can do the skywalk bridge suspended 762m over the valley.
* **Day 2: Vumba Botanical Gardens & Coffee Trail**
  Drive to the mist-shrouded Vumba Mountains. Tour the beautiful Vumba Botanical Gardens and enjoy local coffee overlooking the valleys bordering Mozambique.
* **Day 3: Chimanimani Gorges & Bridal Veil Falls**
  Explore the rugged peaks of Chimanimani, hike to the pristine Bridal Veil Falls, and visit local craft markets.
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Mutarazi Falls Skywalk",
                "lat": -18.2167,
                "lng": 32.7500,
                "activity_title": "Mutarazi Falls Skywalk & Zip-Line",
                "description": "Walk the suspension bridges or fly over the edge of the scenic escarpment."
            },
            {
                "day": 2,
                "location_name": "Vumba Botanical Gardens",
                "lat": -19.1000,
                "lng": 32.7800,
                "activity_title": "Vumba Gardens Walk & Birding",
                "description": "Explore moss-covered trails, rare plants, and view the mist rising from Mozambique."
            },
            {
                "day": 3,
                "location_name": "Chimanimani Bridal Veil Falls",
                "lat": -19.8000,
                "lng": 32.8600,
                "activity_title": "Bridal Veil Falls Picnic",
                "description": "Hike the lush paths leading to the stunning Bridal Veil waterfall."
            }
        ]

    else:
        # General/Default Tour including multiple highlights
        dest = "Ultimate Zimbabwe Highlights Tour"
        text_content = """Mhoroi and welcome! I am TourPlan AI, your localized Zimbabwe travel guide. 

To help you get started, I have generated our flagship **4-Day Zimbabwe Highlights Itinerary** below. This itinerary includes the spectacular Victoria Falls, the wilderness of Hwange, and the ancient heritage of Great Zimbabwe.

Feel free to ask me questions like:
- *"Tell me more about Hwange walking safaris"*
- *"Can you plan a detailed 3-day trip to Mana Pools?"*
- *"Show me an itinerary for the rugged Gonarezhou Cliffs"*
- *"What should I do in Victoria Falls?"*
"""
        timeline = [
            {
                "day": 1,
                "location_name": "Victoria Falls",
                "lat": -17.9244,
                "lng": 25.8572,
                "activity_title": "Mosi-oa-Tunya Rainforest Walk",
                "description": "Witness the smoke that thunders and feel the refreshing rainforest spray."
            },
            {
                "day": 2,
                "location_name": "Hwange National Park",
                "lat": -18.7303,
                "lng": 26.9531,
                "activity_title": "Big Game Safari Drive",
                "description": "Observe massive families of elephants roaming near Hwange Main Camp."
            },
            {
                "day": 3,
                "location_name": "Great Zimbabwe Ruins",
                "lat": -20.2675,
                "lng": 30.9333,
                "activity_title": "Ancient City Tour",
                "description": "Learn about the ancient Shona kingdom, walk the Great Enclosure, and see where the Zimbabwe Bird soapstone carvings were found."
            },
            {
                "day": 4,
                "location_name": "Matobo Hills National Park",
                "lat": -20.5000,
                "lng": 28.5000,
                "activity_title": "Rhino Tracking on Foot",
                "description": "Track the endangered white rhinos with professional park rangers amid balancing granite rocks."
            }
        ]
        
    # Append the structured JSON to the text response
    json_block = {
        "destination": dest,
        "timeline": timeline
    }
    
    full_response = text_content + "\n\n```json\n" + json.dumps(json_block, indent=2) + "\n```"
    return full_response

# Chat API Endpoint
@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json or {}
        user_message = data.get('message', '').strip()
        session_id = data.get('sessionId', '').strip()
        
        if not user_message:
            return jsonify({"error": "Message is required"}), 400
        if not session_id:
            return jsonify({"error": "Session ID is required"}), 400
            
        logger.info(f"Received message from session {session_id}: '{user_message}'")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Ensure session exists in the DB
        cursor.execute("SELECT session_id FROM sessions WHERE session_id = ?", (session_id,))
        session_exists = cursor.fetchone()
        if not session_exists:
            # Generate a simple title based on the first few words of the prompt
            title = user_message[:30] + '...' if len(user_message) > 30 else user_message
            cursor.execute("INSERT INTO sessions (session_id, title) VALUES (?, ?)", (session_id, title))
            conn.commit()
            logger.info(f"Created new session in DB: {session_id} ('{title}')")
            
        # Log user message
        cursor.execute("INSERT INTO chat_logs (session_id, role, message) VALUES (?, ?, ?)", 
                       (session_id, 'user', user_message))
        conn.commit()
        
        # Retrieve complete history for the LLM context
        cursor.execute("SELECT role, message FROM chat_logs WHERE session_id = ? ORDER BY id ASC", (session_id,))
        logs = cursor.fetchall()
        
        history = [{"role": row['role'], "message": row['message']} for row in logs]
        
        # Generate Response
        if is_live_ai:
            try:
                # Format history for Gemini chat (we convert 'assistant' to 'model' for Gemini)
                gemini_history = []
                for entry in history[:-1]: # exclude the latest user prompt, we'll send it as the active message
                    role = "user" if entry['role'] == "user" else "model"
                    # If this message was assistant response, strip off the JSON block for cleaner context or keep it
                    gemini_history.append({"role": role, "parts": [entry['message']]})
                
                # Start Gemini Chat session
                model = genai.GenerativeModel(
                    model_name="gemini-1.5-flash",
                    system_instruction=SYSTEM_PROMPT
                )
                
                chat_session = model.start_chat(history=gemini_history)
                response = chat_session.send_message(user_message)
                assistant_message = response.text
                logger.info("Generated live response from Gemini API.")
                
            except Exception as gemini_err:
                logger.error(f"Gemini API invocation failed: {gemini_err}. Falling back to simulation.")
                assistant_message = simulate_tour_guide_response(user_message, history)
        else:
            # Simulation Mode
            assistant_message = simulate_tour_guide_response(user_message, history)
            
        # Log assistant response to DB
        cursor.execute("INSERT INTO chat_logs (session_id, role, message) VALUES (?, ?, ?)", 
                       (session_id, 'assistant', assistant_message))
        conn.commit()
        conn.close()
        
        return jsonify({
            "sessionId": session_id,
            "response": assistant_message
        })
        
    except Exception as e:
        logger.exception("Error during chat processing:")
        return jsonify({"error": str(e)}), 500

# Sessions API - List all sessions
@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT session_id, title, created_at FROM sessions ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        
        sessions = [
            {"sessionId": row['session_id'], "title": row['title'], "createdAt": row['created_at']} 
            for row in rows
        ]
        return jsonify(sessions)
    except Exception as e:
        logger.exception("Error fetching sessions:")
        return jsonify({"error": str(e)}), 500

# Session Detail API - Get chat history for a session
@app.route('/api/sessions/<session_id>', methods=['GET'])
def get_session_history(session_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT role, message, timestamp FROM chat_logs WHERE session_id = ? ORDER BY id ASC", (session_id,))
        rows = cursor.fetchall()
        conn.close()
        
        history = [
            {"role": row['role'], "message": row['message'], "timestamp": row['timestamp']} 
            for row in rows
        ]
        return jsonify(history)
    except Exception as e:
        logger.exception(f"Error fetching history for session {session_id}:")
        return jsonify({"error": str(e)}), 500

# Delete Session API
@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session(session_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        conn.commit()
        conn.close()
        logger.info(f"Deleted session {session_id} and its logs.")
        return jsonify({"message": f"Session {session_id} successfully deleted."})
    except Exception as e:
        logger.exception(f"Error deleting session {session_id}:")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    # Run the server on host 0.0.0.0 to enable local network access
    app.run(host='0.0.0.0', port=port, debug=True)
