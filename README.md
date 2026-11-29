# Ikamba Tours - Rwanda National Parks Tour Agency

A Flask tour agency web application for a Rwanda-based tour company that guides travelers to national parks and allows them to book trips online.

## Features

### Public Website
- **Home Page** - Responsive layout with eco-tourism color palette (deep forest green, warm cream, gold accents), hero section, featured packages, and booking call-to-action
- **Tour Packages Catalog** - Filterable and searchable listing of packages for all four Rwandan national parks
- **Package Details** - Full itinerary, pricing, inclusions/exclusions for each tour
- **Booking System** - Working booking form that saves to database and generates unique reference codes
- **Booking Status Lookup** - Check booking status (Pending/Confirmed/Cancelled) using reference code and email
- **About & Contact Pages** - Company information and working contact inquiry form

### Admin Dashboard (Protected)
- **Login** - Configure the admin username and password with environment variables before starting the application
- **Dashboard** - Overview statistics and recent bookings
- **Tour Packages CRUD** - Create, edit, and delete tour packages
- **Bookings Management** - View, filter by status, update status, and delete bookings
- **Inquiries Management** - View and mark contact form messages as read
- **Site Settings** - Update company name, phone, email, and address from the UI

## Tech Stack

- **Backend:** Python 3.9+ with Flask
- **Database:** SQLite (auto-initializes with seed data)
- **Frontend:** HTML5, CSS3, Jinja2 templates
- **No external database servers required**

## Quick Start

### 1. Install Dependencies

```bash
pip3 install -r requirements.txt
```

### 2. Configure Admin Access and Run

```bash
export IKAMBA_ADMIN_USERNAME='admin'
export IKAMBA_ADMIN_PASSWORD='choose-a-unique-strong-password'
export IKAMBA_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
python3 app.py
```

Keep these values private. For hosted deployments, configure them as environment secrets and keep `IKAMBA_SECRET_KEY` unchanged across restarts. `PORT` can be set by the hosting platform; local development defaults to port `8080` with debug mode disabled.

The server starts at `http://localhost:8080`.

### 3. Access the Application

- **Public Website:** http://localhost:8080
- **Admin Dashboard:** http://localhost:8080/admin
  - Use the username and password configured in the environment.

## Project Structure

```
ikamba_tours/
├── app.py                  # Main Flask application (routes, models, seed data)
├── requirements.txt        # Python dependencies
├── static/
│   └── style.css           # All CSS styles (eco-tourism color palette)
├── templates/
│   ├── base.html           # Base layout template (nav, footer, flash messages)
│   ├── index.html          # Home page
│   ├── packages.html       # Tour packages listing with filters
│   ├── package_detail.html # Individual package detail page
│   ├── booking.html        # Booking form
│   ├── booking_confirmation.html  # Booking confirmation with reference code
│   ├── booking_status.html # Booking status lookup page
│   ├── about.html          # About us page
│   ├── contact.html        # Contact form page
│   ├── admin_login.html    # Admin login page
│   ├── admin_dashboard.html    # Admin dashboard overview
│   ├── admin_packages.html     # Manage tour packages
│   ├── admin_package_form.html # Create/edit package form
│   ├── admin_bookings.html     # Manage bookings
│   ├── admin_inquiries.html    # Manage contact inquiries
│   └── admin_settings.html     # Site settings
├── tests/                  # Route and pagination tests
└── README.md               # This file
```

## Seed Data

On first run, the database is automatically initialized with:

- **6 tour packages** across all four national parks:
  - 3-Day Mountain Gorilla Trekking Experience (Volcanoes)
  - 2-Day Akagera Big Five Safari Adventure (Akagera)
  - 3-Day Nyungwe Chimpanzee & Canopy Walk (Nyungwe)
  - 4-Day Gishwati-Mukura & Lake Kivu Eco-Tour (Gishwati-Mukura)
  - 1-Day Express Gorilla Trek from Kigali (Volcanoes)
  - 6-Day Grand Rwanda Complete Safari (All Parks)

- **Default settings:** Company name "Ikamba Tours" with placeholder contact details

## Database Reset

The local SQLite database is created automatically on first run and is intentionally excluded from Git. To reset it to its initial state with seed data:

```bash
rm ikamba_tours.db
python3 app.py
```

## Customization

- Update company details via the admin settings page at `/admin/settings`
- Add/edit/delete tour packages via the admin packages page
- Modify CSS colors in `static/style.css` (CSS variables at the top)
- Edit templates in the `templates/` directory
