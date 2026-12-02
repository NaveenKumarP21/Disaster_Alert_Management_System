-- Disaster Alert and Management System - Demonstration Seed Data
-- Note: All alerts and locations are fictional demonstration records only.
-- User accounts with securely hashed passwords can be seeded via `flask seed-db`
-- or created with `flask create-admin`.

USE disaster_alert_db;

-- Seed Emergency Contacts (Verify numbers for your deployment region)
INSERT INTO emergency_contacts (name, category, phone_number, description, region, is_primary, display_order)
VALUES
('National Emergency Response', 'All Emergencies', '112', 'Single emergency helpline for police, fire, medical, and disaster response coordination.', 'National (Verify Locally)', 1, 1),
('Ambulance & Medical Emergency', 'Medical', '108', '24/7 emergency medical services, trauma response, and hospital ambulance dispatch.', 'National (Verify Locally)', 1, 2),
('Fire & Rescue Services', 'Fire & Rescue', '101', 'Firefighting units, structural rescue, and hazardous incident response.', 'National (Verify Locally)', 1, 3),
('Police Control Room', 'Law Enforcement', '100', 'Emergency law enforcement, public order, and road closure coordination.', 'National (Verify Locally)', 1, 4),
('Disaster Management Control Room (Demo)', 'Disaster Relief', '1070', 'State/regional disaster emergency operations center for shelter and relief inquiries.', 'Demonstration Helpline (Verify Locally)', 0, 5),
('District Flood & Relief Desk (Demo)', 'Flood & Evacuation', '1077', 'Local emergency operations center for flood evacuation routes and relief camps.', 'Demonstration Helpline (Verify Locally)', 0, 6);

-- Seed Safety Guidelines (Before, During, After JSON arrays)
INSERT INTO safety_guidelines (disaster_type, title, summary, before_steps, during_steps, after_steps, icon_name, display_order)
VALUES
(
    'Flood',
    'Flood Preparedness & Response',
    'Essential steps to protect lives, property, and essential supplies during riverine or urban flash flooding.',
    '["Identify elevated ground and mapped evacuation routes near your home.", "Store drinking water, non-perishable food, flashlight, batteries, and first-aid kit in waterproof bags.", "Keep important documents sealed in waterproof sleeves and save emergency numbers.", "Clear nearby storm drains and elevate electrical appliances above expected flood levels."]',
    '["Move immediately to higher ground if water begins rising or an evacuation order is issued.", "Never walk, swim, or drive through moving floodwater—just 15 cm of fast water can knock you down.", "Turn off main electricity and gas valves if safe to do so before evacuating.", "Avoid touching wet electrical equipment or downed power lines."]',
    '["Return home only after local authorities declare the area safe.", "Do not drink tap water until authorities confirm it is safe; boil or use bottled water.", "Photograph property damage for relief claims and inspect walls/foundations before entering.", "Disinfect surfaces exposed to floodwater to prevent waterborne illnesses."]',
    'water',
    1
),
(
    'Earthquake',
    'Earthquake Safety Protocol',
    'Immediate protective actions and post-tremor precautions to minimize injury from shaking and structural hazards.',
    '["Secure heavy furniture, bookshelves, and water heaters to wall studs.", "Identify safe spots in every room—under sturdy tables or against interior walls away from glass.", "Prepare a grab-and-go emergency kit with whistle, sturdy shoes, flashlight, and medications.", "Practice Drop, Cover, and Hold On drills with household members."]',
    '["DROP onto your hands and knees, COVER your head and neck under a sturdy desk or table, and HOLD ON.", "Stay indoors until shaking stops; do not run outside during active tremors.", "Keep away from windows, mirrors, hanging fixtures, and tall shelves.", "If outdoors, move to an open area clear of buildings, streetlights, and utility wires."]',
    '["Expect aftershocks and be ready to Drop, Cover, and Hold On again.", "Check yourself and others for injuries and evacuate damaged buildings calmly using stairs, never elevators.", "Inspect for gas leaks (smell or hissing); if suspected, leave immediately and shut off the main valve if safe.", "Keep phone lines clear for emergencies and follow official updates."]',
    'activity',
    2
),
(
    'Cyclone',
    'Cyclone & Severe Storm Readiness',
    'Preparation and shelter guidance for coastal and inland high-wind cyclonic storm events.',
    '["Monitor official weather advisories and know your nearest designated cyclone shelter.", "Trim weak tree branches near your home and secure loose outdoor objects or roofing sheets.", "Charge mobile phones and power banks; stock at least 3 days of food, water, and medicines.", "Reinforce windows with storm shutters or plywood if advised."]',
    '["Stay indoors in the strongest interior room away from windows and glass doors.", "Unplug non-essential appliances and keep a battery-powered radio or phone alert channel active.", "Do not step outside during a sudden calm—the eye of the storm may be passing and winds will resume.", "Evacuate immediately if coastal storm surge warnings are issued for your zone."]',
    '["Wait for official all-clear announcements before leaving shelter.", "Watch out for fallen power lines, flooded roads, and weakened trees or structures.", "Avoid driving through debris-strewn streets so emergency crews have clear access.", "Report damaged utilities or trapped individuals to emergency services immediately."]',
    'wind',
    3
),
(
    'Fire Emergency',
    'Fire Prevention & Evacuation',
    'Life-saving steps for residential, commercial, or wildland-urban fire emergencies.',
    '["Install and regularly test smoke alarms on every level of your building.", "Plan and practice at least two exit routes from every room and pick an outside meeting point.", "Keep fire extinguishers accessible and learn the PASS method (Pull, Aim, Squeeze, Sweep).", "Store flammable liquids away from heat sources and avoid overloading electrical outlets."]',
    '["Alert others immediately, activate the nearest fire alarm, and call Fire & Rescue (101) or 112.", "Stay low under smoke where the air is cleaner and test closed doors with the back of your hand before opening.", "Use stairs—never use elevators during a fire emergency.", "If clothes catch fire: Stop, Drop, and Roll until flames are extinguished."]',
    '["Stay outside at your designated meeting spot until firefighters declare the building safe to re-enter.", "Seek immediate medical evaluation for any burns or smoke inhalation.", "Do not attempt to reconnect electricity or gas until certified inspectors check the structure.", "Document damaged areas only after official clearance is granted."]',
    'fire',
    4
),
(
    'Landslide',
    'Landslide & Slope Failure Safety',
    'Early warning recognition and evacuation actions for hillside, mountainous, and heavy-rainfall zones.',
    '["Learn whether your area has historical slope instability and monitor local rainfall saturation warnings.", "Watch for early signs such as tilting trees, cracking walls, jammed doors, or sudden muddy springs.", "Keep drainage channels clear around hillside structures and avoid cutting steep slopes.", "Prepare an evacuation bag and pre-plan an uphill or lateral escape route away from gullies."]',
    '["Evacuate immediately if you hear unusual rumbling, cracking trees, or knocking boulders.", "Move sideways out of the path of a landslide or mudflow rather than trying to outrun it downhill.", "If escape is impossible, curl into a tight ball and protect your head.", "Stay alert while driving near steep embankments during intense storms."]',
    '["Stay away from the slide area as secondary slides frequently follow the initial event.", "Check for injured or trapped neighbors without entering unstable debris zones—alert rescue teams.", "Watch for broken utility lines, damaged roads, and blocked streams that could cause flash flooding.", "Wait for geotechnical inspection before re-occupying hillside buildings."]',
    'triangle-exclamation',
    5
);

-- Seed Demonstration Disaster Alerts
INSERT INTO disaster_alerts (title, disaster_type, location, severity, description, safety_instructions, status, is_active, occurred_at)
VALUES
(
    '[DEMO] Severe Riverine Flood Warning - Riverton Basin',
    'Flood',
    'Riverton Basin, Demo Zone A (Lower Riverbank)',
    'Critical',
    'Demonstration alert: Continuous heavy rainfall over the upper catchment has pushed river gauges past the danger mark. Low-lying roads and riverside neighborhoods are experiencing rapid water rise.',
    'Move to designated elevated shelters immediately. Disconnect main power before evacuating and avoid crossing flooded bridges or moving water.',
    'Active',
    1,
    DATE_SUB(NOW(), INTERVAL 2 HOUR)
),
(
    '[DEMO] Coastal Cyclone Watch - Port Meridian',
    'Cyclone',
    'Port Meridian Coastline, Demo District 3',
    'High',
    'Demonstration alert: A strengthening cyclonic depression offshore is projected to bring sustained winds of 95-115 km/h and coastal storm surge within the next 18 hours.',
    'Secure outdoor items, charge emergency devices, stock 72 hours of drinking water, and prepare to relocate from beachfront zones if evacuation orders are issued.',
    'Active',
    1,
    DATE_SUB(NOW(), INTERVAL 5 HOUR)
),
(
    '[DEMO] Moderate Tremor & Aftershock Advisory - Northridge Valley',
    'Earthquake',
    'Northridge Valley, Demo Sector 4',
    'Moderate',
    'Demonstration alert: A magnitude 5.1 tremor was recorded in the Northridge fault corridor. Minor plaster cracks reported; utility teams are inspecting bridges and water mains.',
    'Stay alert for aftershocks, keep hallways clear, check gas connections, and follow Drop, Cover, and Hold On if further shaking occurs.',
    'Monitoring',
    1,
    DATE_SUB(NOW(), INTERVAL 9 HOUR)
),
(
    '[DEMO] Hillside Landslide Risk Advisory - Pinecrest Ridge',
    'Landslide',
    'Pinecrest Ridge Highway, Demo Sector 2',
    'High',
    'Demonstration alert: Soil saturation from 48 hours of rainfall has triggered minor rockfalls along Milepost 14-19. Traffic restricted to single-lane emergency passage.',
    'Avoid hillside travel along Pinecrest Ridge Road. Residents near steep slopes should watch for ground cracks and evacuate promptly if rumbling is heard.',
    'Active',
    1,
    DATE_SUB(NOW(), INTERVAL 12 HOUR)
),
(
    '[DEMO] Industrial Warehouse Fire Containment - Oakwood Park',
    'Fire Emergency',
    'Oakwood Industrial Park, Demo Block C',
    'Low',
    'Demonstration alert: Fire crews have contained a localized storage fire at Block C. Residual smoke plume continues to disperse; perimeter roads remain restricted for cleanup.',
    'Keep windows closed within a 1 km radius if smoke odor is present and use alternate routes around Oakwood Block C.',
    'Resolved',
    0,
    DATE_SUB(NOW(), INTERVAL 1 DAY)
);
