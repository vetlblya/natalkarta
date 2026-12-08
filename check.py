import html
import os
import re
import sys
import time
import urllib.parse
import urllib.request

URL = "https://mediumquality.ru/natalnayakarta"
STATE_FILE = "state/last_date.txt"
#INITIAL = "8 НОЯБРЯ"
INITIAL = "1 zydfhz"
REPEATS = int(os.getenv("REPEATS", "14"))
INTERVAL = 20

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def fetch():
    req = urllib.request.Request(
        URL,
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"},
    )
    last_err = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last_err = e
            time.sleep(5)
    raise last_err


def extract_date(page):
    page = re.sub(r"(?is)<(script|style).*?</\1>", " ", page)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|h\d|li)>", "\n", page)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text).replace("\xa0", " ")
    m = re.search(r"СЪ[ЁЕ]МКИ\s+НОВЫХ\s+ВЫПУСКОВ\s*[:\-–]?\s*([^\n]+)", text, re.I)
    if not m:
        return "БЛОК НЕ НАЙДЕН"
    return re.sub(r"\s+", " ", m.group(1)).strip().upper()[:80]


def send(msg):
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": msg}).encode()
    urllib.request.urlopen(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage", data=data, timeout=30
    )


def read_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return INITIAL


def write_state(value):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write(value + "\n")


def main():
    try:
        current = extract_date(fetch())
    except Exception as e:
        print(f"Ошибка загрузки страницы: {e}")
        sys.exit(1)  # уведомление о смене не шлём, GitHub пришлёт письмо о падении

    previous = read_state()
    print(f"Было: {previous!r}, сейчас: {current!r}")

    if current == previous:
        return

    for i in range(REPEATS):
        try:
            send(f"⚠️ Дата съёмок изменилась!\nБыло: {previous}\nСтало: {current}\n{URL}\n({i + 1}/{REPEATS})")
        except Exception as e:
            print(f"Не удалось отправить: {e}")
        if i < REPEATS - 1:
            time.sleep(INTERVAL)

    write_state(current)


if __name__ == "__main__":
    main()
