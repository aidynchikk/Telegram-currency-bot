import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv('token')
bot = telebot.TeleBot(token)
API_KEY = os.getenv('api_key')

user_data = {}
user_lang = {}

translations = {
    'ru': {
        'welcome': 'Добро пожаловать! Я помогу конвертировать валюты.',
        'enter_amount': 'Введите сумму:',
        'choose_currency': 'Выберите валюту:',
        'choose_target': 'Выберите валюту для перевода:',
        'error': 'Ошибка',
        'rate_base': 'Введите базовую валюту:',
        'rate_target': 'Введите целевую валюту:',
        'rate_result': 'Курс {base} → {target}: {rate}',
        'lang_set': 'Язык установлен: {lang}'
    },
    'en': {
        'welcome': 'Welcome! I will help you convert currencies.',
        'enter_amount': 'Enter the amount:',
        'choose_currency': 'Choose a currency:',
        'choose_target': 'Choose target currency:',
        'error': 'Error',
        'rate_base': 'Enter base currency:',
        'rate_target': 'Enter target currency:',
        'rate_result': 'Rate {base} → {target}: {rate}',
        'lang_set': 'Language set: {lang}'
    }
}

def get_supported_currencies():
    url = f"https://v6.exchangerate-api.com/v6/{API_KEY}/codes"
    response = requests.get(url)
    data = response.json()
    if response.status_code == 200:
        return [code[0] for code in data['supported_codes']]
    return ['USD', 'EUR', 'RUB', 'KZT']

currencies = get_supported_currencies()

def get_exchange_rate(base_currency, target_currency):
    url = f"https://v6.exchangerate-api.com/v6/{API_KEY}/latest/{base_currency}"
    response = requests.get(url)
    data = response.json()
    if response.status_code == 200:
        rates = data['conversion_rates']
        return rates.get(target_currency)
    return None

def t(chat_id, key, **kwargs):
    lang = user_lang.get(chat_id, 'ru')
    return translations[lang][key].format(**kwargs)

@bot.message_handler(commands=['start'])
def send_start(message):
    bot.reply_to(
        message,
        t(message.chat.id, 'welcome') + "\n\nЧтобы ознакомиться с возможностями конвертации, используйте команду /help"
    )

@bot.message_handler(commands=['help'])
def send_help(message):
    bot.reply_to(
        message,
        "Команды бота:\n"
        "/convert – конвертация валюты\n"
        "/rate – узнать курс между валютами\n"
        "/setlang – сменить язык интерфейса\n"
        "/help – показать справку"
    )

@bot.message_handler(commands=['setlang'])
def set_language(message):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True)
    markup.add('ru', 'en')
    bot.send_message(message.chat.id, "Выберите язык:", reply_markup=markup)
    bot.register_next_step_handler(message, save_language)

def save_language(message):
    lang = message.text.lower()
    if lang in translations:
        user_lang[message.chat.id] = lang
        bot.send_message(message.chat.id, t(message.chat.id, 'lang_set', lang=lang))

@bot.message_handler(commands=['convert'])
def start_convert(message):
    user_data[message.chat.id] = {}
    bot.send_message(message.chat.id, t(message.chat.id, 'enter_amount'))
    bot.register_next_step_handler(message, process_amount)

def process_amount(message):
    try:
        amount = float(message.text)
        user_data[message.chat.id]['amount'] = amount
        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True)
        for currency in currencies:
            markup.add(currency)
        bot.send_message(message.chat.id, t(message.chat.id, 'choose_currency'), reply_markup=markup)
        bot.register_next_step_handler(message, process_base_currency)
    except ValueError:
        bot.reply_to(message, t(message.chat.id, 'error'))

def process_base_currency(message):
    base_currency = message.text.upper()
    if base_currency in currencies:
        user_data[message.chat.id]['base_currency'] = base_currency
        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True)
        for currency in currencies:
            markup.add(currency)
        bot.send_message(message.chat.id, t(message.chat.id, 'choose_target'), reply_markup=markup)
        bot.register_next_step_handler(message, process_target_currency)

def process_target_currency(message):
    target_currency = message.text.upper()
    if target_currency in currencies:
        user_data[message.chat.id]['target_currency'] = target_currency
        amount = user_data[message.chat.id]['amount']
        base_currency = user_data[message.chat.id]['base_currency']
        exchange_rate = get_exchange_rate(base_currency, target_currency)
        if exchange_rate:
            converted_amount = amount * exchange_rate
            bot.send_message(message.chat.id, f'{amount} {base_currency} = {converted_amount:.2f} {target_currency}')
        else:
            bot.send_message(message.chat.id, t(message.chat.id, 'error'))
    else:
        bot.send_message(message.chat.id, t(message.chat.id, 'error'))

@bot.message_handler(commands=['rate'])
def get_rate_command(message):
    bot.send_message(message.chat.id, t(message.chat.id, 'rate_base'))
    bot.register_next_step_handler(message, process_rate_base)

def process_rate_base(message):
    base_currency = message.text.upper()
    user_data[message.chat.id] = {'base_currency': base_currency}
    bot.send_message(message.chat.id, t(message.chat.id, 'rate_target'))
    bot.register_next_step_handler(message, process_rate_target)

def process_rate_target(message):
    target_currency = message.text.upper()
    base_currency = user_data[message.chat.id]['base_currency']
    rate = get_exchange_rate(base_currency, target_currency)
    if rate:
        bot.send_message(message.chat.id, t(message.chat.id, 'rate_result', base=base_currency, target=target_currency, rate=rate))
    else:
        bot.send_message(message.chat.id, t(message.chat.id, 'error'))

@bot.message_handler(func=lambda message: True)
def echo_all(message):
    bot.reply_to(message, t(message.chat.id, 'error'))

if __name__ == '__main__':
    bot.polling()
