import os
import sys
import time
import random
import string
import re
import asyncio
import urllib.parse
from typing import Dict, Optional, List, Any

try:
    import phonenumbers
    from phonenumbers import geocoder, carrier, timezone, number_type, PhoneNumberType, NumberParseException
    from rich.console import Console
    from rich.table import Table
    from rich.padding import Padding
    from rich.text import Text
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from telethon import TelegramClient, events
    from telethon.tl.functions.messages import SendMediaRequest
    from telethon.tl.types import InputMediaContact, Message
    from telethon.errors import FloodWaitError, SessionPasswordNeededError
except ImportError as e:
    print(f"Missing dependency: {e.name}. Please install it using pip.")
    sys.exit(1)

import pathlib

class Config:
    # Основная директория для сохранения результатов
    SAVE_DIR = pathlib.Path.home() / "osint_results"
    
    # Facebook Bot
    FACEBOOK = {
        "SESSION_DIR": SAVE_DIR / "facebook_sessions",
        "SESSION_NAME": "default_session",
        "API_ID": 0,  # Впиши свой Facebook API ID
        "API_HASH": "",
        "BOT_USERNAME": "@getfb_bot"
    }
    
    # GetContact Bot
    GETCONTACT = {
        "SESSIONS_DIR": SAVE_DIR / "getcontact_sessions",
        "SESSION_FILES": ["session1", "session2", "session3", "session4"],
        "API_ID": 0,  # Впиши сюда GetContact API ID
        "API_HASH": "",
        "BOT_USERNAME": "only_good_contacts_bot"
    }
    
    # UniversalSearch Bot
    UNIVERSAL = {
        "API_ID": 0,  # UniversalSearch API ID
        "API_HASH": "",
        "SESSION_FILE": SAVE_DIR / "universal" / "universal.session",
        "BOT_USERNAME": "UniversalSearchOfBot",
        "IGNORED_PHRASES": [
            "Не нашлось в", "CALLFILTER", "MYSMSBOX", "SPRAVKARU", "OKRU", "FOTOSTRANA",
            "/hide", "HowToFind bot", "Открой каталог"
        ],
        "SECTION_KEYWORDS": [
            "Детали", "Microsoft", "Яндекс", "Боты", "Профили", "Одноклассники", "Отзывы"
        ]
    }
    
    # VectorInfo Bot
    VECTOR_INFO = {
        "API_ID": 0,  # VectorInfo API ID
        "API_HASH": "",
        "SESSIONS_DIR": SAVE_DIR / "vectorinfo_sessions",
        "SESSION_FILES": ["session1", "session2", "session3", "session4"],
        "BOT_USERNAME": "VectorInfoBot",
        "DOWNLOAD_DIR": SAVE_DIR / "vectorinfo_downloads",
        "TIMEOUT": 10
    }

class Utils:
    console = Console()

    @staticmethod
    def clear_screen():
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def generate_random_filename() -> str:
        letters = string.ascii_lowercase
        random_name = ''.join(random.choice(letters) for _ in range(10))
        return random_name + ".txt"

    @staticmethod
    def save_to_txt(content: str):
        if not os.path.exists(Config.SAVE_PATH):
            os.makedirs(Config.SAVE_PATH)
        filename = Utils.generate_random_filename()
        full_path = os.path.join(Config.SAVE_PATH, filename)
        plain_text = re.sub(r'\[\/?[\w\s#]+\]', '', content)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(plain_text)
        Utils.console.print(Padding(f"[bold #FF3333]Ответ сохранён в файл:[/bold #FF3333] {full_path}", (0, 0, 0, 8)))
        Utils.console.print()

    @staticmethod
    def print_header(title: str):
        Utils.console.print()
        Utils.console.print("=" * 150)
        Utils.console.print(Text(title.center(150), style="bold black on white"))
        Utils.console.print("=" * 150)
        Utils.console.print()

    @staticmethod
    def get_phone_input() -> str:
        Utils.console.print()
        print("        Введите номер телефона в международном формате: ", end="")
        return input().strip()

    @staticmethod
    def validate_phone(phone: str) -> bool:
        if not re.fullmatch(r"\+\d{6,15}", phone):
            Utils.console.print()
            Utils.console.print(Padding("[bold #FF3333]Ошибка:[/bold #FF3333] Введите корректный номер в международном формате!", (0, 0, 0, 8)))
            Utils.console.print()
            return False
        return True

class OsintTools:
    @staticmethod
    def basic_info(save: bool = False):
        phone_number = Utils.get_phone_input()
        if not Utils.validate_phone(phone_number):
            return

        try:
            number_obj = phonenumbers.parse(phone_number)
            if not phonenumbers.is_possible_number(number_obj):
                info_text = "[Ошибка] Номер невозможен (не соответствует формату страны)."
            elif not phonenumbers.is_valid_number(number_obj):
                info_text = "[Ошибка] Номер недействителен (не существует в реальности)."
            else:
                number_type_map = {
                    PhoneNumberType.FIXED_LINE: "Стационарный",
                    PhoneNumberType.MOBILE: "Мобильный",
                    PhoneNumberType.PAGER: "Пейджер",
                    PhoneNumberType.PREMIUM_RATE: "Премиум",
                    PhoneNumberType.TOLL_FREE: "Бесплатный",
                    PhoneNumberType.SHARED_COST: "Общий расход",
                    PhoneNumberType.VOIP: "VoIP",
                    PhoneNumberType.UNKNOWN: "Неизвестный"
                }
                info = {
                    "Введённый номер": phone_number,
                    "Номер валиден": "Да",
                    "Страна": geocoder.region_code_for_number(number_obj) or "-",
                    "Регион": geocoder.description_for_number(number_obj, "ru") or "-",
                    "Оператор связи": carrier.name_for_number(number_obj, "ru") or "-",
                    "Часовой пояс": ", ".join(timezone.time_zones_for_number(number_obj)) or "-",
                    "Тип номера": number_type_map.get(number_type(number_obj), "Неизвестный тип"),
                    "Формат (международный)": phonenumbers.format_number(number_obj, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
                    "Формат (национальный)": phonenumbers.format_number(number_obj, phonenumbers.PhoneNumberFormat.NATIONAL)
                }
                info_lines = "\n".join(f"        {k}: {v}" for k, v in info.items())
                info_text = (
                    "=" * 150 + "\n"
                    + "БАЗОВАЯ ИНФОРМАЦИЯ".center(150) + "\n"
                    + "=" * 150 + "\n\n"
                    + info_lines + "\n\n"
                    + "=" * 150
                )

        except NumberParseException:
            info_text = "[Ошибка] Неверный формат номера."

        Utils.print_header("БАЗОВАЯ ИНФОРМАЦИЯ")
        if "info_lines" in locals():
            for line in info_lines.split("\n"):
                Utils.console.print(Padding(Text(line, style="default"), (0, 8)))
        else:
             Utils.console.print(Padding(Text(info_text, style="default"), (0, 8)))

        Utils.console.print()
        Utils.console.print("=" * 150)
        Utils.console.print()

        if save:
            Utils.save_to_txt(info_text)

    @staticmethod
    def messenger_links(save: bool = False):
        phone_number = Utils.get_phone_input()
        phone = re.sub(r'[^\d+]', '', phone_number)
        phone_clean = phone.lstrip('+')
        links = {
            'Telegram': f'https://t.me/+{phone_clean}',
            'WhatsApp': f'https://wa.me/{phone_clean}',
            'Viber': f'viber://chat?number={phone_clean} (работает только если установлено приложение)',
        }
        
        Utils.print_header("ССЫЛКИ НА МЕССЕНДЖЕРЫ")
        messenger_lines = "\n".join(f"        {name}: {link}" for name, link in links.items())
        
        for line in messenger_lines.split("\n"):
            Utils.console.print(Padding(Text(line, style="default"), (0, 8)))

        Utils.console.print()
        Utils.console.print("=" * 150)
        Utils.console.print()

        if save:
            bordered_info = (
                "=" * 150 + "\n"
                + "ССЫЛКИ НА МЕССЕНДЖЕРЫ".center(150) + "\n"
                + "=" * 150 + "\n\n"
                + messenger_lines + "\n\n"
                + "=" * 150
            )
            Utils.save_to_txt(bordered_info)

    @staticmethod
    def reset_instagram(save: bool = False):
        phone_number = Utils.get_phone_input()
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--log-level=3")
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        
        result = ""
        browser = None
        try:
            browser = webdriver.Chrome(options=options)
            browser.get('https://www.instagram.com/accounts/password/reset/')
            elem = WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.NAME, "cppEmailOrUsername"))
            )
            elem.send_keys(phone_number + Keys.RETURN)
            time.sleep(5)
            
            if browser.current_url != "https://www.instagram.com/accounts/password/reset/":
                result = "[Instagram] [+] Успешно! Аккаунт найден!"
            else:
                try:
                    browser.find_element(By.CLASS_NAME, "_abmp")
                    result = "[Instagram] [!] Аккаунт не найден!"
                except:
                    result = "[Instagram] [!] Аккаунт не найден!"
        except Exception:
            result = "[Instagram] [!] Ошибка при работе с сайтом!"
        finally:
            if browser:
                try:
                    browser.quit()
                except:
                    pass

        Utils.print_header("СБРОС ПАРОЛЯ INSTAGRAM")
        Utils.console.print(Padding(Text(f"        {result}", style="default"), (0, 8)))
        Utils.console.print()
        Utils.console.print("=" * 150)
        Utils.console.print()

        if save:
            bordered_info = (
                "=" * 150 + "\n"
                + "СБРОС ПАРОЛЯ INSTAGRAM".center(150) + "\n"
                + "=" * 150 + "\n\n"
                + f"        {result}\n\n"
                + "=" * 150
            )
            Utils.save_to_txt(bordered_info)

    @staticmethod
    def reset_vk(save: bool = False):
        phone_number = Utils.get_phone_input()
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--log-level=3")
        options.add_experimental_option('excludeSwitches', ['enable-logging'])

        result = ""
        browser = None
        try:
            browser = webdriver.Chrome(options=options)
            browser.get('https://id.vk.com/restore/#/resetPassword')
            elem = WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.NAME, "login"))
            )
            elem.send_keys(phone_number + Keys.RETURN)
            time.sleep(5)

            try:
                WebDriverWait(browser, 5).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "vkuiModalPage__in"))
                )
                result = "[VK] [+] Успешно! Аккаунт найден!"
            except:
                result = "[VK] [!] Аккаунт не найден!"
        except Exception:
            result = "[VK] [!] Произошла какая-то ошибка!"
        finally:
            if browser:
                try:
                    browser.quit()
                except:
                    pass

        Utils.print_header("СБРОС ПАРОЛЯ ВКОНТАКТЕ")
        Utils.console.print(Padding(f"        {result}", (0, 8)))
        Utils.console.print()
        Utils.console.print("=" * 150)
        Utils.console.print()

        if save:
            bordered_info = (
                "=" * 150 + "\n"
                + "СБРОС ПАРОЛЯ ВКОНТАКТЕ".center(150) + "\n"
                + "=" * 150 + "\n\n"
                + f"        {result}\n\n"
                + "=" * 150
            )
            Utils.save_to_txt(bordered_info)

    @staticmethod
    def facebook_search(save: bool = False):
        phone = Utils.get_phone_input()
        if not Utils.validate_phone(phone):
            return

        async def run():
            name = "."
            collected_text = ""
            async with TelegramClient(Config.FACEBOOK_SESSION_NAME, Config.FACEBOOK_API_ID, Config.FACEBOOK_API_HASH) as client:
                bot = await client.get_entity(Config.FACEBOOK_BOT_USERNAME)
                vcard = f"BEGIN:VCARD\nVERSION:3.0\nFN:{name}\nTEL;TYPE=CELL;TYPE=PREF:{phone}\nEND:VCARD"
                contact = InputMediaContact(phone_number=phone, first_name=name, last_name='', vcard=vcard)

                try:
                    await client(SendMediaRequest(peer=bot, media=contact, message=''))
                except:
                    Utils.console.print()
                    Utils.console.print(Padding("[bold #FF3333]Ошибка:[/bold #FF3333] Введите корректный номер!", (0, 0, 0, 8)))
                    Utils.console.print()
                    return

                @client.on(events.NewMessage(from_users=bot))
                async def handler(event):
                    nonlocal collected_text
                    text = event.message.message
                    if "Номер должен быть в международном формате! --> /info" in text:
                        collected_text = "Ошибка: Неверный формат номера!"
                        await client.disconnect()
                        return
                    if "Not Found" in text:
                        collected_text = "Ничего не найдено :("
                        await client.disconnect()
                        return

                    phone_match = re.search(r'phone:\s*(\+?\d+)', text)
                    name_match = re.search(r'name:\s*(.+)', text)
                    fbid_match = re.search(r'fbid:\s*(https?://[^\s]+)', text)

                    if not fbid_match:
                        collected_text = "Ничего не найдено :("
                    else:
                        parsed = {
                            'phone': phone_match.group(1) if phone_match else None,
                            'name': name_match.group(1) if name_match else None,
                            'fbid': fbid_match.group(1) if fbid_match else None
                        }
                        lines = [f"        {k}: {v}" for k, v in parsed.items() if v]
                        collected_text = "\n".join(lines)
                    await client.disconnect()

                await client.run_until_disconnected()
                
                Utils.print_header("ПРОВЕРКА В СОЦ.СЕТИ FACEBOOK")
                Utils.console.print(Padding(Text(collected_text, style="default"), (0, 8)))
                Utils.console.print()
                Utils.console.print("=" * 150)
                Utils.console.print()

                if save:
                    bordered_info = (
                        "=" * 150 + "\n"
                        + "ПРОВЕРКА В СОЦ.СЕТИ FACEBOOK".center(150) + "\n"
                        + "=" * 150 + "\n\n"
                        + f"{collected_text}\n\n"
                        + "=" * 150
                    )
                    Utils.save_to_txt(bordered_info)

        asyncio.run(run())

    @staticmethod
    def getcontact_search(save: bool = False):
        phone_number = Utils.get_phone_input()
        
        async def try_session(session_name, phone):
            session_file = os.path.join(Config.GETCONTACT_SESSIONS_FOLDER, session_name + ".session")
            client = None
            try:
                client = TelegramClient(session_file, Config.GETCONTACT_API_ID, Config.GETCONTACT_API_HASH)
                await client.start()
                bot = await client.get_entity(Config.GETCONTACT_BOT_USERNAME)
                messages_before = await client.get_messages(bot, limit=10)
                before_ids = [msg.id for msg in messages_before]
                await client.send_message(bot, phone)
                await asyncio.sleep(7)
                messages_after = await client.get_messages(bot, limit=10)
                new_msgs = [msg for msg in messages_after if msg.id not in before_ids]

                if not new_msgs:
                    return False, ""

                social_block = None
                result_block = None

                for msg in new_msgs:
                    if not msg.text: continue
                    text = msg.text.strip()
                    if text.startswith('✏ Requests left') or text.startswith('🔍 Search for information'): continue
                    if '⛔' in text and 'no requests left' in text: return False, ""
                    if text.startswith('E-con Profile Image'):
                        lines = text.splitlines()
                        for line in lines:
                            if line.startswith("http"):
                                social_block = line.strip()
                                break
                        continue
                    if text.startswith('⭐ Results on'):
                        text = text.replace('⭐ Results on', 'Результаты по')
                        result_block = text
                        continue

                output = ""
                if result_block:
                    output += "=" * 150 + "\n" + "GETCONTACT".center(150) + "\n" + "=" * 150 + "\n\n"
                    if social_block:
                        output += "        Социальные сеты:\n\n" + f"        {social_block}\n\n"
                    if result_block:
                        first_line, *other_lines = result_block.splitlines()
                        output += f"        {first_line}\n\n"
                        for line in other_lines:
                            output += f"        {line}\n"
                    output += "\n" + "=" * 150

                    Utils.print_header("GETCONTACT")
                    if social_block:
                        Utils.console.print(Padding(Text("        Социальные сеты:", style="bold"), (0, 8)))
                        Utils.console.print()
                        Utils.console.print(Padding(Text(f"        {social_block}", style="default"), (0, 8)))
                        Utils.console.print()
                    if result_block:
                        first_line, *other_lines = result_block.splitlines()
                        Utils.console.print(Padding(Text(f"        {first_line}", style="bold"), (0, 8)))
                        Utils.console.print()
                        for line in other_lines:
                            Utils.console.print(Padding(Text(f"        {line}", style="default"), (0, 8)))
                    Utils.console.print()
                    Utils.console.print("=" * 150)
                    Utils.console.print()
                    return True, output
                return False, ""
            except (FloodWaitError, SessionPasswordNeededError):
                return False, ""
            except Exception as e:
                Utils.console.print(f"[bold red]Ошибка:[/bold red] {e}")
                return False, ""
            finally:
                if client: await client.disconnect()

        async def run():
            result_text = ""
            for session in Config.GETCONTACT_SESSION_FILES:
                success, output = await try_session(session, phone_number)
                if success:
                    result_text = output
                    break
            else:
                Utils.console.print(Padding("[bold red]На всех аккаунтах закончились лимиты или нет результата.[/bold red]", (0, 0, 0, 8)))
                Utils.console.print()
            
            if save and result_text:
                Utils.save_to_txt(result_text)

        asyncio.run(run())

    @staticmethod
    def universal_search(save: bool = False):
        phone_number = Utils.get_phone_input()

        def clean_message(text: str) -> str:
            text = re.sub(r'[^\x00-\x7Fа-яА-ЯёЁ0-9\s:/@().,?!+›=-]', '', text)
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            new_lines = []
            for line in lines:
                if any(phrase in line for phrase in Config.UNIVERSAL_IGNORED_PHRASES): continue
                if "Поиск по" in line: continue
                if any(line.startswith(k) for k in Config.UNIVERSAL_SECTION_KEYWORDS):
                    if new_lines and new_lines[-1] != "": new_lines.append("")
                if line.startswith("By Universal Search Bot"): continue
                new_lines.append(line)
            return "\n".join(new_lines)

        async def run():
            client = TelegramClient(Config.UNIVERSAL_SESSION_PATH, Config.UNIVERSAL_API_ID, Config.UNIVERSAL_API_HASH)
            await client.start()
            async with client:
                bot = await client.get_entity(Config.UNIVERSAL_BOT_USERNAME)
                await client.send_message(bot, phone_number)
                await asyncio.sleep(15)
                messages = await client.get_messages(bot, limit=10)
                valid_messages = []
                for message in messages:
                    if (message.sender_id == bot.id and isinstance(message, Message) and 
                        phone_number in message.message and "Поиск по" in message.message and 
                        not any(phrase in message.message for phrase in Config.UNIVERSAL_IGNORED_PHRASES)):
                        valid_messages.append(message)

                Utils.print_header("ПРОВЕРКА В UNIVERSAL SEARCH")
                if valid_messages:
                    main_msg = max(valid_messages, key=lambda m: len(m.message))
                    cleaned_text = clean_message(main_msg.message)
                    for line in cleaned_text.splitlines():
                        Utils.console.print(Padding(Text(f"        {line}", style="default"), (0, 8)))
                    Utils.console.print()
                    Utils.console.print("=" * 150)
                    Utils.console.print()
                    
                    if save:
                        formatted_text = (
                            "=" * 150 + "\n"
                            + "ПРОВЕРКА В UNIVERSAL SEARCH".center(150) + "\n"
                            + "=" * 150 + "\n\n"
                            + "\n".join(f"        {line}" for line in cleaned_text.splitlines()) + "\n\n"
                            + "=" * 150
                        )
                        Utils.save_to_txt(formatted_text)
                else:
                    Utils.console.print(Padding("[bold red]Нет данных от бота.[/bold red]", (0, 0, 0, 8)))
                    Utils.console.print()

        asyncio.run(run())

    @staticmethod
    def vector_search(save: bool = False):
        phone_number = Utils.get_phone_input()

        def path_to_file_url(path):
            return 'file:///' + urllib.parse.quote(path.replace("\\", "/"))

        def build_filename(phone):
            return f"_{phone.strip('+')}.html"

        def check_file_exists(phone):
            file_path = os.path.join(Config.VECTOR_DOWNLOAD_DIR, build_filename(phone))
            return file_path if os.path.exists(file_path) else None

        async def fetch_bot_responses(client, phone):
            responses = []
            @client.on(events.NewMessage(from_users=Config.VECTOR_BOT_USERNAME))
            async def handler(event):
                responses.append(event.message)
            await client.send_message(Config.VECTOR_BOT_USERNAME, phone)
            await asyncio.sleep(Config.VECTOR_TIMEOUT)
            client.remove_event_handler(handler)
            return responses

        async def run():
            full_result_text = ""
            all_limited = True
            for session_name in Config.VECTOR_SESSION_FILES:
                session_path = os.path.join(Config.VECTOR_SESSION_DIR, session_name)
                client = TelegramClient(session_path, Config.VECTOR_API_ID, Config.VECTOR_API_HASH)
                try:
                    await client.start()
                    responses = await fetch_bot_responses(client, phone_number)
                    await client.disconnect()

                    Utils.print_header("ПРОВЕРКА В VECTOR INFO")
                    if any("технические работы" in msg.text.lower() for msg in responses if msg.text):
                        Utils.console.print(Padding("        Сервис на технических работах.", (0, 8)))
                        Utils.console.print()
                        Utils.console.print("=" * 150)
                        Utils.console.print()
                        break
                    if any("Ваш бесплатный дневной лимит запросов превышен" in msg.text for msg in responses if msg.text):
                        continue

                    all_limited = False
                    file_path = check_file_exists(phone_number)
                    if file_path:
                        file_url = path_to_file_url(file_path)
                        Utils.console.print(Padding(Text("        Ссылка на полный отчет:", style="bold"), (0, 8)))
                        Utils.console.print()
                        Utils.console.print(Padding(Text(f"        {file_url}", style="default"), (0, 8)))
                        text_result = f"        Ссылка на полный отчет:\n\n        {file_url}"
                    else:
                        Utils.console.print(Padding(Text("        Информация не найдена.", style="bold"), (0, 8)))
                        text_result = "        Информация не найдена."

                    Utils.console.print()
                    Utils.console.print("=" * 150)
                    Utils.console.print()

                    full_result_text = (
                        "=" * 150 + "\n"
                        + "ПРОВЕРКА В VECTOR INFO".center(150) + "\n"
                        + "=" * 150 + "\n\n"
                        + text_result + "\n\n"
                        + "=" * 150
                    )
                    break
                except Exception as e:
                    Utils.console.print(Padding(f"[bold red]Ошибка сессии {session_name}: {e}[/bold red]", (0, 0, 0, 8)))
                    Utils.console.print()
                    continue

            if all_limited and not full_result_text:
                Utils.print_header("ПРОВЕРКА В VECTOR INFO")
                Utils.console.print(Padding("        На всех аккаунтах закончились лимиты или сервис недоступен.", (0, 8)))
                Utils.console.print()
                Utils.console.print("=" * 150)
                Utils.console.print()
                full_result_text = (
                    "=" * 150 + "\n"
                    + "ПРОВЕРКА В VECTOR INFO".center(150) + "\n"
                    + "=" * 150 + "\n\n"
                    + "        На всех аккаунтах закончились лимиты или сервис недоступен.\n\n"
                    + "=" * 150
                )
            
            if save and full_result_text:
                Utils.save_to_txt(full_result_text)

        asyncio.run(run())

class Menu:
    LOGO = """
[bold #FF3333]
██████████████████████████████████████████████████████████
█─▄▄─█─▄▄▄▄█▄─▄█▄─▀█▄─▄█─▄─▄─███████─▄─▄─█─▄▄─█─▄▄─█▄─▄███
█─██─█▄▄▄▄─██─███─█▄▀─████─███████████─███─██─█─██─██─██▀█
▀▄▄▄▄▀▄▄▄▄▄▀▄▄▄▀▄▄▄▀▀▄▄▀▀▄▄▄▀▀▀▀▀▀▀▀▀▄▄▄▀▀▄▄▄▄▀▄▄▄▄▀▄▄▄▄▄▀

by @anhillated
[/bold #FF3333]
"""
    FUNCTIONS = [
        "Использовать все функции", "Базовая информация", "Ссылки на мессенджеры",
        "Сброс пароля Instagram", "Сброс пароля Вконтакте", "Поиск Facebook",
        "Getcontact", "Поиск в Universal Search", "Поиск в Vector Info"
    ]

    @staticmethod
    def show():
        Utils.clear_screen()
        Utils.console.print(Padding(Menu.LOGO, (0, 0, 0, 8)))
        time.sleep(0.5)
        
        table = Table(show_lines=True, padding=(0, 2))
        header_style = "bold on #8B0000"
        table.add_column("N", justify="center", header_style=header_style, style="bold", width=9)
        table.add_column("МОБИЛЬНЫЙ НОМЕР ТЕЛЕФОНА", justify="left", header_style=header_style, style="bold", width=65)
        
        for i, func in enumerate(Menu.FUNCTIONS, start=1):
            table.add_row(f"{i}", func)
            
        Utils.console.print(Padding(table, (0, 0, 0, 8)))
        Utils.console.print("\n")
        Utils.console.print(Padding("[bold #FF3333]spr[/bold #FF3333] - справка, описание функционала", (0, 0, 0, 8)))
        Utils.console.print(Padding("[bold #FF3333]com[/bold #FF3333] - команды для утилиты", (0, 0, 0, 8)))
        Utils.console.print(Padding("[bold #FF3333]exit[/bold #FF3333] - выйти из утилиты", (0, 0, 0, 8)))
        Utils.console.print("\n")

    @staticmethod
    def help(save: bool = False):
        output_text = """
[bold white]1.[/bold white] [bold]Использовать все функции[/bold] - запускает все функции в разделе [bold #FF3333]"МОБИЛЬНЫЙ НОМЕР ТЕЛЕФОНА"[/bold #FF3333].
[bold white]2.[/bold white] [bold]Базовая информация[/bold] - выдает информацию: страна, часовой пояс и так далее. Простыми словами hlr запрос.
[bold white]3.[/bold white] [bold]Ссылки на мессенджеры[/bold] - выдает ссылки на Telegram, WhatsApp и Viber.
[bold white]4.[/bold white] [bold]Сброс пароля Instagram[/bold] - заходит на страницу сброса пароля в Instagram. Включите VPN.
[bold white]5.[/bold white] [bold]Сброс пароля Вконтакте[/bold] - работает через ру номера. Включите VPN.
[bold white]6.[/bold white] [bold]Поиск Facebook[/bold] - через бота @getfb_bot. Дает ссылку на профиль.
[bold white]7.[/bold white] [bold]Getcontact[/bold] - проверяет номер в Getcontact.
[bold white]8.[/bold white] [bold]Поиск в Universal Search[/bold] - бот @UniversalSearchOfBot.
[bold white]9.[/bold white] [bold]Поиск в Vector Info[/bold] - бот @VectorInfoBot.
"""
        Utils.console.print()
        Utils.console.print()
        Utils.console.print(Padding("[bold #FF3333]МОБИЛЬНЫЙ НОМЕР ТЕЛЕФОНА:[/bold #FF3333]", (0, 0, 0, 8)))
        Utils.console.print(Padding(output_text, (0, 0, 0, 8)))
        Utils.console.print()
        if save:
            Utils.save_to_txt(output_text)

    @staticmethod
    def commands(save: bool = False):
        output_text = """
[bold #FF3333]com[/bold #FF3333] - показать все команды
[bold #FF3333]spr[/bold #FF3333] - описание функционала
[bold #FF3333]cln[/bold #FF3333] - стереть все сообщения, не выходя из утилиты
[bold #FF3333]exit[/bold #FF3333] - выйти из софта
"""
        Utils.console.print()
        Utils.console.print()
        Utils.console.print(Padding("[bold #FF3333]КОМАНДЫ ДЛЯ РАБОТЫ:[/bold #FF3333]", (0, 0, 0, 8)))
        Utils.console.print(Padding(output_text, (0, 0, 0, 8)))
        Utils.console.print()
        if save:
            Utils.save_to_txt(output_text)

def main():
    Menu.show()
    
    commands_map = {
        "spr": Menu.help,
        "com": Menu.commands,
        "cln": Menu.show,
        "2": OsintTools.basic_info,
        "3": OsintTools.messenger_links,
        "4": OsintTools.reset_instagram,
        "5": OsintTools.reset_vk,
        "6": OsintTools.facebook_search,
        "7": OsintTools.getcontact_search,
        "8": OsintTools.universal_search,
        "9": OsintTools.vector_search
    }

    while True:
        user_input = input("        Введите команду: ").strip().lower()
        parts = user_input.split()
        command = parts[0] if len(parts) > 0 else ""
        save_txt = "txt" in parts

        if command == "exit":
            Utils.console.print(Padding("[bold red]Выход из программы...[/bold red]", (0, 0, 0, 8)))
            time.sleep(1)
            print()
            break
        
        if command in commands_map:
            commands_map[command](save=save_txt)

if __name__ == "__main__":
    main()
