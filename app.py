import os
import sqlite3
import secrets
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, g

app = Flask(__name__)
app.secret_key = os.environ.get('IKAMBA_SECRET_KEY') or secrets.token_hex(32)

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ikamba_tours.db')

ADMIN_USERNAME = os.environ.get('IKAMBA_ADMIN_USERNAME')
ADMIN_PASSWORD = os.environ.get('IKAMBA_ADMIN_PASSWORD')


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    cursor = db.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            company_name TEXT NOT NULL DEFAULT '[Company Name]',
            phone TEXT NOT NULL DEFAULT '[Phone Number]',
            email TEXT NOT NULL DEFAULT '[Email Address]',
            address TEXT NOT NULL DEFAULT '[Office Address]'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tour_packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            park_name TEXT NOT NULL,
            duration_days INTEGER NOT NULL,
            price REAL NOT NULL,
            description TEXT NOT NULL,
            itinerary TEXT NOT NULL,
            included TEXT NOT NULL,
            excluded TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ref_code TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            travel_date TEXT NOT NULL,
            num_guests INTEGER NOT NULL,
            special_notes TEXT,
            package_id INTEGER,
            package_title TEXT,
            payment_method TEXT NOT NULL DEFAULT 'Bank Transfer',
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (package_id) REFERENCES tour_packages(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Insert default settings
    cursor.execute("SELECT COUNT(*) FROM settings")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO settings (id, company_name, phone, email, address) VALUES (1, 'Ikamba Tours', '[Phone Number]', '[Email Address]', '[Office Address]')")

    # Migration: Add payment_method column to bookings if it doesn't exist
    try:
        cursor.execute("ALTER TABLE bookings ADD COLUMN payment_method TEXT NOT NULL DEFAULT 'Bank Transfer'")
        db.commit()
    except Exception:
        db.commit()

    # Migration: Add payment_status column to bookings if it doesn't exist
    try:
        cursor.execute("ALTER TABLE bookings ADD COLUMN payment_status TEXT NOT NULL DEFAULT 'Unpaid'")
        db.commit()
    except Exception:
        db.commit()

    # Migration: Add nationality column to bookings if it doesn't exist
    try:
        cursor.execute("ALTER TABLE bookings ADD COLUMN nationality TEXT")
        db.commit()
    except Exception:
        db.commit()

    # Migration: Add age column to bookings if it doesn't exist
    try:
        cursor.execute("ALTER TABLE bookings ADD COLUMN age INTEGER")
        db.commit()
    except Exception:
        db.commit()

    # Migration: Add sex column to bookings if it doesn't exist
    try:
        cursor.execute("ALTER TABLE bookings ADD COLUMN sex TEXT")
        db.commit()
    except Exception:
        db.commit()

    # Seed tour packages
    cursor.execute("SELECT COUNT(*) FROM tour_packages")
    if cursor.fetchone()[0] == 0:
        packages = [
            # === GORILLA TREKKING (Poster service) ===
            (
                "3-Day Mountain Gorilla Trekking Experience",
                "Volcanoes National Park",
                3,
                1950.00,
                "Travel north to the foothills of the Virunga volcanoes for a guided trek to a mountain gorilla family. This three-day itinerary pairs the trek with a golden monkey visit and time to experience the Musanze area.",
                "Day 1: Kigali pickup and scenic drive to Musanze (2.5 hours). Visit the Iby'Iwacu Cultural Village for dinner and traditional performances. Overnight in Musanze.\nDay 2: Early morning briefing at Kinigi Park Headquarters. Trek through the volcanic highlands to find a habituated gorilla family. Spend one hour observing these magnificent creatures. Return to lodge for a hot lunch and rest. Overnight in Musanze.\nDay 3: Morning golden monkey tracking in the bamboo forests. Visit the Dian Fossey Gorilla Fund Museum. Scenic drive back to Kigali with stops at local markets.",
                "RDB Gorilla Permit ($1,500 value), Golden Monkey Permit, 2 nights accommodation in Musanze, All meals during the tour, Private 4x4 vehicle and driver-guide, Park entry fees, Bottled drinking water",
                "International flights, Rwanda entry visa, Personal travel insurance, Porter fees ($15 optional), Tips and gratuities, Alcoholic beverages"
            ),
            (
                "1-Day Express Gorilla Trek from Kigali",
                "Volcanoes National Park",
                1,
                1690.00,
                "Set out from Kigali before dawn for a same-day visit to Volcanoes National Park. After the park briefing, trek to see a mountain gorilla family, then return to Kigali that evening.",
                "Day 1: 4:30 AM pickup from your Kigali hotel. Private 4x4 transfer to Volcanoes National Park with a breakfast box for the road. Arrive at Kinigi for the 7:00 AM park briefing. Trek to find a habituated gorilla family. Spend one hour with the gorillas. Hot buffet lunch in Musanze. Return to Kigali by 6:00 PM.",
                "RDB Gorilla Permit ($1,500 value), Private 4x4 transport, Breakfast box and hot lunch, Bottled drinking water, Professional guide, Park entry fees",
                "Kigali hotel accommodation, Porter fee ($15-20 optional), Tips and gratuities, International flights, Rwanda entry visa"
            ),
            # === WILDLIFE SAFARIS (Poster service) ===
            (
                "2-Day Akagera Big Five Safari Adventure",
                "Akagera National Park",
                2,
                680.00,
                "Spend two days exploring Akagera's open plains, woodland, lakes and wetlands. The itinerary combines guided game drives with a Lake Ihema boat cruise and opportunities to look for the park's varied wildlife.",
                "Day 1: Early morning departure from Kigali (6:30 AM). Arrive at Akagera National Park for an afternoon game drive through the southern sector. Sunset boat cruise on Lake Ihema among hippos and crocodiles. Dinner and overnight at a safari lodge near the park.\nDay 2: Full-day game drive from sunrise to late afternoon covering the northern and eastern sectors. Search for lions, black rhinos, elephants, and giraffes. Picnic lunch in the bush. Return to Kigali by late afternoon.",
                "Akagera park entry and vehicle fees, Lake Ihema sunset boat cruise, 1 night safari lodge accommodation (full board), Private 4x4 pop-up roof vehicle, Professional English-speaking guide, Bottled drinking water and snacks",
                "Night game drive add-on ($50), Alcoholic beverages, Personal travel insurance, Tips and gratuities, International flights"
            ),
            (
                "1-Day Akagera Express Game Drive",
                "Akagera National Park",
                1,
                380.00,
                "A full day in Akagera brings a guided game drive through the park and a boat trip on Lake Ihema. Travel from Kigali and return the same evening.",
                "Day 1: 6:00 AM pickup from Kigali. Morning game drive through Akagera's eastern sector searching for lions and leopards. Picnic lunch in the bush. Afternoon boat cruise on Lake Ihema surrounded by hippos and crocodiles. Return to Kigali by 6:00 PM.",
                "Akagera park entry and vehicle fees, Lake Ihema boat cruise, Private 4x4 pop-up roof vehicle, Professional English-speaking guide, Bottled drinking water and snacks",
                "Lodge accommodation, Alcoholic beverages, Personal travel insurance, Tips and gratuities, International flights"
            ),
            # === KIGALI CITY TOURS (Poster service) ===
            (
                "Kigali City & Genocide Memorial Tour",
                "Kigali City",
                1,
                120.00,
                "Explore Kigali through its history, markets and creative spaces, with visits that can include the Kigali Genocide Memorial and Kimironko Market. Discuss the stops and pace that suit your visit when planning.",
                "Morning: Visit the Kigali Genocide Memorial for a guided tour reflecting on the 1994 genocide against the Tutsi.\nMidday: Explore the Kimironko Market for local crafts, textiles, and spices.\nAfternoon: Visit the Inema Arts Center, Kigali City Market, and the Presidential Palace. Enjoy lunch at a local restaurant showcasing Rwandan cuisine.",
                "Private 4x4 transport and driver-guide, Kigali Genocide Memorial entry fee, Professional English-speaking guide, Bottled drinking water",
                "Lunch and meals, Personal shopping at markets, Tips and gratuities, Hotel accommodation"
            ),
            (
                "Kigali Food & Culture Walking Tour",
                "Kigali City",
                1,
                95.00,
                "Follow Kigali's food and creative scene with visits to local workshops, galleries and market-area food stops. This walk offers a relaxed way to get to know the city's everyday flavours and makers.",
                "Morning: Meet at Kigali City Center. Visit the Inema Arts Center and local craft workshops.\nMidday: Street food tasting tour through Kimironko market area. Sample traditional dishes like ugali, ibitoke, and fresh juices.\nAfternoon: Visit the Kigali Creative Hub, explore local galleries, and enjoy lunch at a top-rated Rwandan restaurant.",
                "Professional local guide, All food tastings included, Bottled drinking water, Entry to craft workshops",
                "Lunch (optional upgrade available), Personal shopping, Tips and gratuities, Transport to/from hotel"
            ),
            # === CULTURAL TOURISM (Poster service) ===
            (
                "Ethnic Rwanda Cultural Immersion Tour",
                "Southern Province",
                2,
                350.00,
                "Spend two days exploring cultural sites in Nyanza and Huye, with time for local crafts, tea and a traditional drumming performance. The route offers an introduction to Rwanda's history and living culture.",
                "Day 1: Depart Kigali for Nyanza. Visit the King's Palace Museum and learn about Rwanda's monarchy history. Continue to the Ethnographic Museum in Huye for an in-depth look at traditional Rwandan life. Afternoon visit to a local community for a traditional drumming performance. Overnight in Nyanza.\nDay 2: Morning visit to the Gisakura Tea Estate for a guided tour and tea tasting. Explore local markets and craft cooperatives. Visit a traditional village to experience daily Rwandan life. Return to Kigali in the afternoon.",
                "1 night cultural lodge accommodation, All park and museum entry fees, Traditional drumming ceremony, Tea estate tour and tasting, Private 4x4 transport and guide, All meals during the tour",
                "International flights, Rwanda entry visa, Personal travel insurance, Tips and gratuities, Personal shopping"
            ),
            (
                "Iby'Iwacu Cultural Village & Community Walk",
                "Musanze",
                1,
                85.00,
                "Visit the Iby'Iwacu Cultural Village near Musanze for a guided walk, local stories and traditional music and dance. It can be added to a stay in the Volcanoes region.",
                "Afternoon: Arrive at Iby'Iwacu Cultural Village near Musanze. Guided walking tour through recreated traditional villages showing life in different Rwandan provinces. Learn about traditional medicine, cooking, and daily activities.\nEvening: Enjoy live performances of traditional Rwandan music, dance, and storytelling. Participate in interactive cultural activities and share a meal with local families.",
                "Iby'Iwacu Cultural Village entry fee, Professional cultural guide, Traditional dinner, Live music and dance performances, Bottled drinking water",
                "Transport to/from Musanze, Tips and performers, Personal shopping at craft stalls"
            ),
            # === HOTEL BOOKING & ACCOMMODATION (Poster service) ===
            (
                "Premium Lodge Stay — Volcanoes Region",
                "Musanze",
                2,
                450.00,
                "Settle into the Musanze area near Volcanoes National Park, with time to enjoy the mountain setting and plan your days at an unhurried pace. This two-night stay can complement a gorilla-trekking itinerary.",
                "Day 1: Transfer from Kigali to your premium lodge in Musanze. Check in and settle into your room with mountain views. Afternoon free for relaxation, spa treatments, or a short nature walk around the lodge grounds. Enjoy a welcome dinner featuring local cuisine.\nDay 2: Enjoy a leisurely breakfast with views of the Virunga volcanoes. Optional morning visit to the Dian Fossey Gorilla Fund Museum. Transfer back to Kigali or continue with your safari itinerary.",
                "2 nights premium lodge accommodation, Daily breakfast, Welcome dinner, Lodge amenities (WiFi, hot water), Scenic mountain views",
                "Transport from/to Kigali, Lunch and dinner (Day 2), Spa treatments, Tips and gratuities"
            ),
            (
                "Lakeside Hotel Experience — Lake Kivu",
                "Rubavu",
                3,
                520.00,
                "Spend three days near Lake Kivu in Rubavu, with a boat outing, a coffee visit and time to slow down by the water. A restful option between more active days on the road.",
                "Day 1: Scenic drive from Kigali to Lake Kivu (Rubavu). Check into your lakeside hotel. Afternoon boat ride on Lake Kivu with stunning views of the Congo-Nile divide. Enjoy sunset dinner by the lake.\nDay 2: Morning kayaking or swimming on Lake Kivu. Visit a local coffee plantation for a crop-to-cup experience. Free afternoon for relaxation or optional island hopping.\nDay 3: Leisurely morning by the lake. Visit a local market before transferring back to Kigali.",
                "3 nights lakeside hotel accommodation, Daily breakfast, Lake Kivu boat ride, Coffee plantation tour, Kayaking equipment, Bottled drinking water",
                "Transport from/to Kigali, Lunch and dinner, Swimming lessons, Tips and gratuities"
            ),
            # === AIRPORT TRANSFERS & CAR HIRE (Poster service) ===
            (
                "Airport Transfer & Full-Day Car Hire",
                "Kigali",
                1,
                150.00,
                "Arrange an airport transfer or spend a full day exploring Kigali with a vehicle and driver. Share your arrival details and preferred stops when planning your journey.",
                "Morning: Meet your driver at Kigali International Airport (KGL) or your hotel. Comfortable 4x4 vehicle with AC, charging ports, and bottled water.\nFull Day: Your professional driver will take you to your chosen destinations in and around Kigali, including the Genocide Memorial, Kimironko Market, Inema Arts Center, or any other locations you wish to visit.\nEvening: Drop-off at your hotel or airport for departure.",
                "Professional English-speaking driver, Comfortable 4x4 vehicle with AC, 8 hours of driving, Bottled drinking water, Fuel and tolls",
                "Driver's meals, Park entry fees, Tips and gratuities, Extra hours beyond 8 hours ($25/hour)"
            ),
            (
                "Multi-Day Car Hire with Driver",
                "Kigali",
                3,
                420.00,
                "Travel with a driver over several days and set a comfortable pace for your time in Rwanda. The itinerary can cover Kigali or destinations discussed when arranging your booking.",
                "Day 1: Pickup from your Kigali hotel or airport. Explore Kigali city highlights or travel to your chosen destination.\nDay 2: Full day at your disposal. Your driver will assist with navigation, restaurant recommendations, and local insights.\nDay 3: Continue exploring or return to Kigali. Drop-off at your hotel or airport.",
                "3 days private 4x4 vehicle, Professional English-speaking driver, Fuel and tolls, Bottled drinking water, 10 hours per day",
                "Driver's accommodation and meals, Park entry fees, Tips and gratuities, Extra hours ($25/hour)"
            ),
            # === HIKING & ADVENTURE TOURS (Poster service) ===
            (
                "Volcanoes Hiking & Golden Monkey Tracking",
                "Volcanoes National Park",
                2,
                780.00,
                "Combine a Virunga-area hike with golden monkey tracking in Volcanoes National Park. This two-day itinerary includes an active day outdoors and time to explore the Musanze region.",
                "Day 1: Transfer from Kigali to Volcanoes National Park. Morning briefing and hike up Mount Bisoke to its crater lake. Enjoy panoramic views of the Virunga range. Afternoon golden monkey tracking in the bamboo forests. Overnight in Musanze.\nDay 2: Early morning hike to the Saka Pots (sulfur craters) or Karisimbi volcano base. Visit the Dian Fossey Gorilla Fund Museum. Return to Kigali in the afternoon.",
                "Volcanoes National Park hiking permits, Golden Monkey tracking permit, 1 night accommodation in Musanze, All meals during the tour, Private 4x4 transport and guide, Park entry fees",
                "International flights, Rwanda entry visa, Personal travel insurance, Porter fees, Tips and gratuities, Hiking boots and gear"
            ),
            (
                "Nyungwe Forest Hiking & Waterfall Adventure",
                "Nyungwe National Park",
                2,
                420.00,
                "Spend two days on Nyungwe's forest trails, with a guided walk and a hike along the Higiro trail. The route brings you close to the rainforest and its changing landscapes.",
                "Day 1: Depart Kigali for Nyungwe National Park. Afternoon arrival and check-in. Guided nature walk along the easy trail to get oriented with the forest. Overnight near Nyungwe.\nDay 2: Early morning hike on the Higiro trail (4-5 hours) with breathtaking views over Lake Kivu. Visit the waterfall and explore the forest's diverse plant life. Return to Kigali in the afternoon.",
                "Nyungwe National Park entry fees, 1 night rainforest lodge accommodation, All meals during the tour, Private 4x4 transport and guide, Professional forest guide",
                "International flights, Rwanda entry visa, Personal travel insurance, Tips and gratuities, Hiking gear"
            ),
            # === CONFERENCE & CORPORATE TOURISM (Poster service) ===
            (
                "Corporate Retreat & Team Building Package",
                "Kigali & Surrounds",
                3,
                850.00,
                "Bring colleagues together in Kigali for meetings, shared activities and time to explore the city. This three-day outline can help shape a retreat or corporate visit.",
                "Day 1: Arrival and transfer to conference venue in Kigali. Afternoon team-building activities at a local community project. Welcome dinner featuring Rwandan cuisine.\nDay 2: Full day of conference meetings in modern facilities. Evening cultural show with traditional Rwandan music and dance.\nDay 3: Morning excursion to Kigali Genocide Memorial or Kimironko Market. Optional afternoon game drive or coffee tour. Departure transfer.",
                "2 nights business-class hotel accommodation, Conference room and AV equipment, Team-building activities, Welcome dinner, All meals during the tour, Private 4x4 transport",
                "International flights, Rwanda entry visa, Personal travel insurance, Tips and gratuities, Additional activities"
            ),
            (
                "Incentive Safari — Executive Rwanda Experience",
                "Multiple Parks",
                4,
                2200.00,
                "A four-day itinerary pairing a Volcanoes-region gorilla trek with wildlife viewing in Akagera. Accommodation and activities are arranged around a shared group experience.",
                "Day 1: VIP airport pickup and transfer to luxury lodge in Kigali. Welcome reception and briefing. Afternoon Kigali city tour.\nDay 2: Full-day mountain gorilla trekking in Volcanoes National Park. Return to luxury lodge for a celebratory dinner.\nDay 3: Transfer to Akagera for a private Big Five safari. Sunset drinks and bush dinner under the stars.\nDay 4: Morning game drive. Transfer back to Kigali with a stop at a coffee plantation for a premium tasting experience.",
                "3 nights luxury lodge accommodation, RDB gorilla permit, Akagera private safari, All meals during the tour, Private 4x4 and dedicated guide, Welcome reception, Bush dinner",
                "International flights, Rwanda entry visa, Personal travel insurance, Tips and gratuities, Alcoholic beverages"
            ),
            # === NYUNGWE & GISHWATI (Existing park packages) ===
            (
                "3-Day Nyungwe Chimpanzee & Canopy Walk",
                "Nyungwe National Park",
                3,
                920.00,
                "Travel to Nyungwe for an early chimpanzee trek, a canopy walkway visit and time on the forest's trails. The three-day route also includes a stop at the King's Palace and a tea estate.",
                "Day 1: Depart Kigali early morning. Scenic drive through the southwest with a cultural stop at Nyanza King's Palace Museum. Continue to Nyungwe National Park area. Check into lodge and enjoy a welcome briefing about the forest. Overnight near Nyungwe.\nDay 2: Early morning chimpanzee tracking (5:00 AM forest entry). Follow expert trackers to find and observe wild chimpanzee troops. Afternoon canopy walkway experience 70 meters above the forest floor. Overnight near Nyungwe.\nDay 3: Morning nature walk along the Higiro trail with views of Lake Kivu. Visit the Gisakura Tea Estate for a tea tasting experience. Scenic drive back to Kigali.",
                "Chimpanzee tracking permit, Canopy walkway permit, 2 nights rainforest lodge accommodation, All meals during the tour, Park entry fees, Private 4x4 transport and guide, Tea estate visit",
                "International flights, Rwanda entry visa, Personal travel insurance, Tips and gratuities, Alcoholic beverages, Optional forest hike upgrades"
            ),
            (
                "4-Day Gishwati-Mukura & Lake Kivu Eco-Tour",
                "Gishwati-Mukura National Park",
                4,
                1180.00,
                "Combine a guided forest visit in Gishwati-Mukura with a few days beside Lake Kivu. The itinerary also includes a boat excursion, a local coffee visit and time to enjoy the lakeside setting.",
                "Day 1: Depart Kigali and drive through the Congo-Nile Divide to Rubavu on Lake Kivu. Check into a lakeside hotel. Afternoon kayaking or boat ride on Lake Kivu. Enjoy a lakeside dinner. Overnight in Rubavu.\nDay 2: Morning transfer to Gishwati-Mukura National Park. Guided forest walk with an expert tracker. Spot eastern chimpanzees, L'Hoest's monkeys, golden monkeys, and diverse birdlife. Return to Rubavu for overnight stay.\nDay 3: Full-day Lake Kivu boat excursion to Napoleon Island. Visit a local coffee plantation for a crop-to-cup coffee tasting experience. Afternoon free for relaxation or optional swimming. Overnight in Rubavu.\nDay 4: Morning visit to a local community market. Scenic drive back to Kigali with photo stops along the western rift valley.",
                "Gishwati-Mukura park permits and guide fees, Lake Kivu boat and coffee tour, 3 nights lakeside hotel accommodation, All meals during the tour, Private 4x4 transport and guide, Park entry fees",
                "International flights, Rwanda entry visa, Personal travel insurance, Tips and gratuities, Alcoholic beverages, Optional kayaking equipment rental"
            ),
            (
                "6-Day Grand Rwanda Complete Safari",
                "Multiple Parks",
                6,
                3450.00,
                "A six-day route through Akagera, Volcanoes and Nyungwe, with time for wildlife viewing, a gorilla trek, chimpanzee tracking and a Lake Kivu boat excursion. It brings several distinct landscapes together in one itinerary.",
                "Day 1-2: Akagera National Park Big Five Safari. Two full days of game drives and a Lake Ihema boat safari spotting lions, rhinos, elephants, and over 480 bird species. Overnight at Akagera lodge.\nDay 3-4: Volcanoes National Park Gorilla Trek. Transfer north to Musanze. Full-day mountain gorilla trekking experience and Iby'Iwacu Cultural Village visit. Overnight in Musanze.\nDay 5: Nyungwe Forest Chimpanzee Tracking. Transfer to Nyungwe for morning chimpanzee tracking and afternoon canopy walk. Overnight near Nyungwe.\nDay 6: Lake Kivu Relaxation & Kigali Return. Morning boat excursion on Lake Kivu. Coffee tasting experience. Comfortable transfer to Kigali or Kigali International Airport.",
                "RDB Gorilla Permit ($1,500), Akagera park and boat fees, Nyungwe chimpanzee and canopy permits, 5 nights handpicked lodges, All meals during the tour, Private 4x4 and English/French-speaking guide, All park entry fees",
                "International flights, Rwanda entry visa, Personal travel insurance, Tips and gratuities, Optional activities not listed, Alcoholic beverages"
            ),
        ]
        cursor.executemany('''
            INSERT INTO tour_packages (title, park_name, duration_days, price, description, itinerary, included, excluded, active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
        ''', packages)

    db.commit()
    db.close()


def generate_ref_code():
    return "IKB-" + str(secrets.randbelow(900000) + 100000)


def is_admin_logged_in():
    return session.get('admin_logged_in', False)


def get_settings():
    db = get_db()
    row = db.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    if row:
        return dict(row)
    return {
        'id': 1,
        'company_name': 'Ikamba Tours',
        'phone': '[Phone Number]',
        'email': '[Email Address]',
        'address': '[Office Address]'
    }


# ==================== PUBLIC ROUTES ====================

@app.route('/')
def index():
    settings = get_settings()
    db = get_db()
    packages = db.execute(
        "SELECT * FROM tour_packages WHERE active = 1 ORDER BY price ASC LIMIT 4"
    ).fetchall()
    return render_template('index.html', settings=settings, packages=packages)


@app.route('/packages')
def packages():
    settings = get_settings()
    db = get_db()
    park = request.args.get('park', '')
    search = request.args.get('search', '')
    page = max(1, request.args.get('page', 1, type=int))
    per_page = 6

    query = "SELECT * FROM tour_packages WHERE active = 1"
    params = []

    if park:
        query += " AND park_name = ?"
        params.append(park)
    if search:
        query += " AND (title LIKE ? OR description LIKE ? OR park_name LIKE ?)"
        search_param = f"%{search}%"
        params.extend([search_param, search_param, search_param])

    # Get total count for pagination
    count_query = query.replace("SELECT *", "SELECT COUNT(*)")
    total_count = db.execute(count_query, params).fetchone()[0]
    total_pages = (total_count + per_page - 1) // per_page
    page = min(page, total_pages) if total_pages else 1

    query += " ORDER BY price ASC LIMIT ? OFFSET ?"
    offset = (page - 1) * per_page
    params.extend([per_page, offset])

    results = db.execute(query, params).fetchall()

    parks = db.execute("SELECT DISTINCT park_name FROM tour_packages WHERE active = 1 ORDER BY park_name").fetchall()
    return render_template('packages.html', settings=settings, packages=results, parks=parks,
                           active_park=park, search=search, page=page, total_pages=total_pages)


@app.route('/package/<int:package_id>')
def package_detail(package_id):
    settings = get_settings()
    db = get_db()
    pkg = db.execute("SELECT * FROM tour_packages WHERE id = ? AND active = 1", (package_id,)).fetchone()
    if not pkg:
        flash("Tour package not found.", "error")
        return redirect(url_for('packages'))
    return render_template('package_detail.html', settings=settings, package=pkg)


@app.route('/booking', methods=['GET', 'POST'])
def booking():
    settings = get_settings()
    db = get_db()
    package_id = request.args.get('package_id', type=int)
    package_title = ''

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        travel_date = request.form.get('travel_date', '').strip()
        num_guests = request.form.get('num_guests', '1', type=int)
        special_notes = request.form.get('special_notes', '').strip()
        pkg_id = request.form.get('package_id', type=int)
        pkg_title = request.form.get('package_title', '').strip()
        payment_method = request.form.get('payment_method', 'Bank Transfer').strip()
        nationality = request.form.get('nationality', '').strip()
        age = request.form.get('age', type=int)
        sex = request.form.get('sex', '').strip()

        if not all([full_name, email, phone, travel_date, nationality, age, sex]):
            flash("Please fill in all required fields: Full Name, Email, Phone, and Travel Date.", "error")
            packages = db.execute("SELECT * FROM tour_packages WHERE active = 1 ORDER BY price ASC").fetchall()
            return render_template('booking.html', settings=settings, packages=packages, error=True)

        ref_code = generate_ref_code()
        db.execute(
            """INSERT INTO bookings (ref_code, full_name, email, phone, travel_date, num_guests, special_notes, package_id, package_title, payment_method, payment_status, nationality, age, sex)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (ref_code, full_name, email, phone, travel_date, num_guests, special_notes, pkg_id, pkg_title, payment_method, 'Unpaid', nationality, age, sex)
        )
        db.commit()

        return render_template('booking_confirmation.html', settings=settings, ref_code=ref_code,
                               full_name=full_name, package_title=pkg_title, travel_date=travel_date,
                               num_guests=num_guests, phone=phone, email=email, special_notes=special_notes,
                               payment_method=payment_method, payment_status='Unpaid',
                               nationality=nationality, age=age, sex=sex)

    # GET request
    packages = db.execute("SELECT * FROM tour_packages WHERE active = 1 ORDER BY price ASC").fetchall()
    if package_id:
        pkg = db.execute("SELECT * FROM tour_packages WHERE id = ? AND active = 1", (package_id,)).fetchone()
        if pkg:
            package_title = pkg['title']
    return render_template('booking.html', settings=settings, packages=packages, selected_package_id=package_id, selected_package_title=package_title)


@app.route('/booking-status', methods=['GET', 'POST'])
def booking_status():
    settings = get_settings()
    if request.method == 'POST':
        ref_code = request.form.get('ref_code', '').strip().upper()
        email = request.form.get('email', '').strip().lower()
        db = get_db()
        booking = db.execute(
            "SELECT * FROM bookings WHERE UPPER(ref_code) = ? AND LOWER(email) = ?",
            (ref_code, email)
        ).fetchone()
        if booking:
            return render_template('booking_status.html', settings=settings, booking=booking, found=True)
        else:
            flash("No booking found with that reference code and email. Please check and try again.", "error")
    return render_template('booking_status.html', settings=settings, found=False)


@app.route('/about')
def about():
    settings = get_settings()
    return render_template('about.html', settings=settings)


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    settings = get_settings()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        if not all([name, email, subject, message]):
            flash("Please fill in all fields.", "error")
            return render_template('contact.html', settings=settings)

        db = get_db()
        db.execute(
            "INSERT INTO inquiries (name, email, subject, message) VALUES (?, ?, ?, ?)",
            (name, email, subject, message)
        )
        db.commit()
        flash("Thank you for your inquiry! We will get back to you soon.", "success")
        return render_template('contact.html', settings=settings, sent=True)

    return render_template('contact.html', settings=settings)


# ==================== ADMIN ROUTES ====================

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if is_admin_logged_in():
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if ADMIN_USERNAME and ADMIN_PASSWORD and username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash("Welcome to the admin dashboard!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid username or password.", "error")

    settings = get_settings()
    return render_template('admin_login.html', settings=settings)


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash("You have been logged out.", "success")
    return redirect(url_for('admin_login'))


def require_admin():
    if not is_admin_logged_in():
        flash("Please log in to access the admin area.", "error")
        return redirect(url_for('admin_login'))


@app.route('/admin/dashboard')
def admin_dashboard():
    require_admin()
    settings = get_settings()
    db = get_db()
    total_packages = db.execute("SELECT COUNT(*) as cnt FROM tour_packages").fetchone()['cnt']
    total_bookings = db.execute("SELECT COUNT(*) as cnt FROM bookings").fetchone()['cnt']
    pending_bookings = db.execute("SELECT COUNT(*) as cnt FROM bookings WHERE status = 'Pending'").fetchone()['cnt']
    total_inquiries = db.execute("SELECT COUNT(*) as cnt FROM inquiries").fetchone()['cnt']
    unread_inquiries = db.execute("SELECT COUNT(*) as cnt FROM inquiries WHERE is_read = 0").fetchone()['cnt']
    recent_bookings = db.execute("SELECT * FROM bookings ORDER BY created_at DESC LIMIT 5").fetchall()
    # Payment stats
    unpaid_count = db.execute("SELECT COUNT(*) as cnt FROM bookings WHERE payment_status = 'Unpaid'").fetchone()['cnt']
    on_way_count = db.execute("SELECT COUNT(*) as cnt FROM bookings WHERE payment_status = 'On the Way'").fetchone()['cnt']
    paid_count = db.execute("SELECT COUNT(*) as cnt FROM bookings WHERE payment_status = 'Paid'").fetchone()['cnt']
    return render_template('admin_dashboard.html', settings=settings,
                           total_packages=total_packages, total_bookings=total_bookings,
                           pending_bookings=pending_bookings, total_inquiries=total_inquiries,
                           unread_inquiries=unread_inquiries, recent_bookings=recent_bookings,
                           unpaid_count=unpaid_count, on_way_count=on_way_count, paid_count=paid_count)


@app.route('/admin/packages')
def admin_packages():
    require_admin()
    settings = get_settings()
    db = get_db()
    packages = db.execute("SELECT * FROM tour_packages ORDER BY created_at DESC").fetchall()
    return render_template('admin_packages.html', settings=settings, packages=packages)


@app.route('/admin/packages/new', methods=['GET', 'POST'])
def admin_package_new():
    require_admin()
    settings = get_settings()
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        park_name = request.form.get('park_name', '').strip()
        duration_days = request.form.get('duration_days', 1, type=int)
        price = request.form.get('price', 0.0, type=float)
        description = request.form.get('description', '').strip()
        itinerary = request.form.get('itinerary', '').strip()
        included = request.form.get('included', '').strip()
        excluded = request.form.get('excluded', '').strip()
        active = 1 if request.form.get('active') == 'on' else 0

        if not all([title, park_name, description]):
            flash("Title, Park Name, and Description are required.", "error")
            return render_template('admin_package_form.html', settings=settings, package=None)

        db = get_db()
        db.execute(
            """INSERT INTO tour_packages (title, park_name, duration_days, price, description, itinerary, included, excluded, active)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (title, park_name, duration_days, price, description, itinerary, included, excluded, active)
        )
        db.commit()
        flash("Tour package created successfully!", "success")
        return redirect(url_for('admin_packages'))

    return render_template('admin_package_form.html', settings=settings, package=None)


@app.route('/admin/packages/edit/<int:package_id>', methods=['GET', 'POST'])
def admin_package_edit(package_id):
    require_admin()
    settings = get_settings()
    db = get_db()
    pkg = db.execute("SELECT * FROM tour_packages WHERE id = ?", (package_id,)).fetchone()
    if not pkg:
        flash("Package not found.", "error")
        return redirect(url_for('admin_packages'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        park_name = request.form.get('park_name', '').strip()
        duration_days = request.form.get('duration_days', 1, type=int)
        price = request.form.get('price', 0.0, type=float)
        description = request.form.get('description', '').strip()
        itinerary = request.form.get('itinerary', '').strip()
        included = request.form.get('included', '').strip()
        excluded = request.form.get('excluded', '').strip()
        active = 1 if request.form.get('active') == 'on' else 0

        if not all([title, park_name, description]):
            flash("Title, Park Name, and Description are required.", "error")
            return render_template('admin_package_form.html', settings=settings, package=pkg)

        db.execute(
            """UPDATE tour_packages SET title=?, park_name=?, duration_days=?, price=?,
               description=?, itinerary=?, included=?, excluded=?, active=? WHERE id=?""",
            (title, park_name, duration_days, price, description, itinerary, included, excluded, active, package_id)
        )
        db.commit()
        flash("Tour package updated successfully!", "success")
        return redirect(url_for('admin_packages'))

    return render_template('admin_package_form.html', settings=settings, package=pkg)


@app.route('/admin/packages/delete/<int:package_id>', methods=['POST'])
def admin_package_delete(package_id):
    require_admin()
    db = get_db()
    db.execute("DELETE FROM tour_packages WHERE id = ?", (package_id,))
    db.commit()
    flash("Tour package deleted.", "success")
    return redirect(url_for('admin_packages'))


@app.route('/admin/bookings')
def admin_bookings():
    require_admin()
    settings = get_settings()
    db = get_db()
    status_filter = request.args.get('status', '')
    query = "SELECT * FROM bookings"
    params = []
    if status_filter:
        query += " WHERE status = ?"
        params.append(status_filter)
    query += " ORDER BY created_at DESC"
    bookings = db.execute(query, params).fetchall()
    return render_template('admin_bookings.html', settings=settings, bookings=bookings, active_status=status_filter)


@app.route('/admin/bookings/update/<int:booking_id>', methods=['POST'])
def admin_booking_update(booking_id):
    require_admin()
    status = request.form.get('status', '').strip()
    if status in ['Pending', 'Confirmed', 'Cancelled']:
        db = get_db()
        db.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))
        db.commit()
        flash("Booking status updated.", "success")
    return redirect(url_for('admin_bookings'))


@app.route('/admin/bookings/payment/<int:booking_id>', methods=['POST'])
def admin_booking_payment(booking_id):
    require_admin()
    payment_status = request.form.get('payment_status', '').strip()
    if payment_status in ['Unpaid', 'On the Way', 'Paid']:
        db = get_db()
        db.execute("UPDATE bookings SET payment_status = ? WHERE id = ?", (payment_status, booking_id))
        db.commit()
        flash("Payment status updated.", "success")
    return redirect(url_for('admin_bookings'))


@app.route('/admin/bookings/delete/<int:booking_id>', methods=['POST'])
def admin_booking_delete(booking_id):
    require_admin()
    db = get_db()
    db.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    db.commit()
    flash("Booking deleted.", "success")
    return redirect(url_for('admin_bookings'))


@app.route('/admin/inquiries')
def admin_inquiries():
    require_admin()
    settings = get_settings()
    db = get_db()
    inquiries = db.execute("SELECT * FROM inquiries ORDER BY created_at DESC").fetchall()
    return render_template('admin_inquiries.html', settings=settings, inquiries=inquiries)


@app.route('/admin/inquiries/read/<int:inquiry_id>', methods=['POST'])
def admin_inquiry_read(inquiry_id):
    require_admin()
    db = get_db()
    db.execute("UPDATE inquiries SET is_read = 1 WHERE id = ?", (inquiry_id,))
    db.commit()
    flash("Inquiry marked as read.", "success")
    return redirect(url_for('admin_inquiries'))


@app.route('/admin/inquiries/delete/<int:inquiry_id>', methods=['POST'])
def admin_inquiry_delete(inquiry_id):
    require_admin()
    db = get_db()
    db.execute("DELETE FROM inquiries WHERE id = ?", (inquiry_id,))
    db.commit()
    flash("Inquiry deleted.", "success")
    return redirect(url_for('admin_inquiries'))


@app.route('/admin/settings', methods=['GET', 'POST'])
def admin_settings():
    require_admin()
    settings = get_settings()

    if request.method == 'POST':
        company_name = request.form.get('company_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip()

        if not company_name:
            flash("Company name is required.", "error")
            return render_template('admin_settings.html', settings=settings)

        db = get_db()
        db.execute(
            "UPDATE settings SET company_name=?, phone=?, email=?, address=? WHERE id=1",
            (company_name, phone, email, address)
        )
        db.commit()
        flash("Settings updated successfully!", "success")
        settings = get_settings()

    return render_template('admin_settings.html', settings=settings)


if __name__ == '__main__':
    if not ADMIN_USERNAME or not ADMIN_PASSWORD:
        raise RuntimeError('Set IKAMBA_ADMIN_USERNAME and IKAMBA_ADMIN_PASSWORD before starting the application.')
    init_db()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)), debug=os.environ.get('FLASK_DEBUG') == '1')
