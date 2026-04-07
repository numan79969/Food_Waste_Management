from fastapi import APIRouter

from app.api.routes import admin, assignments, auth, categories, listings, notifications, requests

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(categories.router)
api_router.include_router(listings.router)
api_router.include_router(requests.router)
api_router.include_router(assignments.router)
api_router.include_router(notifications.router)
api_router.include_router(admin.router)
