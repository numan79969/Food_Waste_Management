# Food Waste Management System (Food Share Platform)

Complete full-stack implementation of the synopsis using:
- Backend: FastAPI
- Frontend: React (Vite)
- Database: SQLite

The project implements the ERD tables and DFD workflows end-to-end with role-based functionality for donor, receiver, volunteer, and admin.

## Implemented Modules

1. Authentication and RBAC
- JWT login and protected APIs
- Role-based access guards (`admin`, `donor`, `receiver`, `volunteer`)
- Role-specific registration profiles

2. Food Listing Lifecycle
- Donor creates food listings with quantity, expiry, and pickup window
- Open/Allocated/Picked/Expired/Cancelled status transitions
- Automatic expiry sweep support

3. Request and Approval Workflow
- Receiver discovers open listings and submits pickup requests
- Donor approves/rejects requests
- Request states: Pending/Approved/Rejected/Cancelled
- Matching candidates endpoint with urgency and proximity hint

4. Assignment and Delivery Workflow
- Admin assigns approved requests to available volunteers
- Volunteer updates assignment states: Assigned -> Picked -> Delivered/Failed
- Delivery tracking with pickup/drop timestamps and proof URL

5. Notifications, Feedback, Analytics, Audit
- Notification events across all transitions
- Receiver receipt confirmation and rating feedback
- Admin analytics dashboard API
- Complete audit log writes and audit log read endpoint

## Database Coverage (ERD)

Implemented tables:
- roles
- users
- donor_profiles
- receiver_profiles
- volunteer_profiles
- food_categories
- food_listings
- pickup_requests
- pickup_assignments
- deliveries
- notifications
- feedback
- audit_logs

## Folder Structure

- `backend/`: FastAPI API + SQLAlchemy models + SQLite
- `frontend/`: React role dashboards and API integration

## Setup

## 1) Backend

```powershell
cd backend
python -m venv ..\.venv
..\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

Backend URL: `http://localhost:8000`
API docs: `http://localhost:8000/docs`

Default admin account (seeded on startup):
- Email: `admin@foodshare.com`
- Password: `Admin@123`

## 2) Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Frontend URL: `http://localhost:5173`

## Role Functionality Summary

### Admin
- Verify donor/receiver accounts
- Manage categories
- Assign volunteers to approved requests
- Run expiry sweep
- View analytics and audit logs

### Donor
- Create and manage food listings
- View incoming requests per listing
- Approve or reject receiver requests
- Cancel own listings

### Receiver
- Browse open listings
- Request pickup quantity
- Cancel pending requests
- Confirm receipt and submit feedback

### Volunteer
- View assigned pickups
- Update assignment status (picked/delivered/failed)
- Update own availability

## Key API Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /api/categories`
- `POST /api/listings`
- `GET /api/listings/open`
- `POST /api/requests`
- `POST /api/admin/assignments`
- `PATCH /api/assignments/{assignment_id}/status`
- `GET /api/admin/analytics`
- `GET /api/admin/audit-logs`

## Notes

- `donor` and `receiver` users need admin verification before full workflow access.
- SQLite DB file is created as `backend/food_share.db`.
- CORS is enabled for `http://localhost:5173` by default.
