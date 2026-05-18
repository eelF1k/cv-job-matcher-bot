from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.states import UploadCVStates
from db.models import CV
from db.repositories import get_or_create_user
from services.cv_parser import parse_cv_file

router = Router()


@router.message(Command("upload"))
async def cmd_upload(message: Message, state: FSMContext) -> None:
    await state.set_state(UploadCVStates.waiting_for_file)
    await message.answer(
        "📎 Надішли CV у форматі <b>PDF</b>, <b>TXT</b> або <b>MD</b>.\n"
        "Я проаналізую файл і заповню профіль автоматично."
    )


@router.message(UploadCVStates.waiting_for_file, F.document)
async def handle_cv_document(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    doc = message.document
    if not doc or not doc.file_name:
        await message.answer("Не вдалося прочитати файл. Спробуй ще раз.")
        return

    filename = doc.file_name
    allowed = (".pdf", ".txt", ".md")
    if not filename.lower().endswith(allowed):
        await message.answer("Підтримуються лише PDF, TXT або MD.")
        return

    status = await message.answer("⏳ Аналізую CV...")
    try:
        file = await message.bot.get_file(doc.file_id)
        if not file.file_path:
            raise ValueError("Порожній файл")
        downloaded = await message.bot.download_file(file.file_path)
        raw = downloaded.read() if hasattr(downloaded, "read") else bytes(downloaded)

        raw_text, parsed = await parse_cv_file(raw, filename)
        user = await get_or_create_user(session, message.from_user.id)

        if user.cv:
            cv = user.cv
            cv.raw_text = raw_text
        else:
            cv = CV(user_id=user.id, raw_text=raw_text)
            session.add(cv)
            user.cv = cv

        cv.skills_json = parsed.skills_json
        cv.name = parsed.name
        cv.role = parsed.role
        cv.level = parsed.level
        cv.years_exp = parsed.years_exp
        cv.languages_json = parsed.languages
        cv.location = parsed.location
        cv.relocation = parsed.relocation
        cv.work_format = parsed.work_format
        cv.timezone = parsed.timezone
        cv.primary_stack = parsed.primary_stack
        cv.secondary_stack = parsed.secondary_stack
        cv.domains = parsed.domains
        cv.project_types = parsed.project_types

        await session.flush()
        await state.clear()

        stack = ", ".join(parsed.primary_stack[:8]) if parsed.primary_stack else "—"
        await status.edit_text(
            f"✅ <b>CV завантажено!</b>\n\n"
            f"👤 {parsed.name or '—'}\n"
            f"💼 {parsed.role or '—'} ({parsed.level or '—'}, {parsed.years_exp or '?'} р.)\n"
            f"📍 {parsed.location or '—'}\n"
            f"💻 {stack}\n\n"
            f"Перевір профіль: /settings"
        )
    except ValueError as e:
        await status.edit_text(f"❌ {e}")
    except Exception:
        await status.edit_text("❌ Помилка при обробці CV. Спробуй інший файл або пізніше.")


@router.message(UploadCVStates.waiting_for_file)
async def handle_wrong_upload(message: Message) -> None:
    await message.answer("Надішли файл як документ (PDF / TXT / MD).")
