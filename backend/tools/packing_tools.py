"""
Packing List Generator Tool
Auto-suggests what to pack based on destination weather, trip duration,
travel style, and group composition.
"""
from typing import Dict, Any, List, Optional


# ── Packing category templates ─────────────────────────────────────────────
ESSENTIALS = [
    {"item": "Government-issued Photo ID (Aadhaar / Passport)", "category": "Documents", "priority": "Must-Have", "qty": "1 original + 1 photocopy"},
    {"item": "Printed Hotel & Travel Booking Confirmations", "category": "Documents", "priority": "Must-Have", "qty": "1 set"},
    {"item": "Health Insurance Card / Travel Insurance Policy", "category": "Documents", "priority": "Must-Have", "qty": "1 copy"},
    {"item": "Emergency Contact Sheet (laminated)", "category": "Documents", "priority": "Must-Have", "qty": "1"},
    {"item": "Cash in local currency (INR)", "category": "Finance", "priority": "Must-Have", "qty": "Sufficient for 1 day + 20% buffer"},
    {"item": "Debit / Credit Card", "category": "Finance", "priority": "Must-Have", "qty": "1-2"},
    {"item": "UPI-enabled smartphone", "category": "Finance", "priority": "Must-Have", "qty": "1"},
    {"item": "Power Bank (20,000 mAh)", "category": "Electronics", "priority": "Must-Have", "qty": "1"},
    {"item": "Phone Charger & Universal Travel Adapter", "category": "Electronics", "priority": "Must-Have", "qty": "1"},
    {"item": "Earphones / AirPods", "category": "Electronics", "priority": "Nice-to-Have", "qty": "1"},
    {"item": "Microfiber Travel Towel", "category": "Hygiene", "priority": "Must-Have", "qty": "1"},
    {"item": "Toothbrush, Toothpaste & Dental Floss", "category": "Hygiene", "priority": "Must-Have", "qty": "Travel-size"},
    {"item": "Soap / Body Wash", "category": "Hygiene", "priority": "Must-Have", "qty": "Travel-size"},
    {"item": "Shampoo & Conditioner", "category": "Hygiene", "priority": "Must-Have", "qty": "Travel-size"},
    {"item": "Deodorant", "category": "Hygiene", "priority": "Must-Have", "qty": "1"},
    {"item": "Sanitizer (60ml+)", "category": "Health & Safety", "priority": "Must-Have", "qty": "2"},
    {"item": "Face Masks (N95 recommended)", "category": "Health & Safety", "priority": "Must-Have", "qty": "5+"},
    {"item": "Basic First Aid Kit (Band-Aids, antiseptic, scissors)", "category": "Health & Safety", "priority": "Must-Have", "qty": "1 kit"},
    {"item": "Paracetamol / Crocin", "category": "Medicines", "priority": "Must-Have", "qty": "Strip of 10"},
    {"item": "ORS Sachets (Oral Rehydration)", "category": "Medicines", "priority": "Must-Have", "qty": "5 sachets"},
    {"item": "Antacid / Digene Tablets", "category": "Medicines", "priority": "Must-Have", "qty": "Strip of 10"},
    {"item": "Motion Sickness Tablets (Avomine)", "category": "Medicines", "priority": "Must-Have", "qty": "Strip of 6"},
    {"item": "Diarrhea Relief (Imodium)", "category": "Medicines", "priority": "Must-Have", "qty": "Strip of 6"},
    {"item": "Personal Prescription Medicines", "category": "Medicines", "priority": "Must-Have", "qty": "Trip duration + 3 extra days"},
    {"item": "Luggage Lock (TSA-approved)", "category": "Security", "priority": "Must-Have", "qty": "2"},
    {"item": "Travel Pillow (inflatable)", "category": "Comfort", "priority": "Nice-to-Have", "qty": "1"},
    {"item": "Reusable Water Bottle (1L)", "category": "Environment", "priority": "Must-Have", "qty": "1 per person"},
]

WEATHER_ITEMS = {
    "hot_sunny": [
        {"item": "Broad-spectrum SPF 50+ Sunscreen", "category": "Skin Protection", "priority": "Must-Have", "qty": "1 large tube"},
        {"item": "UV-protection Sunglasses", "category": "Accessories", "priority": "Must-Have", "qty": "1"},
        {"item": "Wide-brimmed Sun Hat / Cap", "category": "Accessories", "priority": "Must-Have", "qty": "1"},
        {"item": "Lightweight Linen / Cotton T-Shirts", "category": "Clothing", "priority": "Must-Have", "qty": "1 per day + 2 extra"},
        {"item": "Lightweight Shorts / Breathable Trousers", "category": "Clothing", "priority": "Must-Have", "qty": "3-4 pairs"},
        {"item": "Electrolyte Drinks / Glucose Sachets", "category": "Health", "priority": "Must-Have", "qty": "6 sachets"},
        {"item": "After-Sun Lotion / Aloe Vera Gel", "category": "Skin Care", "priority": "Nice-to-Have", "qty": "1"},
        {"item": "Cooling Face Mist Spray", "category": "Comfort", "priority": "Nice-to-Have", "qty": "1"},
    ],
    "cold_mountain": [
        {"item": "Thermal Innerwear (top & bottom)", "category": "Clothing", "priority": "Must-Have", "qty": "2-3 sets"},
        {"item": "Fleece Jacket / Hoodie", "category": "Clothing", "priority": "Must-Have", "qty": "2"},
        {"item": "Heavy Waterproof Jacket / Parka", "category": "Clothing", "priority": "Must-Have", "qty": "1"},
        {"item": "Woolen Socks (thick)", "category": "Clothing", "priority": "Must-Have", "qty": "4-5 pairs"},
        {"item": "Woolen Gloves & Beanie/Cap", "category": "Accessories", "priority": "Must-Have", "qty": "1 set"},
        {"item": "Scarf / Muffler", "category": "Accessories", "priority": "Must-Have", "qty": "1"},
        {"item": "Snow Boots / Trekking Shoes (waterproof)", "category": "Footwear", "priority": "Must-Have", "qty": "1 pair"},
        {"item": "Lip Balm (SPF 15+)", "category": "Skin Care", "priority": "Must-Have", "qty": "2"},
        {"item": "Moisturizer (thick formula for dry cold air)", "category": "Skin Care", "priority": "Must-Have", "qty": "1"},
        {"item": "Diamox (altitude sickness – consult doctor first)", "category": "Medicines", "priority": "Recommended", "qty": "As prescribed"},
        {"item": "Hand Warmers (disposable)", "category": "Comfort", "priority": "Nice-to-Have", "qty": "4-6 pairs"},
    ],
    "rainy_monsoon": [
        {"item": "Compact Foldable Umbrella", "category": "Rain Gear", "priority": "Must-Have", "qty": "1 per person"},
        {"item": "Lightweight Waterproof Raincoat / Poncho", "category": "Rain Gear", "priority": "Must-Have", "qty": "1"},
        {"item": "Waterproof Sandals / Crocs", "category": "Footwear", "priority": "Must-Have", "qty": "1 pair"},
        {"item": "Waterproof Bag Cover / Dry Bags for electronics", "category": "Gear Protection", "priority": "Must-Have", "qty": "1-2"},
        {"item": "Extra Zip-lock Bags (for documents & phone)", "category": "Gear Protection", "priority": "Must-Have", "qty": "5"},
        {"item": "Quick-dry Clothing", "category": "Clothing", "priority": "Must-Have", "qty": "Majority of clothes"},
        {"item": "Leech Socks (for forest/ghat treks)", "category": "Protection", "priority": "Recommended", "qty": "1 pair"},
        {"item": "Anti-fungal Powder / Cream", "category": "Health", "priority": "Recommended", "qty": "1"},
        {"item": "Insect Repellent (DEET-based spray)", "category": "Health", "priority": "Must-Have", "qty": "1"},
        {"item": "Malaria / Dengue Prevention Tablets (consult doctor)", "category": "Medicines", "priority": "Recommended", "qty": "As prescribed"},
    ],
    "mild_pleasant": [
        {"item": "Light Jacket / Cardigan (evenings are cooler)", "category": "Clothing", "priority": "Must-Have", "qty": "1-2"},
        {"item": "Mix of T-Shirts and Light Shirts", "category": "Clothing", "priority": "Must-Have", "qty": "1 per day"},
        {"item": "Comfortable Jeans / Chinos", "category": "Clothing", "priority": "Must-Have", "qty": "2-3"},
        {"item": "Light Sunscreen SPF 30", "category": "Skin Care", "priority": "Recommended", "qty": "1"},
    ],
}

STYLE_ITEMS = {
    "Budget": [
        {"item": "Sleeping Bag Liner (for budget hostels)", "category": "Comfort", "priority": "Recommended", "qty": "1"},
        {"item": "Padlock for hostel locker", "category": "Security", "priority": "Must-Have", "qty": "1"},
        {"item": "Offline Maps downloaded (Google Maps / Maps.me)", "category": "Tech", "priority": "Must-Have", "qty": "Pre-downloaded"},
        {"item": "Earplugs (hostel/dormitory noise)", "category": "Comfort", "priority": "Nice-to-Have", "qty": "2 pairs"},
    ],
    "Moderate": [
        {"item": "Smart Casual Dress / Shirt for evening dining", "category": "Clothing", "priority": "Recommended", "qty": "1-2"},
        {"item": "Small Day Backpack (20L)", "category": "Gear", "priority": "Must-Have", "qty": "1"},
    ],
    "Luxury": [
        {"item": "Formal Attire for fine dining / hotel dress codes", "category": "Clothing", "priority": "Recommended", "qty": "1 outfit"},
        {"item": "Jewelry / Accessories (keep in hotel safe)", "category": "Accessories", "priority": "Optional", "qty": "As desired"},
        {"item": "Luxury Skincare Travel Kit", "category": "Skin Care", "priority": "Optional", "qty": "1 set"},
    ],
}

ACTIVITY_ITEMS = {
    "Heritage & Forts": [
        {"item": "Comfortable Walking Shoes (closed toe)", "category": "Footwear", "priority": "Must-Have", "qty": "1 pair"},
        {"item": "Lightweight Scarf / Dupatta (for temple entry)", "category": "Cultural Respect", "priority": "Must-Have", "qty": "1"},
        {"item": "Small Backpack for day-trips", "category": "Gear", "priority": "Must-Have", "qty": "1"},
    ],
    "Adventure & Treks": [
        {"item": "Trekking Shoes / Trail Runners", "category": "Footwear", "priority": "Must-Have", "qty": "1 pair"},
        {"item": "Trekking Poles (collapsible)", "category": "Gear", "priority": "Recommended", "qty": "1 pair"},
        {"item": "Headlamp with extra batteries", "category": "Gear", "priority": "Must-Have", "qty": "1"},
        {"item": "High-energy Snacks (dry fruits, protein bars)", "category": "Food", "priority": "Must-Have", "qty": "Enough per trek day"},
        {"item": "Whistle (safety signal)", "category": "Safety", "priority": "Recommended", "qty": "1"},
    ],
    "Beaches": [
        {"item": "Swimwear / Swim Shorts", "category": "Clothing", "priority": "Must-Have", "qty": "2"},
        {"item": "Waterproof Sunscreen (reef-safe)", "category": "Skin Care", "priority": "Must-Have", "qty": "1"},
        {"item": "Beach Towel (quick-dry)", "category": "Gear", "priority": "Must-Have", "qty": "1"},
        {"item": "Waterproof Pouch for phone at beach", "category": "Gear Protection", "priority": "Must-Have", "qty": "1"},
        {"item": "Flip-Flops / Beach Sandals", "category": "Footwear", "priority": "Must-Have", "qty": "1 pair"},
        {"item": "After-sun Lotion", "category": "Skin Care", "priority": "Recommended", "qty": "1"},
    ],
    "Lakes & Waterfronts": [
        {"item": "Windcheater / Light Jacket (breezy lakesides)", "category": "Clothing", "priority": "Recommended", "qty": "1"},
        {"item": "Binoculars (bird-watching / scenic views)", "category": "Gear", "priority": "Nice-to-Have", "qty": "1"},
    ],
    "Spirituality & Temples": [
        {"item": "Modest Clothing (cover shoulders & knees)", "category": "Cultural Respect", "priority": "Must-Have", "qty": "2-3 outfits"},
        {"item": "Slip-on Shoes (easy to remove at temple entry)", "category": "Footwear", "priority": "Must-Have", "qty": "1 pair"},
    ],
}

TRAVELER_ITEMS = {
    "children": [
        {"item": "Child's Medications (fever, cold, allergy)", "category": "Medicines", "priority": "Must-Have", "qty": "As prescribed"},
        {"item": "Children's Sunscreen SPF 50+ (sensitive skin)", "category": "Skin Care", "priority": "Must-Have", "qty": "1"},
        {"item": "Child's Snacks & Packaged Foods", "category": "Food", "priority": "Must-Have", "qty": "Sufficient per day"},
        {"item": "Portable Baby Food / Formula (if infant)", "category": "Food", "priority": "Must-Have", "qty": "As needed"},
        {"item": "Insect Repellent (child-safe, DEET-free)", "category": "Health", "priority": "Must-Have", "qty": "1"},
        {"item": "Wet Wipes & Sanitizer (child-safe)", "category": "Hygiene", "priority": "Must-Have", "qty": "3-4 packs"},
        {"item": "Kids' Entertainment (tablet, downloaded shows/games)", "category": "Travel Comfort", "priority": "Recommended", "qty": "1"},
    ],
    "seniors": [
        {"item": "Comfortable Orthopedic Footwear", "category": "Footwear", "priority": "Must-Have", "qty": "1 pair"},
        {"item": "Foldable Walking Stick / Cane", "category": "Mobility", "priority": "Recommended", "qty": "1"},
        {"item": "Prescription Medicines (7 days extra supply)", "category": "Medicines", "priority": "Must-Have", "qty": "Trip + 7 days extra"},
        {"item": "Blood Pressure Monitor (portable)", "category": "Health", "priority": "Recommended", "qty": "1"},
        {"item": "Comfortable Lumbar Cushion (for long journeys)", "category": "Comfort", "priority": "Recommended", "qty": "1"},
        {"item": "Medical Summary Card (doctor's note + conditions)", "category": "Documents", "priority": "Must-Have", "qty": "1"},
    ],
}


def _detect_weather_type(weather_data: Optional[Dict[str, Any]], destination: str) -> str:
    """Determine weather category from weather data or destination name."""
    if weather_data:
        temp = weather_data.get("current_temperature_c", 25)
        condition = (weather_data.get("condition") or "").lower()
        if "rain" in condition or "storm" in condition or "drizzle" in condition:
            return "rainy_monsoon"
        if temp < 8:
            return "cold_mountain"
        if temp >= 30:
            return "hot_sunny"
        return "mild_pleasant"

    # Fallback by known destination keywords
    dest_lower = destination.lower()
    if any(k in dest_lower for k in ["manali", "shimla", "leh", "ladakh", "kedarnath", "valley", "sikkim", "darjeeling", "munnar", "ooty"]):
        return "cold_mountain"
    if any(k in dest_lower for k in ["goa", "kovalam", "puri", "pondicherry", "andaman", "lakshadweep"]):
        return "hot_sunny"
    if any(k in dest_lower for k in ["kerala", "coorg", "cherrapunji", "meghalaya", "assam"]):
        return "rainy_monsoon"
    return "mild_pleasant"


def generate_packing_list(
    destination: str,
    duration_days: int,
    travel_style: str = "Moderate",
    interests: Optional[List[str]] = None,
    weather_data: Optional[Dict[str, Any]] = None,
    has_children: bool = False,
    has_seniors: bool = False,
    accessibility: str = "Standard"
) -> Dict[str, Any]:
    """
    Agent Tool: Generates a comprehensive, personalized packing list based on
    destination weather, trip duration, travel style, interests, and group composition.
    """
    interests = interests or []
    weather_type = _detect_weather_type(weather_data, destination)

    # Combine all applicable packing items
    all_items = list(ESSENTIALS)

    # Weather-based items
    all_items.extend(WEATHER_ITEMS.get(weather_type, WEATHER_ITEMS["mild_pleasant"]))

    # Travel style items
    all_items.extend(STYLE_ITEMS.get(travel_style.title(), []))

    # Activity-based items
    for interest in interests:
        for key, items in ACTIVITY_ITEMS.items():
            if key.lower() in interest.lower() or interest.lower() in key.lower():
                all_items.extend(items)

    # Also include beach items for Goa
    if "goa" in destination.lower() or "beach" in destination.lower():
        all_items.extend(ACTIVITY_ITEMS.get("Beaches", []))

    # Group-specific
    if has_children:
        all_items.extend(TRAVELER_ITEMS["children"])
    if has_seniors:
        all_items.extend(TRAVELER_ITEMS["seniors"])

    # Deduplicate by item name
    seen = set()
    unique_items = []
    for item in all_items:
        if item["item"] not in seen:
            seen.add(item["item"])
            unique_items.append(item)

    # Group by category
    by_category: Dict[str, List] = {}
    for item in unique_items:
        cat = item["category"]
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(item)

    # Must-haves vs nice-to-haves count
    must_have = [i for i in unique_items if i["priority"] == "Must-Have"]
    nice_to_have = [i for i in unique_items if i["priority"] != "Must-Have"]

    # Weather summary for UI
    weather_labels = {
        "hot_sunny": "Hot & Sunny",
        "cold_mountain": "Cold Mountain / High Altitude",
        "rainy_monsoon": "Rainy / Monsoon",
        "mild_pleasant": "Mild & Pleasant",
    }

    packing_tips = [
        f"Pack {duration_days + 2} days' worth of clothing to allow for laundry stops.",
        "Roll clothes instead of folding to save 30% luggage space.",
        "Place heaviest items (shoes, toiletries) at the bottom of your bag.",
        "Keep a small 'day bag' with just essentials (ID, cash, phone, water) for excursions.",
        "Photograph your packed bags before departure – helps with insurance claims if lost.",
    ]
    if travel_style == "Budget":
        packing_tips.append("Budget travel tip: A 40L backpack is sufficient and avoids checked baggage fees.")
    if duration_days > 7:
        packing_tips.append("For trips > 7 days: Plan laundry stops every 4-5 days to pack lighter.")

    return {
        "status": "success",
        "destination": destination,
        "duration_days": duration_days,
        "travel_style": travel_style,
        "weather_type": weather_type,
        "weather_label": weather_labels.get(weather_type, "Moderate"),
        "total_items": len(unique_items),
        "must_have_count": len(must_have),
        "items_by_category": by_category,
        "all_items": unique_items,
        "packing_tips": packing_tips,
        "luggage_recommendation": (
            "20L Day Bag only" if duration_days <= 2 else
            "40L Backpack (cabin-approved)" if duration_days <= 5 else
            "40L Backpack + 20L Day Bag (check-in + carry-on)" if travel_style == "Budget" else
            "55-65L Trolley Bag + Small Carry-on Backpack"
        ),
    }
