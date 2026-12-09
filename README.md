# THULIR – Enhanced Farmer Procurement Platform

A Flask + SQLite web application starter for the SIH26032 concept: **Zero Waiting Times for Farmers. Precision Procurement Management.** This bundle upgrades the earlier Thulir application with a farmer-photo landing page, procurement-centre directory, tonnage capacity visibility, OpenStreetMap/Leaflet integration, OSRM road-route comparison, five-language UI, farmer booking and queue view, and officer inventory controls.

## Features in this bundle
- Farmer-first selling-path choice screen at `/`, with two distinct destinations: independent selling through Root & Radish, or procurement-centre selling through Thulir.
- Separate Thulir procurement experience at `/thulir` and separate Root & Radish marketplace at `/market` (also reachable through `/root-radish`).
- Homepage with included farmer hero photograph (`static/images/farmer-hero.jpg`).
- Language selector: English, Tamil, Kannada, Telugu and Malayalam. The primary navigation, home page sections, labels and service descriptions are translated. Centre names, addresses, crop names and user-entered data remain in their original language.
- Centre directory: total capacity, used capacity, available capacity (tonnes), farmer queue, estimated wait, centre address and availability indicator.
- Google Maps JavaScript integration: displays centre markers after an API key is configured.
- Farmer location permission and shortest-road-route comparison across centres using Google Maps DirectionsService. “Navigate” opens Google Maps directions for the selected centre.
- Farmer registration/login, crop booking, token generation and queue estimate.
- Officer demo login, editable centre capacity/stock/queue/wait-time/contact/hours and booking status controls.
- A clear farmer choice screen that routes independent sellers to Root & Radish and procurement-centre sellers to Thulir.

## Windows installation
1. Extract this ZIP file.
2. Open the extracted `Thulir_Enhanced` folder in VS Code.
3. Open Terminal in VS Code and run:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

4. Open `http://127.0.0.1:5000` in Chrome or Edge.

The database is created automatically as `thulir.db` on first run. This is a separate database from the previous project folder; sample centres are seeded automatically.

## Map and navigation (no Google billing or API key)
The prototype uses **Leaflet + OpenStreetMap** to display interactive maps and centre markers. It does not call Google Maps APIs and does not require a Google Cloud billing account or API key.

- Map display: Leaflet with OpenStreetMap tiles and visible attribution.
- Farmer location: browser GPS permission (works on `localhost` and secure HTTPS sites).
- Road-route comparison: OSRM public demo routing service, comparing driving distance to the listed centres.
- Navigate button: opens Google Maps directions in a browser/app using a normal directions URL (no Google Maps API key is embedded in Thulir). If unavailable, OpenStreetMap directions are used as a fallback.

**Prototype service limits:** OpenStreetMap's public tile servers and OSRM demo routing are community/demo services, not guaranteed production infrastructure. Follow the OpenStreetMap tile usage policy, do not bulk-download tiles, and move to an appropriate hosted provider or self-hosted services before high-volume/public deployment. Route estimates depend on the accuracy of centre coordinates and the public routing data; they are not guaranteed live traffic ETAs.

Official references:
- Leaflet quick start: https://leafletjs.com/examples/quick-start/
- OpenStreetMap tile policy: https://operations.osmfoundation.org/policies/tiles/
- OSRM demo server policy: https://github-wiki-see.page/m/Project-OSRM/osrm-backend/wiki/Api-usage-policy

## Demo officer login
- Mobile: `9000000001`
- Password: `officer123`

Farmers can register their own accounts.

## Capacity fields and data responsibility
- **Total capacity**: maximum storage/procurement capacity in metric tonnes (MT).
- **Used capacity**: amount already occupied/procured, in MT.
- **Available capacity**: calculated as `total_capacity - used_capacity`.
- **Farmers in queue** and **estimated wait** are operational values maintained by the authorised officer in this prototype.
- The seeded centre names, coordinates, capacity values, queue counts and wait estimates are demonstration data, not verified government inventory. Replace them with official centre records and a reliable update process before showing them as real-time facts.
- Booking checks the selected centre's currently displayed remaining tonnage. It does not automatically change used stock; officers should update verified stock after procurement. Do not use demo data for actual farmer dispatch decisions.

## Add the second website later
The top navigation contains **Partner Portal +** as a reserved placeholder. When you provide the target website URL and explain whether you want a simple link, embedded page, shared login (SSO), or data/API integration, it can be connected appropriately. Some sites block embedding; in that case the portal should open in a new tab or use an approved API.

## Important production requirements not included
This is a functional hackathon/development MVP, not a production-ready government service. Before real deployment add HTTPS, CSRF protection, rate limiting, strong secrets, password reset/OTP, role and centre-level permissions, audit logs, database backups, monitoring, official data feeds, verified GPS coordinates, consent/privacy notices, accessibility testing, and load/security testing. The current queue wait is a basic demonstration estimate (12 minutes per farmer ahead), not an AI prediction. SMS/WhatsApp alerts and official government integrations are not connected.

## Main structure
- `app.py` – Flask routes, authentication, SQLite schema, booking and centre inventory updates.
- `templates/` – home, farmer, officer, authentication and about pages.
- `static/style.css` – responsive UI.
- `static/app.js` – language switching, Leaflet/OpenStreetMap markers, geolocation, OSRM shortest-route comparison and directions.
- `static/images/farmer-hero.jpg` – included homepage hero image.

## Root & Radish integration
Root & Radish is kept as a separate farmer-selling destination at `/market` (also `/root-radish`), while Thulir remains a separate procurement-centre destination at `/thulir`. The first screen at `/` asks farmers which selling path they want. The services share one application and database but retain separate names, pages and workflows. It is implemented as native Flask templates and SQLite tables inside the same Thulir app; it is not an iframe or external redirect.

Included marketplace workflows:
- Search and filter the seasonal local-produce catalogue.
- Browse grower names, growing locations, item descriptions, unit prices and demo stock.
- Add items to a session-based basket, change quantities and review totals.
- Signed-in farmers can place demo pickup/local-delivery orders and review order history.
- Stock is decremented when an order is placed; no payment gateway is connected and the UI explicitly identifies checkout as a demo.

The live Root & Radish page exposed its title and tagline to the inspection tools, but not its page content or source code. Therefore this module recreates the visible brand direction and builds a coherent local-harvest marketplace workflow; it cannot be represented as a pixel-perfect or feature-for-feature clone of inaccessible pages. Product names, growers, prices and stock in the seed data are illustrative demo content, not verified offers. Replace them with real grower listings before launch.

Existing Thulir farmer registration/login, crop booking, token/queue, centre map/routing and officer inventory screens are retained. The new tables are additive and do not replace existing tables.
