import asyncio
import os
from dotenv import load_dotenv
from keyboards import main_kb, cancel_kb
from db import init_db, add_lead, get_all_leads

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, FSInputFile
from aiogram.fsm.state import State, StatesGroup 
from aiogram.fsm.context import FSMContext
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

dp = Dispatcher()

class LeadForm(StatesGroup):
    name = State()
    contact = State()
    task = State()

@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"Привет, {message.from_user.first_name}! Выбери нужный раздел в меню ниже 👇",
        reply_markup=main_kb,
    )

@dp.message(Command("export"))
async def export_leads(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔")
        return

    rows = get_all_leads()
    if not rows:
        await message.answer("База заявок пока пуста.")
        return

    wb = Workbook()
    ws = wb.active
    ws.title = "Заявки"
    ws.append(["ID", "Telegram ID", "Имя", "Контакт", "Задача", "Дата"])

    for row in rows:
        ws.append(list(row))

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(fill_type="solid", fgColor="1F4E78")
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    for col in ws.columns:
        col_letter = col[0].column_letter 
        max_len = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col)
        ws.column_dimensions[col_letter].width = min(max_len + 4, 60)

    file_path = "leads_export.xlsx"
    wb.save(file_path)

    await message.answer_document(
        FSInputFile(file_path),
        caption=f"📊 Выгрузка базы клиентов (всего заявок: {len(rows)})",
    )

@dp.message(F.text == "💼 Услуги и цены")
async def show_services(message: Message):
    await message.answer(
        "Наши услуги:\n"
        "• Парсинг сайтов в Excel — от 1500 ₽\n"
        "• Разработка Telegram-ботов — от 3000 ₽\n"
        "• Автоматизация на Python / C# — индивидуально"
    )

@dp.message(F.text == "📞 Контакты")
async def show_contacts(message: Message):
    await message.answer(
        "Связаться можете с администратором!"
    )

@dp.message(F.text == "📝 Оставить заявку")
async def start_lead(message: Message, state: FSMContext):
    await state.set_state(LeadForm.name)
    await message.answer("Как к вам обращаться? Напишите ваше имя:", reply_markup=cancel_kb) 

@dp.message(F.text == "❌ Отмена")
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Заявка отменена.", reply_markup=main_kb)

@dp.message(LeadForm.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(LeadForm.contact)
    await message.answer("Приятно познакомиться! Оставьте ваш телефон или @username для связи:")

@dp.message(LeadForm.contact)
async def process_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await state.set_state(LeadForm.task)
    await message.answer("Сохранил ваш контакт! Теперь напишите цель заявки:")

@dp.message(LeadForm.task)
async def process_task(message: Message, state: FSMContext, bot: Bot):
    await state.update_data(task=message.text)
    data = await state.get_data()
    await state.clear()

    add_lead(message.from_user.id, data["name"], data["contact"], data["task"])

    await bot.send_message(
        ADMIN_ID,
        f"🔔 Новая заявка!\n\n"
        f"👤 Имя: {data['name']}\n"
        f"📱 Контакт: {data['contact']}\n"
        f"📌 Задача: {data['task']}\n"
        f"🆔 Telegram ID: {message.from_user.id}",
    )


    await message.answer(
        f"✅ Заявка принята!\n\n"
        f"👤 Имя: {data['name']}\n"
        f"📱 Контакт: {data['contact']}\n"
        f"📌 Задача: {data['task']}\n\n"
        f"Мы скоро свяжемся с вами!",
        reply_markup=main_kb,
    )



async def main():
    init_db()
    bot = Bot(token=TOKEN)
    print("Бот запущен! Нажми Ctrl + C для остановки")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())