import asyncio
import logging
import re
from typing import Dict, Any

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InputFile,
    URLInputFile,
    FSInputFile,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен бота (замените на свой)
BOT_TOKEN = "8532271302:AAEzah7ECvqKV2LzLUsslcMmZMov3WedfQk"

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


# ---------- Состояния FSM ----------
class NewEmployeeFlow(StatesGroup):
    waiting_for_city = State()  # После нажатия "Новый сотрудник"
    timer_after_welcome = State()  # После приветствия, ждём таймер
    timer_after_departments = State()  # После описания отделов
    outlook_step = State()  # В процессе инструкции Outlook
    portal_step = State()  # В процессе инструкции портала
    it_bot_step = State()  # После IT-бота
    c1_step = State()  # В процессе 1С
    after_c1_done = State()  # После завершения 1С, ждём таймеры распорядка
    final_menu = State()  # Конец, ожидание возврата в меню


class SickLeaveFlow(StatesGroup):
    main_menu = State()
    after_open = State()
    after_prolong = State()
    after_close = State()
    after_work = State()
    after_payment = State()


class SalaryFlow(StatesGroup):
    main_menu = State()
    after_card = State()
    after_dates = State()
    after_holiday_calc = State()


class VacationFlow(StatesGroup):
    main_menu = State()
    faq = State()
    transfer = State()
    steps = State()
    calc = State()


# ---------- Вспомогательные функции ----------
def get_direct_gdrive_url(drive_url: str) -> str:
    """Преобразует ссылку на Google Drive в прямую ссылку для скачивания."""
    # Извлекаем ID файла из URL
    match = re.search(r"/d/([^/]+)/", drive_url)
    if match:
        file_id = match.group(1)
        return f"https://drive.google.com/uc?export=download&id={file_id}"
    return drive_url


# Словарь с прямыми ссылками на фото (из Google Drive)
PHOTO_URLS = {
    "outlook1": "https://drive.google.com/file/d/1SI9iIeE-zDW1C3szYnAzLWEpdvYQpHHq/view?usp=sharing",
    "outlook2": "https://drive.google.com/file/d/1q0jRfvQ4pCqUyWZmPCJvg_BoidBBMlFN/view?usp=sharing",
    "outlook3": "https://drive.google.com/file/d/1VZR9CVr1NeMteD4hpYI1dDLFzQhyooFN/view?usp=sharing",
    "outlook4": "https://drive.google.com/file/d/1g-2_W7945ndTdpujk9sQmKDOJgZCGrrH/view?usp=sharing",
    "portal1": "https://drive.google.com/file/d/181DEX-qthhAHqdPXiZmLz5cEHRXAVLbp/view?usp=sharing",
    "portal2": "https://drive.google.com/file/d/1G4rJJGO-8d5NLC0hpne2YK1zvmV75L4K/view?usp=sharing",
    "portal3": "https://drive.google.com/file/d/1cu4hXfzpc_ymf5QBr6ANdwBbC-VwIR2u/view?usp=sharing",
    "portal4": "https://drive.google.com/file/d/1gepzbc8WKjJoHA2LBHUFO4vucLF9QpjG/view?usp=sharing",
    "portal5": "https://drive.google.com/file/d/1WqK15AgqAls3m5UR-dOsOstsTD4Qlhs6/view?usp=sharing",
    "1c1": "https://drive.google.com/file/d/1fnKrb_lRggWH21MbQkIs8k7NYnkqTlPU/view?usp=sharing",
    "1c2": "https://drive.google.com/file/d/1BspMXrUWA6_TjLHuaDnX6lKCAmSWiBqz/view?usp=sharing",
    "1c3": "https://drive.google.com/file/d/1W_-Vny_lDYwJhL8H9xHjtMfHESjkmyS_/view?usp=sharing",
    "1c4": "https://drive.google.com/file/d/1mJ3E-vHSjbL3fOEjwdPWYmO5NPOYJEf6/view?usp=sharing",
    "1c5": "https://drive.google.com/file/d/1Do_nyo6FnCKcJYKoltMETfpH7ApWcevt/view?usp=sharing",
    "1c6": "https://drive.google.com/file/d/1HZg2JLpijTuwxn27BWdMnGyKqckqJKH4/view?usp=sharing",
    "1c7": "https://drive.google.com/file/d/1YaCXVJp5tZ1oAGFk5YYwMz60k8nB7u5P/view?usp=sharing",
    "1c8": "https://drive.google.com/file/d/1c1niHoJ9z0wb_nq3O_ngRA4i30GmiqiP/view?usp=sharing",
    "1c9": "https://drive.google.com/file/d/120_U78A4ilwion8_tdClnIyIKPT48LI2/view?usp=sharing",
    "1c10": "https://drive.google.com/file/d/1swkAD8SjWj3IEE-zsPpd8WXg9rRc8_C4/view?usp=sharing",
    "1c11": "https://drive.google.com/file/d/11cWM-xXiEiNDivsYX7sGI7b_0zgaoSFQ/view?usp=sharing",
    "money1": "https://drive.google.com/file/d/11gpghHeYyjN2da-EamlCpsDLAvqDW1I0/view?usp=sharing",
    "vacation1": "https://drive.google.com/file/d/1pP4DIjtDKZnaHnSydLZAcc3WC0BxreMd/view?usp=sharing",
    "vacation2": "https://drive.google.com/file/d/1HKpg7qJIEpAiUsyue8lUvS2Af1FecsLE/view?usp=sharing",
    "vacation3": "https://drive.google.com/file/d/1FeTjozRA6KRs5M0zpdJcqxKykuaZGGbB/view?usp=sharing",
    "vacation4": "https://drive.google.com/file/d/1nOEDJp0opZbVveTCT6h_ii15aarFirDB/view?usp=sharing",
    "vacation5": "https://drive.google.com/file/d/1n52lAvZMwJVDqKxKlz5xRx9mCiBHlu_F/view?usp=sharing",
    "vacation6": "https://drive.google.com/file/d/13S21-PNOiY1TTx91lQYZ72y_5dW2PHM3/view?usp=sharing",
    "vacation7": "https://drive.google.com/file/d/1HoVjFYnQPkw07Se7CearBqbSMamBXq1B/view?usp=sharing",
    "vacation8": "https://drive.google.com/file/d/1OL2QZC1sHUxj5v3dfPriKDW3E-JbBXgC/view?usp=sharing",
    "vacation9": "https://drive.google.com/file/d/1_RcccQDWqmUd4BZaVkHa2l7-XMkTDyJb/view?usp=sharing",
    "vacation10": "https://drive.google.com/file/d/10hwL33u06OkLcE9mCtLkgA1R8DNNg6Ff/view?usp=sharing",
    "vacation11": "https://drive.google.com/file/d/1foz74gnisDCO6CGTYhea3Pe_Vf2yHJou/view?usp=sharing",
    "vacation12": "https://drive.google.com/file/d/1jvYF_woJfXKT-749kwoLK0z1slTvcUVV/view?usp=sharing",
    "vacation13": "https://drive.google.com/file/d/1pPC46C09GmlyMHP1YB5DcxvYJpR4vVRz/view?usp=sharing",
    "vacation14": "https://drive.google.com/file/d/12E_SrxACYxN2HEcLq1KxCp4MwxPsvu77/view?usp=sharing",
}

# Преобразуем в прямые ссылки
DIRECT_PHOTO_URLS = {k: get_direct_gdrive_url(v) for k, v in PHOTO_URLS.items()}


# ---------- Клавиатуры ----------
def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню с кнопками: Новый сотрудник (активна), остальные неактивны."""
    builder = InlineKeyboardBuilder()
    builder.button(text="👤 Новый сотрудник", callback_data="new_employee")
    builder.button(text="🏖 Отпуск", callback_data="vacation_inactive")
    builder.button(text="🤒 Больничный", callback_data="sick_leave_inactive")
    builder.button(text="💰 Зарплата", callback_data="salary_inactive")
    builder.adjust(1)
    return builder.as_markup()


def get_city_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора города."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Москва", callback_data="city_moscow")
    builder.button(text="Саранск", callback_data="city_saransk")
    builder.button(text="Санкт-Петербург", callback_data="city_spb")
    builder.adjust(1)
    return builder.as_markup()


def get_outlook_next_keyboard() -> InlineKeyboardMarkup:
    """Кнопка 'Перейти к корпоративному порталу'."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Перейти к корпоративному порталу", callback_data="goto_portal")
    return builder.as_markup()


def get_it_bot_keyboard() -> InlineKeyboardMarkup:
    """Кнопка 'Перейти к IT-боту'."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Перейти к IT-боту", callback_data="goto_it_bot")
    return builder.as_markup()


def get_1c_done_keyboard() -> InlineKeyboardMarkup:
    """Кнопка 'Я закончил'."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Я закончил", callback_data="c1_done")
    return builder.as_markup()


def get_back_to_menu_keyboard() -> InlineKeyboardMarkup:
    """Кнопка 'Перейти в МЕНЮ'."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Перейти в МЕНЮ", callback_data="back_to_razvilka")
    return builder.as_markup()


def get_sick_leave_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню больничного."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Если заболел/Открытие больничного", callback_data="sick_open")
    builder.button(text="Продление больничного", callback_data="sick_prolong")
    builder.button(text="Закрытие больничного", callback_data="sick_close")
    builder.button(text="Работа на больничном", callback_data="sick_work")
    builder.button(text="Оплата больничного", callback_data="sick_payment")
    builder.adjust(1)
    return builder.as_markup()


def get_salary_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню зарплаты."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Получение зарплатной карты", callback_data="salary_card")
    builder.button(text="Расчет аванса и зарплаты в праздничные месяцы", callback_data="salary_holiday")
    builder.button(text="Расчет аванса и зарплаты в месяц отпуска", callback_data="salary_vacation")
    builder.adjust(1)
    return builder.as_markup()


def get_vacation_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню отпуска."""
    builder = InlineKeyboardBuilder()
    builder.button(text="FAQ по графику отпусков", callback_data="vacation_faq")
    builder.button(text="Перенос отпуска", callback_data="vacation_transfer")
    builder.button(text="Расчет отпускных", callback_data="vacation_calc")
    builder.adjust(1)
    return builder.as_markup()


# ---------- Обработчики команд ----------
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Добро пожаловать! Выберите раздел:",
        reply_markup=get_main_menu_keyboard()
    )


# ---------- Обработчики главного меню ----------
@dp.callback_query(F.data == "new_employee")
async def process_new_employee(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(NewEmployeeFlow.waiting_for_city)
    await callback.message.answer(
        "Выбери город офиса, где находится твое рабочее место:",
        reply_markup=get_city_keyboard()
    )


@dp.callback_query(F.data.in_(["vacation_inactive", "sick_leave_inactive", "salary_inactive"]))
async def process_inactive_button(callback: types.CallbackQuery):
    await callback.answer("Этот раздел пока недоступен", show_alert=True)


# ---------- Обработчики выбора города (Новый сотрудник) ----------
@dp.callback_query(NewEmployeeFlow.waiting_for_city, F.data.startswith("city_"))
async def process_city_selection(callback: types.CallbackQuery, state: FSMContext):
    city = callback.data.split("_")[1]
    await callback.answer()
    await state.update_data(city=city)

    if city in ("moscow", "spb"):
        welcome_text = (
            "Привет! Очень рады, что ты сегодня с нами.\n"
            "Мы тут люди увлеченные, для нас маркетинг – не просто работа, а возможность каждый день придумывать что-то крутое и решать амбициозные задачи клиентов. И теперь у нас есть ты, чтобы делать это вместе.\n"
            "Первый день на новом месте – это всегда воронка из информации, новых лиц и возможно малознакомых программ. Хочется, чтобы ты знал(а): здесь не нужно бояться задавать вопросы или делать ошибки. В Nectarin мы все когда-то были новичками, и каждый из нас помнит это чувство.\n"
            "Твоя основная задача на этой неделе – знакомиться с ребятами, вникать и привыкать к атмосфере. Мы уверены, у тебя всё получится, а команда всегда подставит плечо. Давай знакомиться, вливаться и вместе делать классные проекты! Добро пожаловать в команду, мы на связи и всегда рядом!"
        )
        await callback.message.answer(welcome_text)
        await state.set_state(NewEmployeeFlow.timer_after_welcome)

        # Запускаем таймер на 2 минуты
        asyncio.create_task(send_delayed_departments(callback.message, state))
    else:
        # Саранск - пока заглушка
        await callback.message.answer("Раздел для Саранска находится в разработке. Пожалуйста, выберите другой город.")
        await state.set_state(NewEmployeeFlow.waiting_for_city)


async def send_delayed_departments(message: types.Message, state: FSMContext):
    await asyncio.sleep(120)  # 2 минуты
    # Проверяем, не сбросил ли пользователь состояние
    current_state = await state.get_state()
    if current_state != NewEmployeeFlow.timer_after_welcome:
        return

    departments_text = (
        "Предлагаем сразу перейти к знакомству с нашими отделами. Они распределены по трем офисам, в трех городах: Москва, Саранск, Санкт-Петербург.\n"
        "Отдел по работе с клиентами\n"
        "Отвечает за построение долгосрочных отношений с клиентами. Организовывает встречи, проводит брифинги для клиента и проектной команды. Координирует внутренние ресурсы агентства. Решает возникающие вопросы и регулирует возникающие спорные вопросы. Контролирует выполнение KPI. Создает финальную отчетность по результатам работы.\n\n"
        "Отдел медиапланирования\n"
        "Находит и договаривается с площадками по условиям размещения. Создает медиапланы – документы в Excel с распределением бюджета по различным рекламным площадкам. Просчитывает бюджета, оптимизирует его и составляет промежуточные, итоговые отчеты по результатам рекламных кампаний.\n\n"
        "Отдел контекстной рекламы и e-com\n"
        "Занимается настройкой контекстной рекламы в Яндексе, включая поисковую и баннерную рекламу на сайтах. Также осуществляет отслеживание эффективности рекламных кампаний и создает промежуточную и итоговую отчетность.\n\n"
        "Отдел трафика и аналитики в социальных сетях\n"
        "Отвечает за настройку таргетированной рекламы в социальных сетях и анализ эффективности рекламных кампаний. Работает с репутационной составляющей брендов. Анализирует отзывы и при необходимости – работает с ними.\n\n"
        "Отдел СММ-контента\n"
        "Создает весь контент для социальных сетей клиентов, обеспечивая его привлекательность и актуальность.\n\n"
        "Отдел по коммуникациям с потребителем\n"
        "Ведет сообщества клиентов в социальных сетях: публикует посты, проводит розыгрыши и отвечает на сообщения и отзывы. А также работает с отзывами покупателей на маркетплейсах.\n\n"
        "Отдел креатива\n"
        "Разрабатывает и создает уникальный креативный контент.\n\n"
        "Отдел по работе с блогерами\n"
        "Отвечает за сотрудничество, коммуникацию и работу с лидерами мнений.\n\n"
        "Отдел Продакшн\n"
        "Отвечает за визуальное оформление, создание баннеров, разработку визуального стиля веб-приложений, сайтов.\n\n"
        "Отдел веб-аналитики\n"
        "Занимается анализом воронок продаж, созданием карт и маршрутов пользователей, проведением A/B-тестирований, а также разработкой аналитических дашбордов и отчетов.\n\n"
        "Отдел аудита, звонков и обращений\n"
        "Занимается прослушиванием и аудитом записей телефонных переговоров потенциальных покупателей с представителями колл-центра и отделом продаж. Выявляет целевые обращения по заданным критериям. Проводит мониторинг пропущенных/потерянных звонков.\n\n"
        "Отдел контроля KPI\n"
        "Занимается сбором и обработкой статистики с рекламных кабинетов различных площадок. Контролирует своевременный запуск рекламных кампаний. Составляет расписание отчетов, производит приоритезацию проектов. Готовит промежуточные, итоговые отчеты по рекламных кампаниям.\n\n"
        "Отдел продаж\n"
        "Создает стратегию по привлечению нового бизнеса, разрабатывает клиентов, выстраивает с ними партнерские отношения. Проводит переговоры. Допродает новые услуги агентства\n\n"
        "Отдел маркетинга\n"
        "Занимается организацией участия агентства в отраслевых конференциях и рейтингах, планированием календаря мероприятий. Подает работы агентства на фестивали. Выстраивает и поддерживает отношения с профильными СМИ. Мониторит упоминания конкурентов.\n\n"
        "IT-отдел\n"
        "Обеспечивает работоспособность компьютеров и ноутбуков, настраивает программы и приложения, а также подготавливает оборудование для новых сотрудников.\n\n"
        "Финансово-Юридический отдел\n"
        "Отвечает за юридические аспекты рекламных кампаний и решает юридические и финансовые вопросы внутри агентства.\n\n"
        "HR-отдел\n"
        "Занимается подбором и адаптацией персонала, проведением собеседований и организацией экскурсий для соискателей, практикантов и гостей офиса. А также организацией внутренних мероприятий."
    )
    await message.answer(departments_text)
    await state.set_state(NewEmployeeFlow.timer_after_departments)

    # Запускаем таймер на 2 минуты для следующего шага (Outlook)
    asyncio.create_task(send_outlook_instruction(message, state))


async def send_outlook_instruction(message: types.Message, state: FSMContext):
    await asyncio.sleep(120)
    current_state = await state.get_state()
    if current_state != NewEmployeeFlow.timer_after_departments:
        return

    await message.answer(
        "<b>Outlook</b> – это корпоративная почта, куда приходят письма и рассылки по рабочим задачам.\n"
        "<b>Как отправить письмо</b>\n"
        "1. Нажми на кнопку «Создать сообщение»"
    )
    # Отправляем фото
    await message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["outlook1"]))

    await message.answer(
        "2. В появившемся окне выбери, кому будет отправлено письмо. Для этого нажми на кнопку «Кому»."
    )
    await message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["outlook2"]))

    await message.answer(
        "3. Выбери из списка сотрудников нужного тебе адресата. Поиск должен быть по имени сотрудника, а не по фамилии. Как только найдешь нужного тебе человека – кликни на него два раза и нажми «Ок»."
    )
    await message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["outlook3"]))

    await message.answer(
        "В копию ты можешь внести тех, кто должен увидеть письмо, но не является прямым его адресатом.\n"
        "И не забудь заполнить тему письма, иначе оно просто потеряется у адресатов среди других писем. И в случае необходимости, найти его будет сложно.\n"
        "<b>Как ответить на сообщение.</b>\n"
        "Для того, чтобы ответить на сообщение и твой ответ увидели все адресаты письма, нажми на кнопку «Ответить всем»"
    )
    await message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["outlook4"]))

    await message.answer(
        "А теперь давай перейдем к корпоративному порталу",
        reply_markup=get_outlook_next_keyboard()
    )
    await state.set_state(NewEmployeeFlow.outlook_step)


@dp.callback_query(NewEmployeeFlow.outlook_step, F.data == "goto_portal")
async def process_goto_portal(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(NewEmployeeFlow.portal_step)

    await callback.message.answer(
        "В день приема тебе придет письмо на рабочую почту Outlook. Там будет ссылка на регистрацию. Нажми и зарегистрируйся. Теперь в твоём распоряжении находится корпоративный портал с курсами, анонсами мероприятий и другими полезными материалами.\n"
        "На главной странице ты найдёшь: новости, мероприятия, анонсы новых обучающих материалов.\n"
        "В разделе команда - вся структура подразделений и отделов агентства. Здесь ты можешь найти любого сотрудника, посмотреть его отдел, стаж, руководителя и контакты."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["portal1"]))

    await callback.message.answer(
        "Если тебе нужно быстро найти кого-то из сотрудников, нажми сверху на желтую кнопку «Список сотрудников». И в поиске напиши его «приметы»: ФИО / контакты / отдел и т.д."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["portal2"]))

    await callback.message.answer(
        "Инфо – здесь собрана вся необходимая для тебя информация: удаленный доступ, отпуска, зарплата, оформление справок, больничный лист.\n"
        "Обучение – на этой странице собрано большое количество обучающих материалов."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["portal3"]))

    await callback.message.answer(
        "Тебе, как новичку, нужно обязательно пройти минимум три курса:\n"
        "1. Бизнес-процессы клиентского отдела. (Вкладка «Обучающие материалы»)\n"
        "2. Курс для начинающих по Excel. (Вкладка «Курсы»)\n"
        "3. Курс(ы) от куратора/руководителя.\n"
        "Их прохождение – обязательное условие завершения испытательного срока.\n"
        "В каждом курсе есть тесты с определённым количеством попыток. Если тебе не хватило попыток, чтобы пройти тест – напиши в HR-отдел с просьбой открыть доступ ещё раз. Укажи название курса и полностью название теста, как указано на платформе.\n"
        "Кроме обязательных курсов, ты можешь посмотреть Nекторий. Это короткие обучающие видеоролики от сотрудников нашего агентства."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["portal4"]))

    await callback.message.answer(
        "Некоторые видеоролики Neктория соединены в единый плейлист на конкретную тему. Их можно посмотреть во вкладке «Юниты»."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["portal5"]))

    await callback.message.answer(
        "А теперь давай перейдем к IT-боту",
        reply_markup=get_it_bot_keyboard()
    )
    await state.set_state(NewEmployeeFlow.it_bot_step)


@dp.callback_query(NewEmployeeFlow.it_bot_step, F.data == "goto_it_bot")
async def process_goto_it_bot(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(NewEmployeeFlow.c1_step)

    await callback.message.answer(
        "@itsupportnectarin_bot\n"
        "Он может установить программу на твой компьютер или исправить что-то, если сломалось, неправильно работает и тд.\n"
        "Пишешь в бот: «Коллеги, привет! Установите на мой компьютер (название программы)...»\n"
        "В случае, если тебе нужен удаленный доступ – сотрудники IT-отдела также помогут. Но не забудь это со своим руководителем."
    )
    # Кнопка для перехода к 1С
    builder = InlineKeyboardBuilder()
    builder.button(text="Перейти к 1С: Личный кабинет сотрудника", callback_data="goto_1c")
    await callback.message.answer(
        "Нажми кнопку для продолжения:",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(NewEmployeeFlow.c1_step, F.data == "goto_1c")
async def process_goto_1c(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(NewEmployeeFlow.c1_step)  # остаёмся в этом состоянии для последующих шагов

    await callback.message.answer(
        "<b>ВАЖНО:</b> после каждого шага, а именно: после прикрепления заявления, выпуска электронной печати – перезапустите приложение. Иногда оно не видит выполненного действия.\n"
        "А также после этих шагов отпишитесь HR, что вы их сделали (часть функций контролируется вручную бухгалтерией, поэтому они должны знать, что вы проделали тот или иной шаг в 1С и смогли что-то подгружать)"
    )
    await callback.message.answer(
        "1. Скачать приложение «1С:Личный кабинет сотрудника» в AppStore или GooglePlay\n\n"
        "2. Дождаться письма от Ирины Томских и SMS с ключом активации (6 символов)"
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c1"]))

    await callback.message.answer(
        "3. Ввести код активации и придумать пароль для входа"
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c2"]))

    await callback.message.answer(
        "<b>Важно:</b> пароль нужно запомнить. А лучше записать.\n"
        "Минимум раз в 2 недели нужно заходить в приложение и подписывать приходящие документы."
    )
    await callback.message.answer(
        "4. Заполнить согласие на присоединение к КЭДО (делается при оформлении с HR)."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c3"]))
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c4"]))

    await callback.message.answer(
        "5. Сделать скан или фото соглашения (можно попросить у HR)"
    )
    await callback.message.answer(
        "6. Прикрепить в приложении скан или фото соглашения и отправить\n\n"
        "1. На главной странице найти пункт «Документы» и нажать на «Подключиться»."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c5"]))

    await callback.message.answer(
        "2. Найти 3 раздел «Загрузите подписанное соглашение» и нажать поле «Приложить»\n\n"
        "Затем выбрать из файлов телефона скан или фото и прикрепить."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c6"]))

    await callback.message.answer("Нажать на желтую кнопку внизу.")
    await callback.message.answer(
        "7. На главной странице нажать на пятый блок снизу « ··· »"
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c7"]))

    await callback.message.answer("8. Нажать на раздел «Профиль»")
    await callback.message.answer(
        "9. Пролистнуть почти донизу и найти блок «Согласие на присоединение к КЭДО». Нажать на второй пункт с электронной подписью."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c8"]))

    await callback.message.answer(
        "<b>Важно:</b> если отображается, что электронная подпись недоступна – просто перезапустите приложение."
    )
    await callback.message.answer(
        "10. После нажатия можно выпускать электронную подпись. Придумай пароль и обязательно его запомните. Он может совпадать с тем, который ты ввел при начальной регистрации."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c9"]))

    await callback.message.answer(
        "11. Зайди в 3 раздел снизу «Документы на подписание». Тебе нужно подписать электронной подписью всё, что пришло."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c10"]))
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["1c11"]))

    await callback.message.answer(
        "Как только ты подпишешь все документы в приложении – регистрации в 1С закончена. Не забывай свой пароль и заходи в приложение минимум раз в 2 недели."
    )
    await callback.message.answer(
        "Если закончил процедуру в «1С:Личный кабинет сотрудника» - нажми на кнопку «Я закончил».",
        reply_markup=get_1c_done_keyboard()
    )
    await state.set_state(NewEmployeeFlow.after_c1_done)


@dp.callback_query(NewEmployeeFlow.after_c1_done, F.data == "c1_done")
async def process_c1_done(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(NewEmployeeFlow.final_menu)

    await callback.message.answer(
        "Теперь поговорим о распорядке дня в агентстве.\n"
        "Рабочий день в агентстве для большинства сотрудников с 10:00 до 19:00.\n"
        "Обед – плавающий. Ты можешь выбрать любой час в интервале с 13:00 до 16:00. Например, в понедельник обедаешь с 14:30 до 15:30, во вторник – с 15:00 до 16:00 и тд. Не забудь заранее оповестить об этом своего руководителя.\n"
        "Дресс-кода нет. Но обязательно нужно иметь вторую обувь, чтобы не заносить грязь в офис. Это могут быть тапочки, кеды или любая другая чистая и удобная обувь.\n"
        "Если тебе нужно срочно отойти, или ты задерживаешься, обязательно сообщи об этом куратору или руководителю отдела. Если нужно отпроситься на весь день, необходимо написать заявление на отпуск за свой счёт (информация об этом в блоке «Отпуск»)."
    )
    # Запускаем таймер на 90 секунд для следующего блока
    asyncio.create_task(send_kitchen_info(callback.message, state))


async def send_kitchen_info(message: types.Message, state: FSMContext):
    await asyncio.sleep(90)
    current_state = await state.get_state()
    if current_state != NewEmployeeFlow.final_menu:
        return

    await message.answer(
        "Кухня и аптечка.\n"
        "На кухне всегда в твоем распоряжении – чай, кофе, сахар, столовые приборы, салфетки, одноразовая посуда.\n"
        "Есть холодильник, где можно хранить свои продукты (надеюсь, ты правильно понимаешь слово «хранить»? Оно не подразумевает выращивание плесени).\n"
        "Береги, пожалуйста, микроволновки, грей еду прикрытой. Кулеры также в твоем распоряжении, но не стоит забывать о том, что вода жидкая: если пролил воду – вытри за собой :)\n"
        "У нас есть кофе-машины (НО, если ты не знаешь, как ими пользоваться, спроси у коллег. Это проще, чем потом её ремонтировать).\n"
        "Проявляй уважение к коллегам: пролил молоко – протри (в наличии влажные салфетки), рассыпал кофе, сахар, соль – прибери, пообедал – протри за собой стол (влажные салфетки всё еще в наличии), в холодильнике твой обед не дождался тебя и испортился – выбрось его.\n"
        "В офисе есть аптечка. Если ты хочешь ею воспользоваться – обратись к офис-менеджеру/секретарю на ресепшене."
    )
    # Таймер 120 секунд до следующего
    asyncio.create_task(send_communication_info(message, state))


async def send_communication_info(message: types.Message, state: FSMContext):
    await asyncio.sleep(120)
    current_state = await state.get_state()
    if current_state != NewEmployeeFlow.final_menu:
        return

    await message.answer(
        "Коммуникация и активности офиса.\n"
        "После всех регистраций может поговорить о приятном, а именно о наших активностях и общению с коллегами.\n"
        "Основным каналом общения является чат сотрудников. Ссылку на него можно получить в отделе HR.\n"
        "Чтобы быть в курсе новостей, мероприятий, активностей агентства – нужно подписаться на Nectarin Home. Ссылку можно спросить в HR. Кстати, по четвергам в канале проходит конкурс «Угадай Нектаринку». Ты можешь отправить Алисе Алферовой (@kleeeeeepa) свою детскую фотографию, а коллеги попробуют угадать."
    )
    asyncio.create_task(send_food_info(message, state))


async def send_food_info(message: types.Message, state: FSMContext):
    await asyncio.sleep(120)
    current_state = await state.get_state()
    if current_state != NewEmployeeFlow.final_menu:
        return

    await message.answer(
        "Точки питания.\n"
        "Наши коллеги часто заказывают в офис доставки. Из самого популярного:\n"
        "Доставка «Самокат»\n"
        "Доставка «Купер»\n"
        "Доставка «Яндекс.Еда»\n"
        "Доставка «Яндекс Лавка»\n"
        "Доставка «Вкусвилл»\n"
        "Доставки супермаркетов\n\n"
        "Выгоднее всего заказывать вскладчину. Поэтому если у тебя появилось желание – пиши в общий чатик сотрудников и вместе формируйте заказ.\n\n"
        "Если хочется куда-то сходить пообедать, то в пешей доступности есть достопримечательности и места на любой вкус, все зависит от твоего настроения.\n\n"
        "На День Рождения обычно заказывают пиццу или какие-то сладости."
    )
    asyncio.create_task(send_final_message(message, state))


async def send_final_message(message: types.Message, state: FSMContext):
    await asyncio.sleep(60)
    current_state = await state.get_state()
    if current_state != NewEmployeeFlow.final_menu:
        return

    await message.answer(
        "Вот мы немного и познакомились с отделами агентства, зарегистрировались на необходимых ресурсах.\n\n"
        "В ближайшие дни тебя ждет погружение в проекты и знакомство с процессами. Не пытайся запомнить всё и сразу, всему свое время.\n\n"
        "Если для записей тебе нужен блокнот и ручка подходи в офис-менеджеру.\n\n"
        "Всю информацию по зарплате, отпускам, больничному, оформлению справок – ты можешь найти в боте. Нажми на кнопку «Перейти в МЕНЮ» и выбирай нужный тебе блок.",
        reply_markup=get_back_to_menu_keyboard()
    )


# ---------- Возврат в меню (razvilka) ----------
@dp.callback_query(F.data == "back_to_razvilka")
async def back_to_razvilka(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.answer(
        "Выбери город офиса, где находится твое рабочее место:",
        reply_markup=get_city_keyboard()
    )


# ---------- Обработчики раздела "Больничный" ----------
# В главном меню кнопка неактивна, но если мы реализуем активацию позже, добавим хендлеры.
# Пока сделаем заглушки с возвратом в меню.

@dp.callback_query(F.data == "sick_open")
async def sick_open_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SickLeaveFlow.after_open)
    await callback.message.answer(
        "<b>Если заболел / Открытие больничного</b>\n"
        "Если заболел, у тебя поднялась температура, то лучше остаться дома! Обязательно предупреди об этом своего непосредственного руководителя и HR-отдел.\n"
        "Необходимо написать письмо в Outlook, где будут указаны даты открытия/закрытия больничного листа и по возможности его номер.\n"
        "<b>Кому:</b> Отдел персонала (hr@nectarin.ru)\n"
        "<b>Копия:</b> Твой руководитель\n"
        "<b>Тема:</b> Больничный // УК // Фамилия\n"
        "Больничный // ТП // Фамилия\n"
        "Больничный // НТ // Фамилия\n"
        "Больничный // ДМБ // Фамилия\n"
        "<b>Текст:</b>\n"
        "Коллеги, добрый день. Уведомляю, что мне открыли больничный в связи с ухудшением состояния здоровья. Электронный больничный лист открыт с _______по _____."
    )
    await asyncio.sleep(60)
    await callback.message.answer(
        "Больничный может оформить любой врач (участкового терапевта можно вызвать на дом, записаться в регистратуре или использовать онлайн-площадки поликлиник).\n"
        "Название организаций для больничного листа:\n"
        "ООО УК НЕКТАРИН\n"
        "ООО ТРИНИТИ ПРОДАКШН\n"
        "ООО НЕКТАРИН ТЕХНОЛОДЖИС\n"
        "ООО ДИДЖИТАЛ МЕДИА БАИНГ\n"
        "Больничный открывают в день, когда впервые пришел на прием (или в день, когда врач пришел к тебе)."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Продление больничного", callback_data="sick_prolong")
    await callback.message.answer(
        "Чтобы узнать о продлении больничного – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "sick_prolong")
async def sick_prolong_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SickLeaveFlow.after_prolong)
    await callback.message.answer(
        "<b>ПРОДЛЕНИЕ БОЛЬНИЧНОГО</b>\n"
        "Если тебе продлили больничный, напиши об этом в почте. В той же ветке.\n"
        "Текст письма:\n"
        "Коллеги, добрый день! Мой больничный лист продлен до _______."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Закрытие больничного", callback_data="sick_close")
    await callback.message.answer(
        "Чтобы узнать о закрытии больничного – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "sick_close")
async def sick_close_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SickLeaveFlow.after_close)
    await callback.message.answer(
        "<b>ЗАКРЫТИЕ БОЛЬНИЧНОГО</b>\n"
        "После того, как больничный будет закрыт, в личном кабинете на Портале государственных услуг тебе придет уведомление, где больничный лист будет доступен для скачивания.\n\n"
        "Как только тебе закрыли больничный лист, напиши об этом в почте. В той же ветке.\n"
        "Текст письма:\n"
        "Коллеги, добрый день! Мой больничный лист закрыт сегодня.\n\n"
        "Больничный автоматически загрузится нам в систему. Приносить бумажные не нужно."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Работа на больничном", callback_data="sick_work")
    await callback.message.answer(
        "Чтобы узнать о том можно ли работать во время больничного – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "sick_work")
async def sick_work_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SickLeaveFlow.after_work)
    await callback.message.answer(
        "<b>РАБОТА НА БОЛЬНИЧНОМ</b>\n"
        "На больничном можно работать. Не забудь это указать HR-отделу и своему руководителю. В таком случае твой совокупный доход за месяц не изменится."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Оплата больничного", callback_data="sick_payment")
    await callback.message.answer(
        "Чтобы узнать как оплачивается больничный – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "sick_payment")
async def sick_payment_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SickLeaveFlow.after_payment)
    await callback.message.answer(
        "<b>ОПЛАТА БОЛЬНИЧНОГО</b>\n"
        "Больничный оплачивается согласно стажу:\n"
        "– при стаже до 6 месяцев пособие начисляют в размере не более одного МРОТ за месяц;\n"
        "– если стаж от 6 месяцев до 5 лет — один день больничного «стоит» 60 % от среднего заработка в расчетные два года;\n"
        "– если стаж от 5 до 8 лет — 80 %;\n"
        "– при стаже свыше 8 лет — 100%."
    )
    await asyncio.sleep(30)
    await callback.message.answer(
        "Важно: считается именно <b>страховой стаж</b>, а не трудовой стаж в агентстве.\n"
        "Т.е. если ты работаешь в агентстве 8 месяцев, но при этом ранее официально работал 9 лет в другой компании, то твой страховой стаж – 9 лет. И выплаты будут именно по ставке в 100% от среднего заработка в расчетные два года."
    )
    await asyncio.sleep(30)
    await callback.message.answer(
        "Средний заработок можно посчитать по формуле:\n"
        "Общий доход за 24 месяца / 24 мес. / 29,3 ср. кол. дней в месяце.\n"
        "<b>Важно</b>: в общий доход включаются только сумма авансов, зарплат, премий.\n"
        "Отпускные, больничные, декретные, командировки – не учитываются.\n\n"
        "Для примера возьмем Ивана. Он работает в агентстве 2 года, его доход – 50 000 руб.\n"
        "(50 000 * 24 мес.) / 24 мес. / 29,3 = 1706,48 руб – средний заработок за день\n"
        "(1706,48 * 0,60) * 14 дней больничного = 14 334,4 руб. Именно столько заплатят Ивану во время больничного\n\n"
        "Если ты работаешь в агентстве меньше двух лет и до устройства работал где-то ещё, то нужно учитывать доход и с того места работы.\n"
        "К примеру, если ты работаешь в агентстве год, то тебе нужно кроме дохода в агентстве за год посчитать и свой доход на предыдущем месте, тоже за год. Их сложить и потом разделить."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="В меню", callback_data="back_to_razvilka")
    await callback.message.answer(
        "Блок про больничный завершен. Для перехода в меню нажми кнопку «В меню»",
        reply_markup=builder.as_markup()
    )


# ---------- Обработчики раздела "Зарплата" ----------
@dp.callback_query(F.data == "salary_card")
async def salary_card_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SalaryFlow.after_card)
    await callback.message.answer(
        "<b>ПОЛУЧЕНИЕ ЗАРПЛАТНОЙ КАРТЫ</b>\n\n"
        "Для сотрудников ООО УК «Нектарин» зарплатный проект в Альфа-Банке, для сотрудников ООО «Тринити Продакшн» и ООО «Нектарин Технолоджис» - в банке ВТБ. Мы закажем карту для тебя в день приема на работу, тогда ты сможешь получить ее в ближайшем отделении банка.\n"
        ":red_circle: <b>КАК ПОЛУЧИТЬ И АКТИВИРОВАТЬ ЗАРПЛАТНУЮ КАРТУ АЛЬФА-БАНКА?</b>\n"
        "Когда карта будет готова, тебе на телефон придет смс-оповещение. Забрать ее нужно лично в отделении Альфа-Банка.\n"
        "Москва: Земляной Вал, д.41.\n"
        "Саранск: ул. Коммунистическая, д.52\n"
        "Санкт-Петербург: Лиговский просп., 73\n"
        "<b>Не забудь взять с собой паспорт.</b>\n"
        ":large_blue_circle: <b>КАК ПОЛУЧИТЬ И АКТИВИРОВАТЬ ЗАРПЛАТНУЮ КАРТУ БАНКА ВТБ?</b>\n"
        "Когда карта будет готова, тебе на телефон придет смс-оповещение. Получить карту нужно лично в отделении банка ВТБ по адресу: пр. Ленина, д.19. Не забудь взять с собой паспорт.\n"
        "Москва: ул. Покровка, 28, стр. 1\n"
        "Саранск: пр. Ленина, д.19\n"
        "Санкт-Петербург: Загородный просп., 17\n\n"
        "<b>После получения карты просьба отписаться HR-отделу</b>\n\n"
        "Информируем, что если тебе в отделении будут навязывать кредитные карты – смело отказывайся, выдача зарплатной карты не имеет отношения к кредитной карте."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Даты выплат", callback_data="salary_dates")
    await callback.message.answer(
        "Чтобы узнать о датах выплаты аванса и зарплаты – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "salary_dates")
async def salary_dates_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SalaryFlow.after_dates)
    await callback.message.answer(
        "<b>ДАТЫ ВЫПЛАТ</b>\n"
        "Даты выплат: 15 – аванс (если 15-ое число месяца выпадает на выходной, то выплата аванса переносится на ближайший предшествующий будний день), последний рабочий день месяца - зарплата.\n"
        "Снятие наличных без комиссии в банкомате любого банка."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Расчет аванса и зарплаты в праздничные месяцы", callback_data="salary_holiday")
    await callback.message.answer(
        "Чтобы узнать о расчете аванса и зарплаты в праздничные месяцы – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "salary_holiday")
async def salary_holiday_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SalaryFlow.after_holiday_calc)
    await callback.message.answer(
        "<b>РАСЧЕТ АВАНСА И ЗАРПЛАТЫ В ПРАЗДНИЧНЫЕ МЕСЯЦЫ</b>\n"
        "В праздничный месяц (например, в январе) сумма общей выплаты будет такой же, как и в обычный месяц без праздников. Но будет разница в сумме аванса и зарплаты, т.к. рабочих дней меньше.\n"
        "Ты можешь посчитать, сколько у тебя будет аванс и зарплата по формуле:\n"
        "Заработок за месяц / количество рабочих дней"
    )
    await asyncio.sleep(20)
    await callback.message.answer(
        "<b>ПРИМЕР</b>\n"
        "Возьмем январь 2026. Рабочих дней в этом месяце всего 15, вместо 21-23. Для примера возьмем месячный заработок сотрудника – 50 000.\n"
        "50 000 / 15 раб.дней = 3 333 руб. Столько стоит один рабочий день в январе. Для примера, в июле рабочий день стоит 2 173 при таком же доходе.\n"
        "От первого рабочего дня до аванса всего 4 дня. Значит аванс будет 13 332 руб. (3 333 * 4 рабочих дня)\n"
        "До зарплаты 11 рабочих дней. Сумма зарплаты будет 36 663 руб.\n"
        "Итого 49 995 за январь."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["money1"]))
    await callback.message.answer(
        "И повторимся, твой заработок в праздничный месяц будет таким же, как и в обычный. В январе ты получишь столько же, сколько и в июле (если ты не уходил на больничный/отпуск)"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Расчет аванса и зарплаты в месяц отпуска", callback_data="salary_vacation")
    await callback.message.answer(
        "Чтобы узнать о расчете аванса и зарплаты в месяц отпуска – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "salary_vacation")
async def salary_vacation_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer(
        "<b>РАСЧЕТ АВАНСА И ЗАРПЛАТЫ В МЕСЯЦ ОТПУСКА</b>\n"
        "1. Необходимо посчитать количество рабочих дней в этом месяце (праздничные дни не в счет).\n"
        "2. Разделить свой месячный заработок на количество рабочих дней в этом месяце.\n"
        "3. Получившийся результат (стоимость одного рабочего дня) умножить на количество дней, в которые ты будешь работать.\n"
        "Так мы получим доход за месяц без учета отпускных.\n\n"
        "<b>ПРИМЕР:</b>\n"
        "Иван уходит в отпуск в марте 2026, с 16 по 29. Это 14 дней. Всего рабочих дней в марте – 21, из них он будет работать 11 дней. Его доход 50 000 рублей.\n\n"
        "50 000 / 21 раб.день = 2 381 руб (стоимость рабочего дня).\n"
        "2 381 * 11 раб. дней = 26 191 руб (месячный доход без учета отпускных)"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Подсчет отпускных", callback_data="vacation_calc_from_salary")
    builder.button(text="Меню", callback_data="back_to_razvilka")
    await callback.message.answer(
        "Если ты хочешь посчитать сумму своих отпускных – нажми на кнопку «Подсчет отпускных». Если выйти в меню – нажми «Меню».",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "vacation_calc_from_salary")
async def vacation_calc_from_salary(callback: types.CallbackQuery, state: FSMContext):
    # Перенаправляем на расчет отпускных (из ветки Отпуск)
    await callback.answer()
    await state.set_state(VacationFlow.calc)
    await send_vacation_calc_content(callback.message)


# ---------- Обработчики раздела "Отпуск" ----------
async def send_vacation_calc_content(message: types.Message):
    await message.answer(
        "<b>Расчет отпускных</b>\n\n"
        "Отпускные рассчитываются по среднему дневному заработку за последний за год. Формула расчета:\n"
        "Общий доход за 12 месяцев / 12 мес. / 29,3 ср. кол. дней в месяце\n\n"
        "<b>Важно: в общий доход включаются только сумма авансов, зарплат, премий. Отпускные, больничные, декретные, командировки – не учитываются.</b>"
    )
    await asyncio.sleep(40)
    await message.answer(
        "Посмотреть свой доход за каждый месяц года можно в 1С: Личный кабинет сотрудника.\n"
        "На главной странице нажать на самый верхний раздел «Зарплата». Там будут указаны выплаты за каждый месяц с момента трудоустройства. Учти, что там указывается не только месячная оплата труда, но отпускные/больничные/декретные. Чтобы посмотреть из чего сложился месячный доход – щелкни на тот или иной месяц."
    )
    await message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation12"]))
    await message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation13"]))
    await message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation14"]))
    await asyncio.sleep(30)
    await message.answer(
        "Возьмем для примера Ивана с его доходом 50 000 руб. в месяц:\n"
        "600 000 / 12 / 29,3 = 1 706, 48 руб. Именно столько у Ивана средний дневной заработок. И столько стоит один день отпуска. Но опять же, он не уходил в отпуск и на больничный.\n\n"
        "Если ты работаешь в агентстве меньше года, то расчетный период будет короче, а не 12 месяцев. И начинаться будет со дня трудоустройства.\n\n"
        "<b>Примечание:</b> если будешь самостоятельно считать отпускные, есть вероятность ошибки в итоговой сумме. Всё-таки у бухгалтерии есть специальные программы и софт, которые высчитывают всё по нужным параметрам."
    )
    # Кнопка возврата в меню
    builder = InlineKeyboardBuilder()
    builder.button(text="В меню", callback_data="back_to_razvilka")
    await message.answer(
        "Для возврата в главное меню нажмите кнопку ниже.",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "vacation_faq")
async def vacation_faq_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(VacationFlow.faq)
    await callback.message.answer(
        "<b>FAQ ПО ГРАФИКУ ОТПУСКОВ ДЛЯ ТЕХ, КТО ЯВЛЯЕТСЯ ШТАТНЫМ СОТРУДНИКОМ</b>\n\n"
        "<b>Нужно ли теперь писать заявление на отпуск в 1С как раньше?</b>\n"
        "• Если твой отпуск уже есть в графике отпусков – дополнительно ничего не требуется; теперь система 1С КЭДО сама будет присылать уведомление о предстоящем запланированном отпуске не позднее чем за 2 недели до его начала.\n"
        "Посмотреть свои даты отпуска можно в приложении 1С:Личный кабинет сотрудника – 4 раздел снизу с иконкой чемодана. Листай его почти до конца, там будет «График отпусков»"
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation1"]))
    await asyncio.sleep(20)
    await callback.message.answer(
        "<b>Сколько вообще у меня отпускных дней в году?</b>\n"
        "• Количество отпускных дней в каждом году: 28 (включая выходные, исключая праздничные дни), именно это количество ты запланировал.\n\n"
        "<b>А если я хочу больше дней отпуска?</b>\n"
        "У большинства из вас есть остатки неиспользованных отпускных дней за прошлые года – смело берите их сверх уже запланированных 28 дней на 2026 год.\n"
        "Дни прошлых лет, не внесенные в график отпусков, оформляются как раньше, письмом+заявлением через 1С КЭДО.\n"
        "<b>Письмо:</b>\n"
        "Кому: Ирина Томских i.tomskih@nectarin.ru (если она отпуске, то Виолетте Казимировой v.kazimirova@nectarin.ru), своему руководителю.\n"
        "Копия: Отдел персонала hr@nectarin.ru\n"
        "Тема:\n"
        "Согласование отпуска // УК // Фамилия\n"
        "Согласование отпуска // ТП // Фамилия\n"
        "Согласование отпуска // НТ // Фамилия\n"
        "Согласование отпуска // ДМБ // Фамилия\n"
        "УК – ООО УК «Нектарин»\n"
        "ТП – ООО «Тринити Продакшн»\n"
        "НТ – ООО «Нектарин Технолоджис»\n"
        "ДМБ – ООО «Диджитал Медиа Баинг»\n\n"
        "Текст письма:\n"
        "Коллеги, добрый день! Прошу согласовать мне оплачиваемый отпуск продолжительностью ___ дней с ___ по____.\n\n"
        "Как только твой руководитель поставит «ок». Можешь формировать заявление в 1С:Личный кабинет сотрудника."
    )
    await asyncio.sleep(60)
    await callback.message.answer(
        "<b>Что если я ошибся/планы изменились и те даты, которые в графике, уже не актуальны?</b>\n"
        "• В этом случае отпуск необходимо будет перенести с тем же количеством дней, что и было запланировано, чтобы в сумме вышло те же 28 дней.\n"
        "• Не забудьте получить ОК от своего руководителя на новые даты.\n"
        "• Для переноса отпуска пришлите скан заявления о переносе дат на HR+Ирина Томских не позднее дня получения уведомления о предстоящем отпуске (помним, уведомление придет через личный кабинет 1С за 2 недели до начала отпуска); оригинал заявления необходимо передать в HR отдел.\n\n"
        "<b>А если я не «выгуляю» все 28 дней?</b>\n"
        "• Мы хотим, чтобы сотрудники реализовывали свое право на отпуск, поэтому и следуем закону, составляя график отпусков. Отдохнувший сотрудник-продуктивный сотрудник."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Перенос отпуска", callback_data="vacation_transfer")
    await callback.message.answer(
        "Чтобы узнать о переносе отпуска – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "vacation_transfer")
async def vacation_transfer_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(VacationFlow.transfer)
    await callback.message.answer(
        "<b>ПЕРЕД ПЕРЕНОСОМ ОТПУСКА ОБРАТИ ВНИМАНИЕ НА:</b>\n\n"
        "<b>1. Заявление нужно написать не позднее чем за 14 дней до начала отпуска</b>\n"
        "Если ты, например, хочешь пойти в отпуск 16 марта, то заявление нужно написать не позднее 2 марта. Получается – 27 февраля. В противном случае – отпуск не перенесут."
    )
    await asyncio.sleep(20)
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation2"]))
    await asyncio.sleep(60)
    await callback.message.answer(
        "<b>2. Отказаться от отпуска нельзя. Только изменить даты</b>\n\n"
        "В твоем графике должно быть <b>не меньше 28 дней</b> отпуска в 2026 году."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation3"]))
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation4"]))
    await asyncio.sleep(20)
    await callback.message.answer(
        "<b>3. При переносе отпуска нужно учесть, чтобы общее количество дней «нового» отпуска совпадало с количеством дней «старого»</b>\n"
        "Но <b>одна часть</b> отпуска обязательно должна быть <b>14 дней</b>, а вторую можно дробить."
    )
    await asyncio.sleep(20)
    await callback.message.answer(
        "Например, по утвержденному графику у тебя отпуск с 1 по 14 апреля. Но хочешь перенести отпуск на июль. Тогда указываешь либо с 1 по 14 июля (или любые другие даты), главное – чтобы было также 14 дней."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation5"]))
    await asyncio.sleep(20)
    await callback.message.answer(
        "Либо дробишь на две части: с 1 по 7 июля и с 20 по 26 июля."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation6"]))
    await asyncio.sleep(20)
    await callback.message.answer(
        "Месяц не обязательно должен быть один для обеих частей отпуска, можно в разные месяцы. Главное – чтобы общее количество дней отпуска было не меньше 28 за год. И один отпуск должен быть 14 дней."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Шаги по переносу", callback_data="vacation_steps")
    await callback.message.answer(
        "Шаги по переносу отпуска – по кнопке ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "vacation_steps")
async def vacation_steps_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(VacationFlow.steps)
    await callback.message.answer(
        "<b>1. НАПИСАТЬ ПИСЬМО</b>\n"
        "После того, как предупредил своего руководителя – пишешь письмо в OUTLOOK.\n"
        "<b>Кому:</b> Ирина Томских i.tomskih@nectarin.ru (если она отпуске, то Виолетте Казимировой v.kazimirova@nectarin.ru), своему руководителю.\n"
        "<b>Копия:</b> Отдел персонала hr@nectarin.ru\n"
        "<b>Тема:</b>\n"
        "Согласование переноса отпуска // УК // Фамилия\n"
        "Согласование переноса отпуска // ТП // Фамилия\n"
        "Согласование переноса отпуска // НТ // Фамилия\n"
        "Согласование переноса отпуска // ДМБ // Фамилия\n"
        "УК – ООО УК «Нектарин»\n"
        "ТП – ООО «Тринити Продакшн»\n"
        "НТ – ООО «Нектарин Технолоджис»\n"
        "ДМБ – ООО «Диджитал Медиа Баинг»\n\n"
        "<b>Текст письма:</b>\n"
        "Коллеги, добрый день! Прошу согласовать перенос даты отпуска с ___2026 по ____2026, на ____2026 – _____2026"
    )
    await asyncio.sleep(60)
    await callback.message.answer(
        "2. ЗАЙТИ В ПРИЛОЖЕНИЕ 1С: ЛИЧНЫЙ КАБИНЕТ СОТРУДНИКА\n\n"
        "Если не помнишь даты отпуска на 2026 – открой приложение 1С:Личный кабинет сотрудника.\n"
        "1. Нажми на 4 раздел снизу\n"
        "2. Листай его почти до конца, там будет «График отпусков»\n"
        "3. Посмотри на даты, которые там указаны и внеси в заявление"
    )
    await asyncio.sleep(10)
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation7"]))
    await callback.message.answer(
        "<b>Официальную должность</b> и всю информацию можешь найти <b>в 5 разделе</b> снизу. Вкладка «<b>Профиль</b>».\n"
        "А также твоя официальная должность указывается в расчетных листах."
    )
    await asyncio.sleep(20)
    await callback.message.answer(
        "3. НАЖАТЬ НА БЛОК «ДОКУМЕНТЫ»\n"
        "Блок «Документы» третий снизу. Нажимаем на него и видим документы, которые нам присылали на подписание."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation8"]))
    await callback.message.answer(
        "Вверху обрати внимание на кнопку «<b>Мои</b>». Нажми на неё. Ты перейдешь в раздел, где можно формировать заявления.\n"
        "После чего нажми на <b>плюсик</b> снизу"
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation9"]))
    await asyncio.sleep(20)
    await callback.message.answer(
        "<b>4. ВЫБРАТЬ ИЗ ПЕРЕЧНЯ НУЖНЫЙ ДОКУМЕНТ</b>\n\n"
        "После нажатия на плюсик попадёшь на большой перечень заявлений. Тебе необходимо выбрать «Заявление на перенос отпуска (в свободной форме)».\n"
        "Нажми на него."
    )
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation10"]))
    await callback.message.answer_photo(photo=URLInputFile(DIRECT_PHOTO_URLS["vacation11"]))
    await callback.message.answer(
        "А теперь тебе нужно вписать в поле «Комментарий» текст, который был в письме на согласование переноса отпуска.\n"
        "Прошу перенести часть моего ежегодного оплачиваемого отпуска, запланированного по графику отпусков в период с ______ по _______, на период с ______ по ________ по семейным обстоятельствам.\n\n"
        "После чего – нажми на желтую кнопку «Отправить на согласование»"
    )
    await asyncio.sleep(40)
    await callback.message.answer(
        "Как только ты проделал(а) все эти шаги и Ирина Томских подтвердила – даты твоего отпуска перенесутся. Больше ничего делать не нужно."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="Расчет отпускных", callback_data="vacation_calc")
    await callback.message.answer(
        "Чтобы узнать о расчете отпускных – нажми на кнопку ниже",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data == "vacation_calc")
async def vacation_calc_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(VacationFlow.calc)
    await send_vacation_calc_content(callback.message)


# ---------- Запуск бота ----------
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())