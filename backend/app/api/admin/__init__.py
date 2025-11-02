"""Main admin API router combining all admin endpoints."""
from fastapi import APIRouter
from app.api.admin.data_quality import router as data_quality_router
from app.api.admin.processing import router as processing_router

# Main admin router
router = APIRouter(prefix="/admin", tags=["admin"])

# Include all admin routers
router.include_router(data_quality_router)
router.include_router(processing_router)