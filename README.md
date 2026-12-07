# Share_Loop_Project

ShareLoop is a Django REST Framework + React community resource-sharing marketplace. Members can publish resources, browse available listings, request bookings, coordinate pickup addresses after acceptance, and use consent-based location sharing.

## Project structure

```text
Share_Loop_Project/
├── backend/       # Django REST API
└── frontend/      # React + Vite application
```

## Run on Windows

### 1. Backend (PowerShell terminal 1)

```powershell
cd Share_Loop_Project\backend
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Backend: http://127.0.0.1:8000/

Optional admin account:

```powershell
python manage.py createsuperuser
```

### 2. Frontend (PowerShell terminal 2)

```powershell
cd Share_Loop_Project\frontend
npm install
npm run dev
```

Frontend: http://localhost:5173/

Keep both terminals running.

## Listing resources

Sign in, choose **Add a resource**, fill in the details and upload a JPG, PNG or WEBP photo. Listings are stored as `Resource` records. The Home page shows all resources where `available=True`.

`SavedResource` records are bookmarks and are separate from marketplace listings. Creating a saved-resource row in Django Admin does not create a new listing on the Home page.

## Home page display

- Fetches all pages from the paginated `/api/resources/` endpoint, not just the first 12 results.
- Shows available resources newest first.
- Search and category filters are supported.
- Product images use `object-fit: contain` so the full image is visible without cropping.

## Configuration

Copy `.env.example` files when needed and configure environment variables for deployment. Local development defaults to SQLite and the Vite frontend uses `http://127.0.0.1:8000/api`.


## Admin and safety features

- Create a Django superuser with `python manage.py createsuperuser`, then open `/admin/`.
- Administrators can create resources, edit listings, remove listings where no booking history prevents deletion, and mark listings unavailable from the resource list.
- Members can create listings from **Add a resource** and edit/delete their own listings; staff can manage all listings through the API and Django Admin.
- Booking requests include date validation, owner approval/rejection, pickup and return OTP verification, and booking status transitions.
- Pickup addresses are hidden until the booking is accepted. Google Maps links open directions/search for the approved pickup address.
- Browser GPS tracking is opt-in: the participant must explicitly start location sharing and can stop it at any time. It requires browser location permission and HTTPS outside localhost.

## Google Maps and location notes

The project currently uses Google Maps URL links, so no Google Maps API key is required for directions. Live location sharing uses the browser Geolocation API; it is not silently collected. For production deployment, use HTTPS, configure a production Channels/Redis layer, and review OTP delivery (SMS/email provider) before real-world use.


### Resource visibility
All resource listings are visible to every visitor and user, including currently borrowed/unavailable listings. Unavailable resources remain viewable but cannot be booked until returned and marked available.


### Booking and automatic relisting
When an owner accepts a booking, the resource is immediately hidden from public Explore listings. The owner chooses whether to continue sharing it after return. After return OTP verification, a Yes choice automatically republishes the resource; a No choice archives it from public listings. Archived records are retained to preserve booking history and audit integrity.

After updating, run `python manage.py makemigrations marketplace` and `python manage.py migrate` in the backend before starting the server.

LIVE LINK: https://share-loop-tau.vercel.app/
