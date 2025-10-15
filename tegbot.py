import telebot
from telebot import types
import datetime
import matplotlib.pyplot as plt
import io
from collections import defaultdict

bot = telebot.TeleBot('7558299544:AAGaEUddqBxwPo8T6JTMt-1BnnEH3adja4k')

# Хранение данных пользователей
user_data = {}
user_dates = defaultdict(list)  # Для хранения дат каждого пользователя


class UserData:
    def __init__(self):
        self.records = {}  # {date: {'income': [], 'expense': []}}
        self.current_date = None  # Текущая выбранная дата
        self.waiting_for = None  # Что ожидаем от пользователя (None, 'income', 'expense')


# Установка команд бота с подсказками
bot.set_my_commands([
    telebot.types.BotCommand("/start", "Главное меню"),
    telebot.types.BotCommand("/help", "Помощь и список команд"),
    telebot.types.BotCommand("/info", "Информация о боте"),
    telebot.types.BotCommand("/report", "Сформировать отчет")
])


@bot.message_handler(commands=['start'])
def start(message):
    if message.chat.id not in user_data:
        user_data[message.chat.id] = UserData()

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton('Выбрать дату')
    btn2 = types.KeyboardButton('Отчет')
    markup.add(btn1, btn2)

    bot.send_message(message.chat.id, 'Главное меню. Выберите действие:', reply_markup=markup)


@bot.message_handler(commands=['help'])
def help(message):
    help_text = """
<b>Доступные команды:</b>
/start - главное меню
/help - список команд
/info - информация о боте
/report - сформировать отчет

<b>Основные функции:</b>
- Добавление доходов и расходов по датам
- Просмотр отчетов за месяц
"""
    bot.send_message(message.chat.id, help_text, parse_mode='html')


@bot.message_handler(commands=['info'])
def info(message):
    bot.send_message(message.chat.id, 'Это бот для учета личных финансов. Он помогает отслеживать доходы и расходы.')


@bot.message_handler(commands=['report'])
def report_command(message):
    show_report(message)


@bot.message_handler(func=lambda message: message.text.lower() in ['привет', 'здравствуй', 'hi', 'hello'])
def hello(message):
    bot.send_message(message.chat.id, f'Привет, {message.from_user.first_name}! Нажми /start для начала работы.')


@bot.message_handler(func=lambda message: message.text == 'Выбрать дату')
def ask_for_date(message):
    chat_id = message.chat.id

    # Инициализация данных пользователя, если их нет
    if chat_id not in user_data:
        user_data[chat_id] = UserData()

    if user_dates.get(chat_id, []):
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        for date in user_dates[chat_id][-5:]:  # Показываем последние 5 дат
            markup.add(types.KeyboardButton(date))
        markup.add(types.KeyboardButton('Ввести новую дату'))
        markup.add(types.KeyboardButton('Вернуться'))

        bot.send_message(chat_id, "Выберите дату из истории или введите новую:", reply_markup=markup)
    else:
        bot.send_message(chat_id, "Введите дату в формате ДД.ММ.ГГГГ (например, 01.01.2023):")

    user_data[chat_id].waiting_for = "select_date"


@bot.message_handler(func=lambda message: user_data.get(message.chat.id, UserData()).waiting_for == "select_date")
def select_date(message):
    chat_id = message.chat.id
    # Инициализация данных пользователя, если их нет
    if chat_id not in user_data:
        user_data[chat_id] = UserData()

    # Если нажали "Вернуться" - возвращаем в главное меню
    if message.text == 'Вернуться':
        back_to_main(message)
        return

    if message.text == 'Ввести новую дату':
        bot.send_message(chat_id, "Введите дату в формате ДД.ММ.ГГГГ (например, 01.01.2023):")
        return

    try:
        date = datetime.datetime.strptime(message.text, "%d.%m.%Y").date()
        date_str = date.strftime("%Y-%m-%d")
        user_data[chat_id].current_date = date_str

        # Добавляем дату в историю (если ее там нет)
        formatted_date = date.strftime("%d.%m.%Y")
        if formatted_date not in user_dates[chat_id]:
            user_dates[chat_id].append(formatted_date)

        # Создаем меню для работы с выбранной датой
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        btn1 = types.KeyboardButton('Добавить доход')
        btn2 = types.KeyboardButton('Добавить расход')
        btn3 = types.KeyboardButton('Показать записи')
        btn4 = types.KeyboardButton('Вернуться')
        markup.add(btn1, btn2, btn3, btn4)

        bot.send_message(chat_id, f"Выбрана дата: {formatted_date}. Что хотите сделать?",
                         reply_markup=markup)
        user_data[chat_id].waiting_for = None
    except ValueError:
        bot.send_message(chat_id, "Неверный формат даты. Попробуйте еще раз в формате ДД.ММ.ГГГГ:")


@bot.message_handler(func=lambda message: message.text == 'История дат')
def show_date_history(message):
    chat_id = message.chat.id
    dates = user_dates.get(chat_id, [])

    if not dates:
        bot.send_message(chat_id, "У вас пока нет истории дат.")
        return

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for date in dates[-5:]:  # Показываем последние 5 дат
        markup.add(types.KeyboardButton(date))
    markup.add(types.KeyboardButton('Вернуться'))

    bot.send_message(chat_id, "Ваши последние даты:", reply_markup=markup)
    user_data[chat_id].waiting_for = "select_date"


@bot.message_handler(func=lambda message: message.text == 'Добавить доход' and user_data.get(message.chat.id,
                                                                                             UserData()).current_date is not None)
def ask_for_income(message):
    chat_id = message.chat.id
    user_data[chat_id].waiting_for = "income"
    bot.send_message(chat_id, "Введите сумму дохода:")


@bot.message_handler(func=lambda message: message.text == 'Добавить расход' and user_data.get(message.chat.id,
                                                                                              UserData()).current_date is not None)
def ask_for_expense(message):
    chat_id = message.chat.id
    user_data[chat_id].waiting_for = "expense"
    bot.send_message(chat_id, "Введите сумму расхода:")


@bot.message_handler(
    func=lambda message: user_data.get(message.chat.id, UserData()).waiting_for in ['income', 'expense'])
def process_amount(message):
    chat_id = message.chat.id
    user = user_data[chat_id]

    try:
        amount = float(message.text)
        if amount <= 0:
            raise ValueError("Сумма должна быть положительной")

        date_str = user.current_date
        record_type = user.waiting_for  # 'income' или 'expense'

        if date_str not in user.records:
            user.records[date_str] = {'income': [], 'expense': []}

        user.records[date_str][record_type].append(amount)
        user.waiting_for = None

        # Показываем обновленные данные
        show_date_records(chat_id, date_str)
    except ValueError:
        bot.send_message(chat_id, "Неверная сумма. Введите положительное число:")


@bot.message_handler(func=lambda message: message.text == 'Показать записи' and user_data.get(message.chat.id,
                                                                                              UserData()).current_date is not None)
def show_records(message):
    chat_id = message.chat.id
    date_str = user_data[chat_id].current_date
    show_date_records(chat_id, date_str)


def show_date_records(chat_id, date_str):
    user = user_data[chat_id]
    date = datetime.datetime.strptime(date_str, "%Y-%m-%d").strftime("%d.%m.%Y")
    records = user.records.get(date_str, {'income': [], 'expense': []})

    total_income = sum(records.get('income', []))
    total_expense = sum(records.get('expense', []))

    response = f"<b>Записи за {date}:</b>\n"
    response += f"Доходы: {total_income} руб. (кол-во:) {len(records.get('income', []))}\n"
    response += f"Расходы: {total_expense} руб. (кол-во:) {len(records.get('expense', []))}\n"
    response += f"Баланс: {total_income - total_expense} руб.\n"

    bot.send_message(chat_id, response, parse_mode='html')


@bot.message_handler(func=lambda message: message.text == 'Вернуться')
def back_to_main(message):
    start(message)


@bot.message_handler(func=lambda message: message.text == 'Отчет')
def show_report(message):
    if message.chat.id not in user_data or not user_data[message.chat.id].records:
        bot.send_message(message.chat.id, "У вас пока нет записей.")
        return

    # Собираем данные для графика и общей статистики
    dates = []
    incomes = []
    expenses = []

    total_income_all = 0
    total_expense_all = 0

    for date_str, records in user_data[message.chat.id].records.items():
        date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        dates.append(date)

        total_income = sum(records.get('income', []))
        total_expense = sum(records.get('expense', []))

        incomes.append(total_income)
        expenses.append(total_expense)

        total_income_all += total_income
        total_expense_all += total_expense

    # Сортируем по дате
    sorted_data = sorted(zip(dates, incomes, expenses), key=lambda x: x[0])
    dates, incomes, expenses = zip(*sorted_data)

    # Создаем график
    plt.figure(figsize=(10, 5))
    plt.plot(dates, incomes, label='Доходы', marker='o', color='g')
    plt.plot(dates, expenses, label='Расходы', marker='o', color='r')
    plt.title('Доходы и расходы по дням')
    plt.xlabel('Дата')
    plt.ylabel('Сумма')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    # Сохраняем график в буфер
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)

    # Отправляем график
    bot.send_photo(message.chat.id, buf)
    plt.close()

    # Отправляем текстовый отчет
    report = "<b>Отчет по вашим финансам:</b>\n\n"
    report += "<b>Общая статистика:</b>\n"
    report += f"Общие доходы: {total_income_all} руб.\n"
    report += f"Общие расходы: {total_expense_all} руб.\n"
    report += f"Общий баланс: {total_income_all - total_expense_all} руб.\n\n"

    report += "<b>Подробная статистика по дням:</b>\n"
    for date_str, records in sorted(user_data[message.chat.id].records.items()):
        date = datetime.datetime.strptime(date_str, "%Y-%m-%d").strftime("%d.%m.%Y")
        total_income = sum(records.get('income', []))
        total_expense = sum(records.get('expense', []))

        report += f"\n<b>{date}</b>\n"
        report += f"Доходы: {total_income} руб.\n"
        report += f"Расходы: {total_expense} руб.\n"
        report += f"Баланс: {total_income - total_expense} руб.\n"

    bot.send_message(message.chat.id, report, parse_mode='html')


if __name__ == '__main__':
    print("Бот запущен...")
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"Ошибка: {e}")
