import spacy
import random
import requests
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS

# Завантажуємо навчену модель
nlp = spacy.load("output/model-last")

# Ваш ключ API від OpenWeatherMap
WEATHER_API_KEY = "20568c9ea010ff66e6715632fbd974ef"

# Глобальна змінна для збереження останнього згаданого міста
last_known_city = None

# Словник для перетворення відмінків на називний
city_declensions = {
    "одесі": "Одеса",
    "києві": "Київ",
    "снігурівці": "Снігурівка",
    "херсоні": "Херсон",
    "миколаєві": "Миколаїв",
    "львові": "Львів",
    "харкові": "Харків",
    "дніпрі": "Дніпро",
    "запоріжжі": "Запоріжжя",
    "чернігові": "Чернігів",
    "черкасах": "Черкаси",
    "сумах": "Суми",
    "житомирі": "Житомир",
    "полтаві": "Полтава",
    "винниці": "Вінниця",
    "хмельницькому": "Хмельницький",
    "тернополі": "Тернопіль",
    "луцьку": "Луцьк",
    "івано-франківську": "Івано-Франківськ",
    "кропивницькому": "Кропивницький",
    "бердянську": "Бердянськ",
    "мелітополі": "Мелітополь",
    "борисполі": "Бориспіль",
    "кременчуці": "Кременчук",
    "кам'янці-подільському": "Кам'янець-Подільський",
    "славуті": "Славута",
    "нетішині": "Нетішин",
    "броварах": "Бровари",
    "ірпені": "Ірпінь",
}

# Відповіді чатбота для кожного наміру
responses = {
    "greeting": ["Привіт! Я чат-бот для прогнозу погоди. Чим можу допомогти?",
                 "Вітаю! Радий вас бачити.",
                 "Здрастуйте!"],
    "farewell": ["Бувай! Гарного дня!",
                 "До побачення!",
                 "Радий був допомогти."],
    "thanks": ["Будь ласка! Завжди радий допомогти!",
               "Нема за що!",
               "Завжди радий допомогти."],
    "joke_request": ["Чому програмісти плутають Хелловін і Різдво? Тому що 31 Oct = 25 Dec.",
                     "Якщо життя підкидає лимони — роби лимонад. Якщо підкидає баги — ставай тестувальником.",
                     "Що каже Java-програміст на побаченні? 'Може, перейдемо в приватний клас?'",
                     "Я хотів розповісти тобі жарт про UDP... але не знаю, чи ти його отримаєш.",
                     "Програміст — це людина, яка виправляє помилки, яких ще не було, способами, які ніхто не розуміє.",
                     "Мій улюблений спорт — кешування. Бо я завжди зберігаю сили!",
                     "Чому скелет не пішов на вечірку? Бо в нього не було тіла!",
                     "Дві батарейки зустрілись. Одна каже: 'Ти мені заряд дала!'",
                     "Google не знає всього. Наприклад, де лежить другий носок.",
                     "Як називається котик-хакер? МяуSQL-інжектор."],
    "support_request": ["Ти не одна. Я тут, поруч.",
                        "Все буде добре, навіть якщо зараз важко.",
                        "Я вірю в тебе. Ти сильна."],
}

def parse_date_query(text, today):
    """
    Парсить текстовий запит і повертає об'єкт datetime для потрібної дати.
    Приймає поточну дату як аргумент.
    """
    text = text.lower()
    
    if "завтра" in text:
        return today + timedelta(days=1)
    elif "післязавтра" in text:
        return today + timedelta(days=2)
    return None

def get_current_weather(city_name):
    """Отримує поточну погоду для міста."""
    city_for_api = city_declensions.get(city_name.lower(), city_name)
    base_url = "http://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city_for_api,
        "appid": WEATHER_API_KEY,
        "units": "metric",
        "lang": "uk"
    }
    
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data["cod"] == 200:
            main_info = data["main"]
            weather_info = data["weather"][0]
            
            temperature = main_info["temp"]
            feels_like = main_info["feels_like"]
            description = weather_info["description"]
            humidity = main_info["humidity"]
            sea_level = main_info.get("sea_level", "даних немає")
            
            if "wind" in data and "speed" in data["wind"]:
                wind_speed = data["wind"]["speed"]
            else:
                wind_speed = "даних немає"

            return (f"Зараз у місті {city_for_api.capitalize()} {description}. "
                    f"Температура повітря: {temperature}°C, відчувається як {feels_like}°C. "
                    f"Вологість: {humidity}%. "
                    f"Тиск на рівні моря: {sea_level} гПа. "
                    f"Швидкість вітру: {wind_speed} м/с.")
        else:
            return f"Не вдалося отримати прогноз для міста {city_for_api}."
    except requests.exceptions.RequestException as e:
        print(f"Помилка при запиті до API погоди: {e}")
        return "Вибачте, сталася помилка при отриманні прогнозу погоди."

def get_forecast_weather(city_name, target_date, today):
    """Отримує прогноз погоди для міста на вказану дату.
    Приймає поточну дату як аргумент для коректного порівняння."""
    city_for_api = city_declensions.get(city_name.lower(), city_name)
    base_url = "http://api.openweathermap.org/data/2.5/forecast"
    params = {
        "q": city_for_api,
        "appid": WEATHER_API_KEY,
        "units": "metric",
        "lang": "uk"
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()

        if data["cod"] == "200":
            forecast_for_target_day = None
            for forecast in data["list"]:
                forecast_date = datetime.fromtimestamp(forecast["dt"]).date()
                if forecast_date == target_date:
                    if datetime.fromtimestamp(forecast["dt"]).hour >= 12:
                        forecast_for_target_day = forecast
                        break
            
            if forecast_for_target_day:
                main_info = forecast_for_target_day["main"]
                weather_info = forecast_for_target_day["weather"][0]
                
                temperature = main_info["temp"]
                feels_like = main_info["feels_like"]
                description = weather_info["description"]

                # Форматуємо дату для відповіді, використовуючи один і той же об'єкт "today"
                if target_date == today + timedelta(days=1):
                    day_name = "Завтра"
                elif target_date == today + timedelta(days=2):
                    day_name = "Післязавтра"
                else:
                    day_name = "В цей день"
                
                return (f"{day_name} у місті {city_for_api.capitalize()} очікується {description}. "
                        f"Температура повітря: {temperature}°C, відчуватиметься як {feels_like}°C.")
            else:
                return f"Прогноз для міста {city_for_api} на цю дату ще не доступний."
        else:
            return f"Не вдалося отримати прогноз для міста {city_for_api}."
    except requests.exceptions.RequestException as e:
        print(f"Помилка при запиті до API погоди: {e}")
        return "Вибачте, сталася помилка при отриманні прогнозу погоди."
    
def get_response(text):
    global last_known_city

    today = datetime.now().date()
    doc = nlp(text)
    intent = max(doc.cats, key=doc.cats.get)
    score = doc.cats[intent]
    
    print(f"Розпізнаний намір: {intent} (оцінка: {score:.2f})")
    
    if score < 0.6 and "погода" not in text.lower():
        return "Вибачте, я не дуже зрозумів ваше запитання. Спробуйте сформулювати його по-іншому."

    entities = {ent.label_: ent.text for ent in doc.ents}
    print(f"Розпізнані сутності: {entities}")

    if intent == "weather_query":
        city = entities.get("CITY")
        
        if city:
            last_known_city = city
        
        if not city and last_known_city:
            city = last_known_city

        if not city:
            return "Будь ласка, вкажіть місто для прогнозу погоди."
        
        text_lower = text.lower()
        if "післязавтра" in text_lower:
            target_date = today + timedelta(days=2)
            day_name = "Післязавтра"
        elif "завтра" in text_lower:
            target_date = today + timedelta(days=1)
            day_name = "Завтра"
        elif "сьогодні" in text_lower or "зараз" in text_lower:
            target_date = None
            day_name = "Сьогодні"
        else:
            target_date = None
            day_name = "Сьогодні"
        
        print(f"Визначена дата: {day_name}")
        
        if target_date:
            return get_forecast_weather(city, target_date, today)
        else:
            return get_current_weather(city)

    elif intent in responses:
        return random.choice(responses[intent])
    
    else:
        return "Вибачте, я не знаю, як відповісти на це запитання."

# Запускаємо цикл
# if __name__ == "__main__":
#     print("Бот запущено. Для виходу напишіть 'вихід'.")
#     while True:
#         user_input = input("Ви: ")
#         if user_input.lower() in ["вихід", "стоп", "exit"]:
#             break
#         response = get_response(user_input)
#         print(f"Бот: {response}")

# --- API ЧАСТИНА ---
# Створюємо Flask додаток
app = Flask(__name__)
CORS(app)  # Дозволяємо запити з будь-якого домену

# Визначаємо ендпоінт для спілкування з ботом
@app.route('/ask', methods=['POST'])
def ask_bot():
    try:
        user_input = request.json.get('text')
        if not user_input:
            return jsonify({'error': 'No text provided'}), 400
        
        response = get_response(user_input)
        return jsonify({'response': response})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # В режимі розробки:
    # app.run(debug=True)
    # Для продакшену ви будете використовувати Gunicorn, як описано в кроці 3.
    print("Запускаємо API сервер...")
    # Для тестування можна запускати так:
    app.run(debug=True, port=5000)

