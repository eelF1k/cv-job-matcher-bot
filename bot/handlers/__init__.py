from aiogram import Router

from bot.handlers import alerts, clear, history, improve, matches, pause, saved, scan, skills, start, stats, upload
from bot.handlers.settings import analytics, improver, main_menu, notifications, profile, search

router = Router()
router.include_router(start.router)
router.include_router(upload.router)
router.include_router(scan.router)
router.include_router(history.router)
router.include_router(matches.router)
router.include_router(saved.router)
router.include_router(pause.router)
router.include_router(alerts.router)
router.include_router(improve.router)
router.include_router(main_menu.router)
router.include_router(profile.router)
router.include_router(search.router)
router.include_router(notifications.router)
router.include_router(improver.router)
router.include_router(stats.router)
router.include_router(skills.router)
router.include_router(clear.router)
router.include_router(analytics.router)
