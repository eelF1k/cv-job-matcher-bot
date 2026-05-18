from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories import get_or_create_user

router = Router()

WELCOME = """👋 <b>CV Job Matcher Bot</b>

Я допоможу:
• 🔍 знаходити вакансії з Djinni, DOU та інших сайтів
• 📊 рахувати % збігу з твоїм CV
• ✨ покращувати CV під конкретну вакансію

<b>Почни з цього:</b>
/upload — завантажити CV (PDF або TXT)
/settings — налаштування профілю та пошуку
/scan — запустити парсинг вручну
/history — всі вакансії в базі
/matches — топ за match %
/saved — збережені
/improve [URL] — CV під вакансію

Команди: /help"""


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    await get_or_create_user(session, message.from_user.id)
    await message.answer(WELCOME)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "<b>Основні команди</b>\n"
        "/start — вітання\n"
        "/upload — завантажити CV\n"
        "/settings — налаштування\n"
        "/scan — парсинг зараз\n"
        "/history — всі вакансії в базі\n"
        "/matches — топ за match %\n"
        "/saved — збережені\n"
        "/pause — зупинити алерти\n"
        "/resume — відновити алерти\n"
        "/improve [URL] — покращити CV\n"
        "/cover [URL] — cover letter\n"
        "/ats [URL] — ATS score\n"
        "/review — AI review CV\n"
        "/versions — збережені версії CV\n"
        "/stats — статистика\n"
        "/skills — скіли ринку\n"
        "/clear — видалити всі дані"
    )
