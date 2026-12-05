import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# BotFather dan olgan tokeningizni shu yerga yozing
TOKEN="9018420839:AAGx6VDYLOJ93ZR4gFdy3yPmNJ_4e92lQM8"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- 1. CHOLG'U ASBOBLARI VA QO'LDA USHLASH MA'LUMOTLARI ---
INSTRUMENTS_DATA = {
    "dutor": {
        "name": "🪕 Dutor",
        "desc": "Dutor ikki torli an'anaviy o'zbek cholg'u asbobi.",
        "hand_position": (
            "🖐 **Qo'lda ushlab turish va pozitsiya:**\n\n"
            "1. **Chap qo'l:** Dutor dastasini kaftga juda qattiq yopishtirmasdan, bosh barmoqni dasta orqasiga qo'yib, qolgan barmoqlar bilan pardalarni yengil bosasiz.\n"
            "2. **O'ng qo'l:** Qo'l bilagidan yumshoq holatda ushlanadi. Ko'rsatkich yoki bosh barmoq bilan torlar nok (shiqildoq) usulida yuqoriga va pastga qoqiladi."
        ),
        "lessons": ["1-dars: Dutor tuzilishi va to'g'ri o'tirish.", "2-dars: Pardalar va barmoq mashqlari.", "3-dars: Oddiy kuy ijro etish."],
        "video_link": "https://www.youtube.com/results?search_query=dutor+chalishni+organish"
    },
    "doira": {
        "name": "🪘 Doira",
        "desc": "Doira zarbli cholg'u asbobi bo'lib, uni ushlab turish muhim o'rin tutadi.",
        "hand_position": (
            "🖐 **Qo'lda ushlab turish va pozitsiya:**\n\n"
            "1. **Ushlab turish:** Doira chap qo'lning bosh barmog'i va boshqa barmoqlari orasiga muvozanat bilan tutiladi.\n"
            "2. **Zarbalar:** O'ng va chap qo'l barmoqlari doira yuzasiga 'Bum' (markazga) va 'Bak' (chetiga) zarbalarini aniq urish uchun bo'sh tashlangan bo'lishi lozim."
        ),
        "lessons": ["1-dars: Doirani muvozanatda ushlash.", "2-dars: 'Bum' va 'Bak' zarbalari.", "3-dars: Oddiy ritmlarni mashq qilish."],
        "video_link": "https://www.youtube.com/results?search_query=doira+ushlash+va+chalish"
    },
    "nay": {
        "name": "🎋 Nay",
        "desc": "Nay nafasli cholg'u asbobi bo'lib, tanaga nisbatan ma'lum burchak ostida tutiladi.",
        "hand_position": (
            "🖐 **Qo'lda ushlab turish va pozitsiya:**\n\n"
            "1. **Tana holati:** Nay og'izga nisbatan taxminan 45 gradus burchak ostida tutiladi.\n"
            "2. **Barmoqlar:** Chap qo'l yuqori teshiklarni, o'ng qo'l pastki teshiklarni barmoq yostiqchalari bilan havo chiqmaydigan qilib yopadi."
        ),
        "lessons": ["1-dars: Labni nayga qo'yish va nafas olish.", "2-dars: Teshiklarni yopish mashqlari.", "3-dars: Tovush chiqarish."],
        "video_link": "https://www.youtube.com/results?search_query=nay+chalishni+organish"
    },
    "tanbur": {
        "name": "🎸 Tanbur",
        "desc": "Tanbur uzun dastali torli cholg'u asbobi.",
        "hand_position": (
            "🖐 **Qo'lda ushlab turish va pozitsiya:**\n\n"
            "1. **Noxun taqish:** O'ng qo'lning ko'rsatkich barmog'iga maxsus noxun taqiladi.\n"
            "2. **Dasta:** Dasta chap qo'l bilan yengil ushlanib, o'ng qo'l noxun yordamida torlarni harakatlantiradi."
        ),
        "lessons": ["1-dars: Noxun taqish qoidalari.", "2-dars: Pardalarni bosish texnikasi.", "3-dars: Shashmaqom parchasi."],
        "video_link": "https://www.youtube.com/results?search_query=tanbur+chalishni+organish"
    }
}

# --- 2. MUSOBAQA (VIKTORINA) SAVOLLARI ---
QUIZ_QUESTIONS = [
    {"question": "1. Dutor necha torli an'anaviy o'zbek cholg'u asbobi?", "options": ["3 torli", "2 torli", "4 torli", "6 torli"], "correct": 1},
    {"question": "2. Tanbur chalish uchun o'ng qo'lning ko'rsatkich barmog'iga nima taqiladi?", "options": ["Mediator", "Noxun", "Barmoqcha", "Kuzov"], "correct": 1},
    {"question": "3. Quyidagilardan qaysi biri nafasli cholg'u asbobi hisoblanadi?", "options": ["Doira", "Dutor", "Nay", "Tanbur"], "correct": 2},
    {"question": "4. Doira asbobida asosiy 'Bum' va 'Bak' zarbalari qanday ijro etiladi?", "options": ["Tishlar yordamida", "O'ng va chap qo'l barmoqlari bilan", "Tayoqchalar bilan", "Tirsak bilan"], "correct": 1}
]

user_states = {}  # Viktorina holati uchun
user_scores = {}  # Reyting ballari uchun

# FSM holatlari (Shaxsiy reja tuzish uchun)
class StudyPlanState(StatesGroup):
    waiting_for_days = State()
    waiting_for_frequency = State()

# --- 3. ASOSIY MENYU ---
def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🪕 Dutor", callback_data="inst_dutor"),
            InlineKeyboardButton(text="🪘 Doira", callback_data="inst_doira")
        ],
        [
            InlineKeyboardButton(text="🎋 Nay", callback_data="inst_nay"),
            InlineKeyboardButton(text="🎸 Tanbur", callback_data="inst_tanbur")
        ],
        [
            InlineKeyboardButton(text="🏆 Sovrinli Musobaqa", callback_data="start_competition"),
            InlineKeyboardButton(text="📊 Top 3 Reyting", callback_data="show_leaderboard")
        ]
    ])

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        f"Assalomu alaykum, <b>{message.from_user.first_name}</b>!\n"
        "O'zbek milliy cholg'u asboblari botiga xush kelibsiz.\n\n"
        "Quyidagi bo'limlardan birini tanlang:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

# --- 4. CHOLG'U ASBOBLARI VA QO'LDA USHLASH QISMI ---
@dp.callback_query(F.data.startswith("inst_"))
async def show_instrument_info(callback: types.CallbackQuery):
    inst_key = callback.data.split("_")[1]
    data = INSTRUMENTS_DATA.get(inst_key)
    
    if not data:
        await callback.answer("Ma'lumot topilmadi.")
        return

    lessons_text = "\n".join(data["lessons"])
    
    text = (
        f"<b>{data['name']}</b>\n\n"
        f"📖 <b>Haqida:</b> {data['desc']}\n\n"
        f"{data['hand_position']}\n\n"
        f"📚 <b>O'quv darslari:</b>\n{lessons_text}\n\n"
        f"📹 Batafsil video qo'llanmani ko'rish uchun pastdagi tugmani bosing:"
    )

    keyboard_buttons = [
        [InlineKeyboardButton(text="▶️ Video darsni ko'rish", url=data["video_link"])]
    ]
    
    # Agar doira tanlangan bo'lsa, shaxsiy reja tuzish tugmasini ham qo'shamiz
    if inst_key == "doira":
        keyboard_buttons.append([InlineKeyboardButton(text="📅 Doira bo'yicha shaxsiy reja tuzish", callback_data="create_plan_doira")])
    
    keyboard_buttons.append([InlineKeyboardButton(text="🔙 Orqaga qaytish", callback_data="back_to_menu")])

    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "Asosiy menyu. Kerakli bo'limni tanlang:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

# --- 5. SHAXSIY REJA VA MASHG'ULOT JADVALI QISMI ---
@dp.callback_query(F.data == "create_plan_doira")
async def ask_total_days(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "1️⃣ Doirani necha kunda to'liq o'rganib chiqishni xohlaysiz?\n"
        "*(Iltimos, faqat raqam yuboring, masalan: 30)*",
        parse_mode="HTML"
    )
    await state.set_state(StudyPlanState.waiting_for_days)
    await callback.answer()

@dp.message(StudyPlanState.waiting_for_days)
async def process_days(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat raqam kiriting (masalan: 30):")
        return
    
    await state.update_data(total_days=int(message.text))
    await message.answer(
        "2️⃣ Haftasiga necha kun shug'ullanishni rejalashtiryapsiz?\n"
        "*(Masalan: 3, 5 yoki 7)*"
    )
    await state.set_state(StudyPlanState.waiting_for_frequency)

@dp.message(StudyPlanState.waiting_for_frequency)
async def process_frequency(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat raqam kiriting (masalan: 3):")
        return
    
    frequency = int(message.text)
    user_data = await state.get_data()
    total_days = user_data.get("total_days")
    
    total_weeks = total_days // 7 if total_days >= 7 else 1
    total_lessons = total_weeks * frequency
    
    if frequency >= 5:
        daily_routine = "Kuniga 1 marta, 30–45 daqiqa (barmoqlar ko'nikishi uchun muntazamlik muhim)."
    elif frequency >= 3:
        daily_routine = "Kuniga 1-2 marta (ertalab va kechqurun), har safar 30 daqiqadan."
    else:
        daily_routine = "Haftada kam kun bo'lgani uchun, o'sha kunlari kuniga 2 marta (1 soatdan) shug'ullanish tavsiya etiladi."

    plan_text = (
        f"🎉 <b>Siz uchun maxsus Doira o'rganish rejasi tayyor!</b>\n\n"
        f"📅 <b>Umumiy muddat:</b> {total_days} kun\n"
        f"🗓 <b>Haftalik chastota:</b> Haftasiga {frequency} kun\n"
        f"📚 <b>Jami mashg'ulotlar soni:</b> {total_lessons} ta dars\n\n"
        f"⏰ <b>Mashg'ulot tartibi (Necha marta shug'ullanish):</b>\n"
        f"• {daily_routine}\n\n"
        f"<b>Asosiy bosqichlar:</b>\n"
        f"1. Doirani to'g'ri ushlash va qo'lni bo'sh qo'yish.\n"
        f"2. 'Bum' va 'Bak' zarbalarini sekin-asta ishlash.\n"
        f"3. Oddiy ritmlarni ketma-ketlikda takrorlash.\n\n"
        f"Muvaffaqiyat! 🚀"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_menu")]
    ])

    await message.answer(plan_text, reply_markup=keyboard, parse_mode="HTML")
    await state.clear()

# --- 6. SOVRINLI MUSOBAQA (VIKTORINA) QISMI ---
def get_question_keyboard(q_index: int) -> InlineKeyboardMarkup:
    options = QUIZ_QUESTIONS[q_index]["options"]
    buttons = []
    for idx, option in enumerate(options):
        buttons.append([InlineKeyboardButton(text=option, callback_data=f"ans_{q_index}_{idx}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@dp.callback_query(F.data == "start_competition")
async def start_competition(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user_states[user_id] = {"question_index": 0, "score": 0}
    
    await callback.message.edit_text(
        f"<b>1-savol:</b>\n{QUIZ_QUESTIONS[0]['question']}",
        reply_markup=get_question_keyboard(0),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("ans_"))
async def handle_answer(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    
    if user_id not in user_states:
        await callback.answer("Musobaqani qaytadan boshlash uchun /start buyrug'ini bosing.", show_alert=True)
        return

    _, q_idx_str, ans_idx_str = callback.data.split("_")
    q_idx = int(q_idx_str)
    ans_idx = int(ans_idx_str)

    if ans_idx == QUIZ_QUESTIONS[q_idx]["correct"]:
        user_states[user_id]["score"] += 1
        await callback.answer("✅ To'g'ri!", show_alert=False)
    else:
        await callback.answer("❌ Xato javob!", show_alert=False)

    next_q_idx = q_idx + 1
    user_states[user_id]["question_index"] = next_q_idx

    if next_q_idx < len(QUIZ_QUESTIONS):
        await callback.message.edit_text(
            f"<b>{next_q_idx + 1}-savol:</b>\n{QUIZ_QUESTIONS[next_q_idx]['question']}",
            reply_markup=get_question_keyboard(next_q_idx),
            parse_mode="HTML"
        )
    else:
        final_score = user_states[user_id]["score"]
        user_scores[user_id] = final_score
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏆 Top 3 o'rin va sovrinlarni ko'rish", callback_data="show_leaderboard")],
            [InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_menu")]
        ])
        
        await callback.message.edit_text(
            f"🎉 <b>Musobaqa yakunlandi! Tabriklaymiz!</b>\n\n"
            f"Siz to'plagan ball: <b>{final_score} / {len(QUIZ_QUESTIONS)}</b>",
            reply_markup=keyboard,
            parse_mode="HTML"
        )

# --- 7. REYTING VA SOVRINLAR JADVALI ---
@dp.callback_query(F.data == "show_leaderboard")
async def show_leaderboard_callback(callback: types.CallbackQuery):
    await display_leaderboard(callback.message, edit=True)
    await callback.answer()

@dp.message(Command("reyting"))
async def cmd_reyting(message: types.Message):
    await display_leaderboard(message, edit=False)

async def display_leaderboard(target_message, edit: bool = False):
    prizes_header = (
        "🎁 <b>Musobaqa sovrinlari:</b>\n"
        "🥇 <b>1-o'rin:</b> Yaxshiroq kompyuter 💻\n"
        "🥈 <b>2-o'rin:</b> Televizor 📺\n"
        "🥉 <b>3-o'rin:</b> Telefon (Smartfon) 📱\n\n"
        "-----------------------------------\n"
    )

    if not user_scores:
        text = prizes_header + "🏆 Hozircha musobaqada qatnashganlar yo'q. Sinovdan o'ting va sovrinlar uchun kurashing!"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Musobaqani boshlash", callback_data="start_competition")],
            [InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_menu")]
        ])
    else:
        sorted_scores = sorted(user_scores.items(), key=lambda x: x[1], reverse=True)
        text = prizes_header + "🏆 <b>Musobaqa g'oliblari va o'rinlar:</b>\n\n"
        
        for index, (user_id, score) in enumerate(sorted_scores[:10], start=1):
            try:
                chat_member = await bot.get_chat(user_id)
                name = chat_member.first_name
            except:
                name = f"Ishtirokchi {user_id}"

            medal = ""
            prize_text = ""
            if index == 1:
                medal = "🥇 1-o'rin: "
                prize_text = " (Sovrin: Kompyuter 💻)"
            elif index == 2:
                medal = "🥈 2-o'rin: "
                prize_text = " (Sovrin: Televizor 📺)"
            elif index == 3:
                medal = "🥉 3-o'rin: "
                prize_text = " (Sovrin: Telefon 📱)"
            else:
                medal = f"{index}. "

            text += f"{medal}<b>{name}</b> — {score} ball{prize_text}\n"

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Musobaqani qaytadan boshlash", callback_data="start_competition")],
            [InlineKeyboardButton(text="🏠 Asosiy menyu", callback_data="back_to_menu")]
        ])

    if edit:
        await target_message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    else:
        await target_message.answer(text, reply_markup=keyboard, parse_mode="HTML")

# --- 8. BOTNI ISHGA TUSHIRISH ---
async def main():
    print("Bot muvaffaqiyatli ishga tushdi! Telegramga o'tib /start ni bosing...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())