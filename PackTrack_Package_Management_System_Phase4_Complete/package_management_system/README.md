# PackTrack

PackTrack is a courier and parcel management application for booking deliveries, following shipment progress, and coordinating day-to-day logistics operations. It is built with Flask and SQLite.

## Features

- Customer registration and sign-in
- Shipment booking with recipient, parcel, service, and facility details
- Unique tracking numbers and shipment activity history
- Customer shipment dashboard and tracking lookup
- Operations dashboard for shipment, customer, and facility metrics
- Shipment status management and dispatch coordination
- Facility directory, delivery connections, and route planning
- Package service catalog and vehicle load planning

## Run locally

```powershell
cd package_management_system
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 in a browser. The SQLite database is initialized automatically when the application starts. Customers can create an account from the registration page.

## Project layout

```text
package_management_system/
├── app.py                  # Flask application, routes, and database setup
├── ds.py                   # Internal utilities used by package operations
├── packtrack.db            # Local SQLite database (created on first run)
├── requirements.txt
├── static/css/style.css    # Shared application styling
└── templates/              # Customer and operations pages
```
