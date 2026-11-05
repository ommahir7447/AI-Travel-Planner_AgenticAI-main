"""
Safety & Emergency Tools
Provides city-wise emergency contacts, nearest hospitals, police stations,
health advisories, and safety tips for Indian travel destinations.
"""
from typing import Dict, Any, List

# ── India-wide emergency numbers ─────────────────────────────────────────────
NATIONAL_EMERGENCY = {
    "police":           {"number": "100",  "label": "Police Emergency"},
    "ambulance":        {"number": "108",  "label": "Ambulance / Medical Emergency"},
    "fire":             {"number": "101",  "label": "Fire Brigade"},
    "women_helpline":   {"number": "1091", "label": "Women Safety Helpline"},
    "child_helpline":   {"number": "1098", "label": "Childline India"},
    "tourist_helpline": {"number": "1800-111-363", "label": "India Tourism Helpline (Toll Free)"},
    "disaster_mgmt":    {"number": "1077", "label": "National Disaster Management"},
    "senior_helpline":  {"number": "14567", "label": "Elder Care / Senior Helpline"},
    "road_accident":    {"number": "1073", "label": "Highway / Road Accident Helpline"},
}

# ── City-specific safety data ─────────────────────────────────────────────────
CITY_SAFETY_DATA: Dict[str, Dict[str, Any]] = {
    "udaipur": {
        "city": "Udaipur",
        "state": "Rajasthan",
        "safety_rating": "High",
        "safety_color": "green",
        "overall_note": "Udaipur is considered very safe for solo and family travelers. Tourist police are active around City Palace and Lake Pichola.",
        "local_police_number": "0294-2413500",
        "tourist_police_number": "0294-2410501",
        "hospitals": [
            {"name": "Maharana Bhupal Government Hospital", "address": "Hospital Road, Chetak Circle", "phone": "0294-2428811", "type": "Government", "emergency": True},
            {"name": "Geetanjali Medical College & Hospital", "address": "Manwa Kheda, Chitrakoot Nagar", "phone": "0294-6669999", "type": "Private Multi-Specialty", "emergency": True},
            {"name": "Pacific Medical College & Hospital", "address": "Bhilon Ka Bedla, Umarda", "phone": "0294-2996000", "type": "Private", "emergency": True},
        ],
        "police_stations": [
            {"name": "City Police Station Udaipur", "address": "City Police Station, Ghanta Ghar", "phone": "0294-2413500"},
            {"name": "Tourism Police Post – Lake Pichola", "address": "Near Bagore Ki Haveli, Gangaur Ghat", "phone": "0294-2410501"},
        ],
        "health_advisory": "Drink only bottled or filtered water. Avoid roadside cut fruits in summer. Apply sunscreen – Rajasthan sun is intense.",
        "safety_tips": [
            "Use Uber/Ola or prepaid taxis from the station/airport to avoid overcharging.",
            "Carry a photocopy of your ID while leaving valuables at hotel.",
            "Beware of touts near boat rides at Lake Pichola – book via your hotel.",
            "Photography inside temples may require permission – ask before clicking.",
        ],
        "scam_alerts": [
            "Auto-rickshaw drivers may quote inflated fares – always negotiate or use a meter.",
            "Fake 'closed today' notices outside City Palace by commission agents – verify with police tourist post.",
        ],
        "atm_note": "ATMs are plentiful near City Palace and Hathi Pol Bazaar. Carry some cash for bazaar shopping.",
        "medical_insurance_tip": "Carry your health insurance card. Geetanjali Hospital accepts most cashless insurance.",
    },
    "goa": {
        "city": "Goa",
        "state": "Goa",
        "safety_rating": "Moderate",
        "safety_color": "amber",
        "overall_note": "Goa is generally safe but exercise caution on beaches at night. Tourist police patrol popular beaches.",
        "local_police_number": "0832-2421111",
        "tourist_police_number": "0832-2224944",
        "hospitals": [
            {"name": "Goa Medical College & Hospital", "address": "Bambolim, NH-4A", "phone": "0832-2458700", "type": "Government", "emergency": True},
            {"name": "Apollo Victor Hospital", "address": "Swatantra Path, Margao", "phone": "0832-2705500", "type": "Private", "emergency": True},
            {"name": "Manipal Hospitals Goa", "address": "Dona Paula", "phone": "0832-2452020", "type": "Private", "emergency": True},
        ],
        "police_stations": [
            {"name": "Calangute Police Station", "address": "Calangute Market", "phone": "0832-2276295"},
            {"name": "Colva Police Station", "address": "Colva Beach Road", "phone": "0832-2788010"},
        ],
        "health_advisory": "Protect yourself from jellyfish stings at beaches. Stay hydrated – Goa's humidity is high. Avoid swimming in rough seas or during red-flag warnings.",
        "safety_tips": [
            "Swim only at lifeguard-patrolled beaches; obey red and yellow flag warnings.",
            "Lock your scooter/bike and park in designated spots to avoid towing.",
            "Do not leave belongings unattended on beaches.",
            "Carry insect repellent – mosquitoes are active near water bodies.",
        ],
        "scam_alerts": [
            "Unlicensed 'charter' boats at beaches may be unsafe – use licensed operators.",
            "Drug-related activities are strictly illegal; avoid any such offers from strangers.",
        ],
        "atm_note": "ATMs available at Calangute, Panjim, and Margao. Carry cash for beach shacks as many don't accept cards.",
        "medical_insurance_tip": "Apollo Victor and Manipal accept cashless claims from major insurers.",
    },
    "jaipur": {
        "city": "Jaipur",
        "state": "Rajasthan",
        "safety_rating": "High",
        "safety_color": "green",
        "overall_note": "Jaipur is very safe for tourists with a visible police presence near all major heritage sites.",
        "local_police_number": "0141-2744000",
        "tourist_police_number": "0141-2200535",
        "hospitals": [
            {"name": "SMS Hospital (Sawai Man Singh)", "address": "J.L.N. Marg, Tonk Road", "phone": "0141-2518888", "type": "Government", "emergency": True},
            {"name": "Fortis Escorts Hospital", "address": "Jawahar Lal Nehru Marg, Malviya Nagar", "phone": "0141-2547000", "type": "Private", "emergency": True},
            {"name": "Narayana Multispeciality Hospital", "address": "Sector 28, Kumbha Marg, Pratap Nagar", "phone": "0141-7170001", "type": "Private", "emergency": True},
        ],
        "police_stations": [
            {"name": "Kotwali Police Station", "address": "Badi Chaupar, Walled City", "phone": "0141-2568226"},
            {"name": "Tourist Police Post – Hawa Mahal", "address": "Opposite Hawa Mahal", "phone": "0141-2200535"},
        ],
        "health_advisory": "Drink only sealed bottled water. Rajasthan heat can be extreme in summer – carry ORS sachets and stay hydrated. Cover up to avoid sunburn.",
        "safety_tips": [
            "Bargain at bazaars but avoid shops that push you aggressively inside.",
            "Book elephant rides at Amer Fort only through government-approved operators.",
            "Keep a digital copy of your hotel booking on your phone.",
            "Carry small denomination currency notes for chai stalls and local autos.",
        ],
        "scam_alerts": [
            "Some gem shops near Johari Bazaar lure tourists with 'export' gem scams – buy only from reputed stores.",
            "Fake government tourist offices exist – use the official Rajasthan Tourism office on MI Road.",
        ],
        "atm_note": "ATMs available throughout MI Road and around major monuments.",
        "medical_insurance_tip": "Fortis and Narayana Hospitals have tie-ups with all major TPAs for cashless claims.",
    },
    "manali": {
        "city": "Manali",
        "state": "Himachal Pradesh",
        "safety_rating": "Moderate",
        "safety_color": "amber",
        "overall_note": "Manali is generally safe but altitude sickness is a real concern above 2,500m. Rohtang Pass roads can be dangerous in bad weather.",
        "local_police_number": "01902-252340",
        "tourist_police_number": "01902-252212",
        "hospitals": [
            {"name": "Zonal Hospital Kullu", "address": "Sarwari, Kullu", "phone": "01902-222063", "type": "Government", "emergency": True},
            {"name": "Lady Willingdon Hospital Manali", "address": "Near Bus Stand, Manali", "phone": "01902-252076", "type": "Government", "emergency": True},
            {"name": "People Tree Hospitals", "address": "Mall Road, Manali", "phone": "01902-250069", "type": "Private", "emergency": False},
        ],
        "police_stations": [
            {"name": "Manali Police Station", "address": "Near Bus Stand, Manali", "phone": "01902-252340"},
            {"name": "Rohtang Check Post", "address": "Rohtang Pass Entry", "phone": "01902-252500"},
        ],
        "health_advisory": "Acclimatize for at least 24 hours before heading to Rohtang Pass. Symptoms of AMS (Acute Mountain Sickness): headache, nausea, dizziness. Descend immediately if severe. Carry Diamox (consult your doctor first). Stay warm – temperatures drop sharply after sunset.",
        "safety_tips": [
            "Always book adventure activities (paragliding, skiing) with licensed operators.",
            "Check road conditions at Rohtang Pass before departure – closures are common after snowfall.",
            "Carry adequate warm clothing even in summer months.",
            "Rent bikes only with valid mountain riding experience – roads are challenging.",
        ],
        "scam_alerts": [
            "Taxi drivers may quote extremely high fares for Rohtang – book through HPTDC counters.",
            "Unlicensed paragliding operators pose safety risks.",
        ],
        "atm_note": "ATMs available in Manali town but may run dry during peak season – carry adequate cash.",
        "medical_insurance_tip": "Travel insurance with emergency evacuation cover is strongly recommended for high-altitude trekking.",
    },
    "kerala": {
        "city": "Kochi",
        "state": "Kerala",
        "safety_rating": "High",
        "safety_color": "green",
        "overall_note": "Kerala is one of India's safest states for tourists. Fort Kochi has a strong tourist police presence.",
        "local_police_number": "0484-2394999",
        "tourist_police_number": "0484-2361741",
        "hospitals": [
            {"name": "Amrita Institute of Medical Sciences", "address": "AIMS Ponekkara, Edapally", "phone": "0484-2801234", "type": "Private Multi-Specialty", "emergency": True},
            {"name": "Lisie Hospital", "address": "Jose P Antony Rd, Ernakulam", "phone": "0484-2401122", "type": "Private", "emergency": True},
            {"name": "Government Medical College Ernakulam", "address": "Karikamuri, Ernakulam", "phone": "0484-2396456", "type": "Government", "emergency": True},
        ],
        "police_stations": [
            {"name": "Fort Kochi Police Station", "address": "Bastian Street, Fort Kochi", "phone": "0484-2215555"},
            {"name": "MG Road Police Station", "address": "MG Road, Ernakulam", "phone": "0484-2361500"},
        ],
        "health_advisory": "Stay hydrated in Kerala's humid climate. Apply mosquito repellent – dengue and malaria risk in monsoon. Drinking water quality is generally good but use sealed bottles while traveling.",
        "safety_tips": [
            "Monsoon backwater trips – wear life jackets provided by the houseboat operator.",
            "Be cautious of leeches during trekking in Munnar/Wayanad – use leech socks.",
            "Use KSRTC buses or Uber/Ola for safe city transport.",
            "Keep boat/houseboat operator's contact number saved.",
        ],
        "scam_alerts": [
            "Unlicensed ayurvedic massage centers – visit only Kerala Tourism-certified spas.",
        ],
        "atm_note": "ATMs very widely available. Most houseboat operators accept UPI/cards now.",
        "medical_insurance_tip": "Amrita Hospital is a NABH-accredited facility with cashless tie-ups with most major insurance providers.",
    },
    "varanasi": {
        "city": "Varanasi",
        "state": "Uttar Pradesh",
        "safety_rating": "Moderate",
        "safety_color": "amber",
        "overall_note": "Varanasi is spiritually vibrant but the narrow lanes can be disorienting. Stay alert around ghats at night.",
        "local_police_number": "0542-2204444",
        "tourist_police_number": "0542-2203489",
        "hospitals": [
            {"name": "Sir Sunderlal Hospital (BHU)", "address": "BHU Campus, Lanka", "phone": "0542-2368091", "type": "Government", "emergency": True},
            {"name": "Heritage Hospital Varanasi", "address": "Sonarpura Road, Varanasi", "phone": "0542-2360800", "type": "Private", "emergency": True},
        ],
        "police_stations": [
            {"name": "Dashashwamedh Police Station", "address": "Near Godowlia Chowk", "phone": "0542-2392100"},
            {"name": "Tourism Police Post – Assi Ghat", "address": "Assi Ghat, Varanasi", "phone": "0542-2203489"},
        ],
        "health_advisory": "Do NOT drink or touch Ganga river water directly. The ghats involve steep stairs – seniors should be careful. Wash hands frequently. Avoid street-side bhang products.",
        "safety_tips": [
            "Boat rides on Ganga: Use UP Tourism authorized boat operators at designated ghats.",
            "The narrow alleys (galis) are safe during day; use a local guide at night.",
            "Wear covered shoes – ghat stones can be slippery.",
            "Photography of cremation rituals at Manikarnika Ghat is strictly prohibited.",
        ],
        "scam_alerts": [
            "Panda priests may offer free 'puja' then demand large donations – politely decline if uncomfortable.",
            "Beware of cycle-rickshaw drivers taking long detours – negotiate route before boarding.",
        ],
        "atm_note": "ATMs available near Godowlia Chowk and Cantonment area.",
        "medical_insurance_tip": "Heritage Hospital has a 24/7 emergency department with cashless claims facility.",
    },
    "mumbai": {
        "city": "Mumbai",
        "state": "Maharashtra",
        "safety_rating": "High",
        "safety_color": "green",
        "overall_note": "Mumbai is India's safest major metro for tourists. Local trains and taxis are reliable and safe.",
        "local_police_number": "022-22620111",
        "tourist_police_number": "022-22621855",
        "hospitals": [
            {"name": "KEM Hospital (King Edward Memorial)", "address": "Acharya Donde Marg, Parel", "phone": "022-24136051", "type": "Government", "emergency": True},
            {"name": "Lilavati Hospital & Research Centre", "address": "A-791, Bandra Reclamation", "phone": "022-26751000", "type": "Private", "emergency": True},
            {"name": "Kokilaben Dhirubhai Ambani Hospital", "address": "Andheri (West)", "phone": "022-42696969", "type": "Private", "emergency": True},
        ],
        "police_stations": [
            {"name": "Colaba Police Station", "address": "Colaba Causeway", "phone": "022-22150044"},
            {"name": "Bandra Police Station", "address": "Hill Road, Bandra West", "phone": "022-26452813"},
        ],
        "health_advisory": "Mumbai monsoon (June–September): waterlogging is common; avoid low-lying areas during heavy rain. Stay hydrated year-round in the humidity.",
        "safety_tips": [
            "Use Mumbai Local Train Women's compartments during rush hours.",
            "Book Kaali-Peeli (black-and-yellow) metered taxis or Uber/Ola – always safer than unlicensed cabs.",
            "Gateway of India and Colaba are very safe tourist zones with police presence.",
            "Keep your belongings secure on Juhu Beach – petty theft can occur.",
        ],
        "scam_alerts": [
            "Avoid unlicensed tourist guides near CST and Gateway of India.",
        ],
        "atm_note": "ATMs extremely widely available. UPI accepted almost everywhere.",
        "medical_insurance_tip": "Kokilaben and Lilavati are top-tier hospitals with all major cashless insurance tie-ups.",
    },
    "delhi": {
        "city": "Delhi",
        "state": "Delhi NCR",
        "safety_rating": "Moderate",
        "safety_color": "amber",
        "overall_note": "Delhi is generally safe for tourists but be alert in crowded markets. Delhi Metro and DMRC buses are very safe.",
        "local_police_number": "011-23490000",
        "tourist_police_number": "1800-111-363",
        "hospitals": [
            {"name": "AIIMS (All India Institute of Medical Sciences)", "address": "Ansari Nagar, New Delhi", "phone": "011-26588500", "type": "Government", "emergency": True},
            {"name": "Max Super Speciality Hospital Saket", "address": "Saket District Centre, New Delhi", "phone": "011-26515050", "type": "Private", "emergency": True},
            {"name": "Indraprastha Apollo Hospitals", "address": "Sarita Vihar, Delhi-Mathura Road", "phone": "011-71791090", "type": "Private", "emergency": True},
        ],
        "police_stations": [
            {"name": "New Delhi Police Station (Connaught Place)", "address": "Block E, Connaught Circus", "phone": "011-23364750"},
            {"name": "Mehrauli Police Station", "address": "Near Qutub Minar, Mehrauli", "phone": "011-26643180"},
        ],
        "health_advisory": "Delhi air quality can be hazardous in winter (Oct–Feb). Carry an N95 mask. Drink only sealed bottled water.",
        "safety_tips": [
            "Use Delhi Metro for all major tourist spots – very safe and air-conditioned.",
            "Pre-book cabs from airport via official government prepaid taxi counter.",
            "Women should prefer Delhi Metro Pink Line (women-only trains) at peak hours.",
            "Avoid isolated areas after dark, especially near Old Delhi alleys.",
        ],
        "scam_alerts": [
            "Gem export scam in Paharganj – do not buy gems for 'resale at a profit'.",
            "Fake tourist info centers near New Delhi Railway Station.",
        ],
        "atm_note": "ATMs everywhere. Carry small cash for Old Delhi food stalls.",
        "medical_insurance_tip": "AIIMS for government free care; Apollo and Max for private cashless claims.",
    },
}

def _find_city_data(destination: str) -> Dict[str, Any]:
    """Fuzzy-match destination string to our city database."""
    dest_lower = destination.lower()
    # 1. First pass: exact city name or key match
    for key, data in CITY_SAFETY_DATA.items():
        if key in dest_lower or data["city"].lower() in dest_lower:
            return data
    # 2. Second pass: state match fallback
    for key, data in CITY_SAFETY_DATA.items():
        if data["state"].lower() in dest_lower and len(data["state"]) > 3:
            return data
    # Return a generic fallback
    return {
        "city": destination,
        "state": "India",
        "safety_rating": "Moderate",
        "safety_color": "amber",
        "overall_note": f"{destination} is a popular tourist destination. Exercise normal urban travel precautions.",
        "local_police_number": "100",
        "tourist_police_number": "1800-111-363",
        "hospitals": [
            {"name": "Nearest Government Hospital", "address": "City Centre", "phone": "108", "type": "Government", "emergency": True}
        ],
        "police_stations": [
            {"name": "City Police Station", "address": "City Centre", "phone": "100"}
        ],
        "health_advisory": "Drink sealed bottled water. Carry basic medicines. Stay hydrated.",
        "safety_tips": [
            "Always share your itinerary with a trusted contact.",
            "Keep emergency numbers saved in your phone.",
            "Use licensed taxis and verified accommodation.",
        ],
        "scam_alerts": ["Be cautious of unsolicited offers from strangers near major tourist sites."],
        "atm_note": "Carry sufficient cash as ATMs may be limited in rural areas.",
        "medical_insurance_tip": "Carry a copy of your health insurance card and policy number.",
    }


def get_safety_info(destination: str, travelers: int = 2, has_seniors: bool = False, has_children: bool = False) -> Dict[str, Any]:
    """
    Agent Tool: Returns comprehensive emergency contacts, nearest hospitals,
    police stations, health advisories, and safety tips for an Indian destination.
    """
    city_data = _find_city_data(destination)

    # Build group-specific safety notes
    group_notes = []
    if has_seniors:
        group_notes.append("Senior travelers: Request ground-floor or elevator-accessible hotel rooms. Avoid steep ghat staircases – ask for ramp alternatives.")
    if has_children:
        group_notes.append("Traveling with children: Carry ORS sachets, basic pediatric medicines, and sun protection. Keep children hydrated in heat.")
    if travelers > 4:
        group_notes.append("Large group: Designate one person as safety coordinator. Share a group WhatsApp with all emergency contacts.")

    return {
        "status": "success",
        "destination": city_data["city"],
        "state": city_data["state"],
        "safety_rating": city_data["safety_rating"],
        "safety_color": city_data["safety_color"],
        "overall_note": city_data["overall_note"],
        "national_emergency_numbers": NATIONAL_EMERGENCY,
        "local_emergency": {
            "police": city_data["local_police_number"],
            "tourist_police": city_data["tourist_police_number"],
            "ambulance": "108",
        },
        "hospitals": city_data["hospitals"],
        "police_stations": city_data["police_stations"],
        "health_advisory": city_data["health_advisory"],
        "safety_tips": city_data["safety_tips"],
        "scam_alerts": city_data.get("scam_alerts", []),
        "atm_note": city_data.get("atm_note", ""),
        "medical_insurance_tip": city_data.get("medical_insurance_tip", ""),
        "group_specific_notes": group_notes,
        "sos_message_template": (
            f"EMERGENCY at {city_data['city']}, {city_data['state']}. "
            f"Police: {city_data['local_police_number']} | Ambulance: 108 | Tourist Helpline: 1800-111-363"
        ),
    }
