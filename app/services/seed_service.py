"""Database seeding service for initial demonstration data and admin setup."""

from datetime import timedelta
import json
import os

from app.extensions import db
from app.models import (
    DisasterAlert,
    EmergencyContact,
    SafetyGuideline,
    User,
    utc_now_naive,
)


def seed_reference_data() -> dict[str, int]:
    """Idempotently seed EmergencyContacts, SafetyGuidelines, and sample DisasterAlerts."""
    created_counts = {"contacts": 0, "guidelines": 0, "alerts": 0}

    if EmergencyContact.query.count() == 0:
        contacts = [
            EmergencyContact(
                name="National Emergency Response",
                category="All Emergencies",
                phone_number="112",
                description="Single emergency helpline for police, fire, medical, and disaster response coordination.",
                region="National (Verify Locally)",
                is_primary=True,
                display_order=1,
            ),
            EmergencyContact(
                name="Ambulance & Medical Emergency",
                category="Medical",
                phone_number="108",
                description="24/7 emergency medical services, trauma response, and hospital ambulance dispatch.",
                region="National (Verify Locally)",
                is_primary=True,
                display_order=2,
            ),
            EmergencyContact(
                name="Fire & Rescue Services",
                category="Fire & Rescue",
                phone_number="101",
                description="Firefighting units, structural rescue, and hazardous incident response.",
                region="National (Verify Locally)",
                is_primary=True,
                display_order=3,
            ),
            EmergencyContact(
                name="Police Control Room",
                category="Law Enforcement",
                phone_number="100",
                description="Emergency law enforcement, public order, and road closure coordination.",
                region="National (Verify Locally)",
                is_primary=True,
                display_order=4,
            ),
            EmergencyContact(
                name="Disaster Management Control Room (Demo)",
                category="Disaster Relief",
                phone_number="1070",
                description="State/regional disaster emergency operations center for shelter and relief inquiries.",
                region="Demonstration Helpline (Verify Locally)",
                is_primary=False,
                display_order=5,
            ),
            EmergencyContact(
                name="District Flood & Relief Desk (Demo)",
                category="Flood & Evacuation",
                phone_number="1077",
                description="Local emergency operations center for flood evacuation routes and relief camps.",
                region="Demonstration Helpline (Verify Locally)",
                is_primary=False,
                display_order=6,
            ),
        ]
        db.session.add_all(contacts)
        created_counts["contacts"] = len(contacts)

    if SafetyGuideline.query.count() == 0:
        guidelines = [
            SafetyGuideline(
                disaster_type="Flood",
                title="Flood Preparedness & Response",
                summary="Essential steps to protect lives, property, and essential supplies during riverine or urban flash flooding.",
                before_steps=json.dumps([
                    "Identify elevated ground and mapped evacuation routes near your home.",
                    "Store drinking water, non-perishable food, flashlight, batteries, and first-aid kit in waterproof bags.",
                    "Keep important documents sealed in waterproof sleeves and save emergency numbers.",
                    "Clear nearby storm drains and elevate electrical appliances above expected flood levels.",
                ]),
                during_steps=json.dumps([
                    "Move immediately to higher ground if water begins rising or an evacuation order is issued.",
                    "Never walk, swim, or drive through moving floodwater—just 15 cm of fast water can knock you down.",
                    "Turn off main electricity and gas valves if safe to do so before evacuating.",
                    "Avoid touching wet electrical equipment or downed power lines.",
                ]),
                after_steps=json.dumps([
                    "Return home only after local authorities declare the area safe.",
                    "Do not drink tap water until authorities confirm it is safe; boil or use bottled water.",
                    "Photograph property damage for relief claims and inspect walls and foundations before entering.",
                    "Disinfect surfaces exposed to floodwater to prevent waterborne illnesses.",
                ]),
                icon_name="water",
                display_order=1,
            ),
            SafetyGuideline(
                disaster_type="Earthquake",
                title="Earthquake Safety Protocol",
                summary="Immediate protective actions and post-tremor precautions to minimize injury from shaking and structural hazards.",
                before_steps=json.dumps([
                    "Secure heavy furniture, bookshelves, and water heaters to wall studs.",
                    "Identify safe spots in every room—under sturdy tables or against interior walls away from glass.",
                    "Prepare a grab-and-go emergency kit with whistle, sturdy shoes, flashlight, and medications.",
                    "Practice Drop, Cover, and Hold On drills with household members.",
                ]),
                during_steps=json.dumps([
                    "DROP onto your hands and knees, COVER your head and neck under a sturdy desk or table, and HOLD ON.",
                    "Stay indoors until shaking stops; do not run outside during active tremors.",
                    "Keep away from windows, mirrors, hanging fixtures, and tall shelves.",
                    "If outdoors, move to an open area clear of buildings, streetlights, and utility wires.",
                ]),
                after_steps=json.dumps([
                    "Expect aftershocks and be ready to Drop, Cover, and Hold On again.",
                    "Check yourself and others for injuries and evacuate damaged buildings calmly using stairs, never elevators.",
                    "Inspect for gas leaks (smell or hissing); if suspected, leave immediately and shut off the main valve if safe.",
                    "Keep phone lines clear for emergencies and follow official updates.",
                ]),
                icon_name="activity",
                display_order=2,
            ),
            SafetyGuideline(
                disaster_type="Cyclone",
                title="Cyclone & Severe Storm Readiness",
                summary="Preparation and shelter guidance for coastal and inland high-wind cyclonic storm events.",
                before_steps=json.dumps([
                    "Monitor official weather advisories and know your nearest designated cyclone shelter.",
                    "Trim weak tree branches near your home and secure loose outdoor objects or roofing sheets.",
                    "Charge mobile phones and power banks; stock at least 3 days of food, water, and medicines.",
                    "Reinforce windows with storm shutters or plywood if advised.",
                ]),
                during_steps=json.dumps([
                    "Stay indoors in the strongest interior room away from windows and glass doors.",
                    "Unplug non-essential appliances and keep a battery-powered radio or phone alert channel active.",
                    "Do not step outside during a sudden calm—the eye of the storm may be passing and winds will resume.",
                    "Evacuate immediately if coastal storm surge warnings are issued for your zone.",
                ]),
                after_steps=json.dumps([
                    "Wait for official all-clear announcements before leaving shelter.",
                    "Watch out for fallen power lines, flooded roads, and weakened trees or structures.",
                    "Avoid driving through debris-strewn streets so emergency crews have clear access.",
                    "Report damaged utilities or trapped individuals to emergency services immediately.",
                ]),
                icon_name="wind",
                display_order=3,
            ),
            SafetyGuideline(
                disaster_type="Fire Emergency",
                title="Fire Prevention & Evacuation",
                summary="Life-saving steps for residential, commercial, or wildland-urban fire emergencies.",
                before_steps=json.dumps([
                    "Install and regularly test smoke alarms on every level of your building.",
                    "Plan and practice at least two exit routes from every room and pick an outside meeting point.",
                    "Keep fire extinguishers accessible and learn the PASS method (Pull, Aim, Squeeze, Sweep).",
                    "Store flammable liquids away from heat sources and avoid overloading electrical outlets.",
                ]),
                during_steps=json.dumps([
                    "Alert others immediately, activate the nearest fire alarm, and call Fire & Rescue (101) or 112.",
                    "Stay low under smoke where the air is cleaner and test closed doors with the back of your hand before opening.",
                    "Use stairs—never use elevators during a fire emergency.",
                    "If clothes catch fire: Stop, Drop, and Roll until flames are extinguished.",
                ]),
                after_steps=json.dumps([
                    "Stay outside at your designated meeting spot until firefighters declare the building safe to re-enter.",
                    "Seek immediate medical evaluation for any burns or smoke inhalation.",
                    "Do not attempt to reconnect electricity or gas until certified inspectors check the structure.",
                    "Document damaged areas only after official clearance is granted.",
                ]),
                icon_name="fire",
                display_order=4,
            ),
            SafetyGuideline(
                disaster_type="Landslide",
                title="Landslide & Slope Failure Safety",
                summary="Early warning recognition and evacuation actions for hillside, mountainous, and heavy-rainfall zones.",
                before_steps=json.dumps([
                    "Learn whether your area has historical slope instability and monitor local rainfall saturation warnings.",
                    "Watch for early signs such as tilting trees, cracking walls, jammed doors, or sudden muddy springs.",
                    "Keep drainage channels clear around hillside structures and avoid cutting steep slopes.",
                    "Prepare an evacuation bag and pre-plan an uphill or lateral escape route away from gullies.",
                ]),
                during_steps=json.dumps([
                    "Evacuate immediately if you hear unusual rumbling, cracking trees, or knocking boulders.",
                    "Move sideways out of the path of a landslide or mudflow rather than trying to outrun it downhill.",
                    "If escape is impossible, curl into a tight ball and protect your head.",
                    "Stay alert while driving near steep embankments during intense storms.",
                ]),
                after_steps=json.dumps([
                    "Stay away from the slide area as secondary slides frequently follow the initial event.",
                    "Check for injured or trapped neighbors without entering unstable debris zones—alert rescue teams.",
                    "Watch for broken utility lines, damaged roads, and blocked streams that could cause flash flooding.",
                    "Wait for geotechnical inspection before re-occupying hillside buildings.",
                ]),
                icon_name="exclamation-triangle",
                display_order=5,
            ),
        ]
        db.session.add_all(guidelines)
        created_counts["guidelines"] = len(guidelines)

    if DisasterAlert.query.count() == 0:
        now = utc_now_naive()
        alerts = [
            DisasterAlert(
                title="[DEMO] Severe Riverine Flood Warning - Riverton Basin",
                disaster_type="Flood",
                location="Riverton Basin, Demo Zone A (Lower Riverbank)",
                severity="Critical",
                description="Demonstration alert: Continuous heavy rainfall over the upper catchment has pushed river gauges past the danger mark. Low-lying roads and riverside neighborhoods are experiencing rapid water rise.",
                safety_instructions="Move to designated elevated shelters immediately. Disconnect main power before evacuating and avoid crossing flooded bridges or moving water.",
                status="Active",
                is_active=True,
                occurred_at=now - timedelta(hours=2),
            ),
            DisasterAlert(
                title="[DEMO] Coastal Cyclone Watch - Port Meridian",
                disaster_type="Cyclone",
                location="Port Meridian Coastline, Demo District 3",
                severity="High",
                description="Demonstration alert: A strengthening cyclonic depression offshore is projected to bring sustained winds of 95-115 km/h and coastal storm surge within the next 18 hours.",
                safety_instructions="Secure outdoor items, charge emergency devices, stock 72 hours of drinking water, and prepare to relocate from beachfront zones if evacuation orders are issued.",
                status="Active",
                is_active=True,
                occurred_at=now - timedelta(hours=5),
            ),
            DisasterAlert(
                title="[DEMO] Moderate Tremor & Aftershock Advisory - Northridge Valley",
                disaster_type="Earthquake",
                location="Northridge Valley, Demo Sector 4",
                severity="Moderate",
                description="Demonstration alert: A magnitude 5.1 tremor was recorded in the Northridge fault corridor. Minor plaster cracks reported; utility teams are inspecting bridges and water mains.",
                safety_instructions="Stay alert for aftershocks, keep hallways clear, check gas connections, and follow Drop, Cover, and Hold On if further shaking occurs.",
                status="Monitoring",
                is_active=True,
                occurred_at=now - timedelta(hours=9),
            ),
            DisasterAlert(
                title="[DEMO] Hillside Landslide Risk Advisory - Pinecrest Ridge",
                disaster_type="Landslide",
                location="Pinecrest Ridge Highway, Demo Sector 2",
                severity="High",
                description="Demonstration alert: Soil saturation from 48 hours of rainfall has triggered minor rockfalls along Milepost 14-19. Traffic restricted to single-lane emergency passage.",
                safety_instructions="Avoid hillside travel along Pinecrest Ridge Road. Residents near steep slopes should watch for ground cracks and evacuate promptly if rumbling is heard.",
                status="Active",
                is_active=True,
                occurred_at=now - timedelta(hours=12),
            ),
            DisasterAlert(
                title="[DEMO] Industrial Warehouse Fire Containment - Oakwood Park",
                disaster_type="Fire Emergency",
                location="Oakwood Industrial Park, Demo Block C",
                severity="Low",
                description="Demonstration alert: Fire crews have contained a localized storage fire at Block C. Residual smoke plume continues to disperse; perimeter roads remain restricted for cleanup.",
                safety_instructions="Keep windows closed within a 1 km radius if smoke odor is present and use alternate routes around Oakwood Block C.",
                status="Resolved",
                is_active=False,
                occurred_at=now - timedelta(days=1),
            ),
        ]
        db.session.add_all(alerts)
        created_counts["alerts"] = len(alerts)

    db.session.commit()
    return created_counts


def ensure_demo_users() -> dict[str, bool]:
    """Create default demo administrator and citizen user if not already present."""
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@aegisalert.local").strip().lower()
    admin_username = os.environ.get("ADMIN_USERNAME", "admin").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "Admin@12345")
    admin_name = os.environ.get("ADMIN_NAME", "System Administrator")

    created = {"admin": False, "demo_user": False}

    existing_admin = User.query.filter_by(email=admin_email).first()
    if not existing_admin:
        admin = User(
            full_name=admin_name,
            username=admin_username,
            email=admin_email,
            phone="112",
            role="admin",
            is_active=True,
        )
        admin.set_password(admin_password)
        db.session.add(admin)
        created["admin"] = True
    elif not existing_admin.username:
        existing_admin.username = admin_username

    demo_email = "citizen@aegisalert.local"
    if not User.query.filter_by(email=demo_email).first():
        citizen = User(
            full_name="Demo Citizen",
            username="citizen",
            email=demo_email,
            phone="000-000-0000",
            role="user",
            is_active=True,
        )
        citizen.set_password("Citizen@12345")
        db.session.add(citizen)
        created["demo_user"] = True

    db.session.commit()
    return created
