#!/usr/bin/env python3
import asyncio
import io
import json
import logging
import os
import re
import math
import qrcode
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import aiohttp
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    ChatPermissions,
    ChatMemberAdministrator,
    ChatMemberOwner,
)
from telegram.constants import ParseMode, ChatType
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    CallbackQueryHandler,
    ConversationHandler,
)
from telegram.error import BadRequest, Forbidden, TelegramError

# =================== কনফিগারেশন ===================
BOT_TOKEN = "8032860599:AAGs9gaqDyegMC_BUEzn6eYSp4BZi-HCHXM"
OWNER_ID = 8194390770  # তোমার চ্যাট আইডি
BOT_USERNAME = "@mr_choose_bot"
BOT_NAME = "Mr choose"

# json.bin কনফিগ
JSONBIN_BIN_ID = "69e1de2a856a68218942e52a"
X_MASTER_KEY = "$2a$10$Q.jxca3Wg3HLncJRJeBsF.XceuKNM6RFay0f3JE7WpalVC/G7I5S."
X_ACCESS_KEY = "$2a$10$7Nb5QAYjDezYlvPsRMGxnerfh.nthYJtLF3ac54jCIucQUsS3y3Ya"
JSONBIN_URL = f"https://api.jsonbin.io/v3/b/{JSONBIN_BIN_ID}"
JSONBIN_HEADERS = {
    "X-Master-Key": X_MASTER_KEY,
    "X-Access-Key": X_ACCESS_KEY,
    "Content-Type": "application/json",
}

# লোকাল ক্যাশে
DB_CACHE: Dict[str, Any] = {}
DB_DEFAULT = {
    "users": {},
    "chats": {},
    "warns": {},
    "mutes": {},
    "bans": {},
    "filters": {},
    "notes": {},
    "lang": "bn",  # ডিফল্ট ভাষা
}

# =================== ভাষা টেবিল ===================
LANG = {
    "en": {
        "start": "🤖 Hello! I'm Mr choose, your ultimate group manager.\nUse /help to see all commands.",
        "help_intro": "🛠️ *Mr choose Bot Help*\n\n*Admin Special (Owner only):*\n/broadcast - Send message to all groups/channels\n/all - Total users/groups/channels\n/stats - Detailed statistics\n\n*General Commands:*\n/start - Start the bot\n/help - Show this message\n/about - About this bot\n/ping - Check bot\n/id - Your ID & chat ID\n/info [reply] - User info\n/calc [math] - Calculator\n/qr [text] - Generate QR code\n\n*Moderation (admins):*\n/ban, /unban, /mute, /unmute, /kick, /warn, /warns, /delwarn, /pin, /unpin\n\n*Group Management:*\n/welcome [msg] - Set welcome message\n/filter [word] [reply] - Set auto-reply filter\n/filters - Show all filters\n\n💬 _Current language: English_",
        "no_owner": "❌ This command is only for the bot owner.",
        "no_admin": "❌ You must be an admin to use this command.",
        "need_reply": "⚠️ Please reply to a user's message to use this command.",
        "need_group": "⚠️ This command can only be used in groups.",
        "bot_not_admin": "❌ I need to be admin with proper rights.",
        "user_banned": "🚫 User {mention} has been banned!",
        "user_unbanned": "✅ User {uid} has been unbanned.",
        "user_muted": "🔇 User {mention} muted indefinitely.",
        "user_unmuted": "🔊 User {mention} unmuted.",
        "user_kicked": "👢 User {mention} kicked.",
        "warn_added": "⚠️ {mention} warned. Reason: {reason}. Total warns: {count}/3",
        "warn_max": "🚫 {mention} has reached 3 warnings and was banned!",
        "warns_list": "⚠️ Warnings for {mention}:\n{warnings}",
        "no_warns": "ℹ️ No warnings for this user.",
        "warn_removed": "✅ All warnings cleared for {mention}.",
        "pinned": "📌 Message pinned.",
        "unpinned": "📌 Message unpinned.",
        "welcome_set": "✅ Welcome message set for this chat.",
        "welcome_removed": "✅ Welcome message removed.",
        "filter_set": "✅ Filter for '{word}' set.",
        "filter_removed": "✅ Filter '{word}' removed.",
        "filters_list": "🔎 Filters in this chat:\n{list}",
        "no_filters": "ℹ️ No filters set.",
        "stats": "📊 *Bot Statistics*\n\n👥 Users: {users}\n👥 Groups: {groups}\n📢 Channels: {channels}",
        "all_count": "📊 *Overall:*\n👤 Total users: {users}\n👥 Total groups: {groups}\n📢 Total channels: {channels}",
        "broadcast_done": "✅ Broadcast sent to {count} chats.",
        "broadcast_progress": "📨 Sending broadcast...",
        "ping": "🏓 Pong! `{ping}ms`",
        "about": "🤖 *Mr choose* - A powerful group manager bot.\n\nCreator: @yourusername\nVersion: 3.0",
        "id_private": "🆔 Your ID: `{uid}`",
        "id_group": "🆔 Your ID: `{uid}`\n💬 Chat ID: `{chat_id}`",
        "info": "👤 *User Info*\nID: `{uid}`\nUsername: @{uname}\nFirst Name: {fname}\nLast Name: {lname}\nIs Bot: {bot}\nChat: {chat_title}",
        "calc_result": "🧮 {expr} = `{result}`",
        "calc_error": "❌ Could not calculate. Use a valid expression.",
        "qr_generated": "✅ QR Code generated:",
        "choose_lang": "Please choose your language:",
        "lang_set": "✅ Language set to {lang_name}.",
        "welcome_msg": "👋 Welcome {mention} to {chat_title}!",
        "filter_triggered": "🔎 Filter matched: {reply}",
        "warn_ban": "🚫 {mention} banned after 3 warnings.",
        "user_not_found": "❌ User not found.",
        "invalid_id": "❌ Invalid user ID.",
        "error": "⚠️ An error occurred.",
    },
    "bn": {
        "start": "🤖 হ্যালো! আমি Mr choose, তোমার আল্টিমেট গ্রুপ ম্যানেজার।\nসব কমান্ড দেখতে /help ব্যবহার করো।",
        "help_intro": "🛠️ *Mr choose বট সাহায্য*\n\n*অ্যাডমিন স্পেশাল (শুধু মালিক):*\n/broadcast - সব গ্রুপ/চ্যানেলে মেসেজ পাঠান\n/all - মোট ইউজার/গ্রুপ/চ্যানেল দেখুন\n/stats - বিস্তারিত পরিসংখ্যান\n\n*সাধারণ কমান্ড:*\n/start - বট চালু\n/help - এই মেসেজ\n/about - বট সম্পর্কে\n/ping - বট চেক\n/id - আপনার আইডি ও গ্রুপ আইডি\n/info [রিপ্লাই] - ইউজার ইনফো\n/calc [গণিত] - ক্যালকুলেটর\n/qr [টেক্সট] - QR কোড\n\n*মডারেশন (অ্যাডমিন):*\n/ban, /unban, /mute, /unmute, /kick, /warn, /warns, /delwarn, /pin, /unpin\n\n*গ্রুপ ম্যানেজমেন্ট:*\n/welcome [মেসেজ] - ওয়েলকাম মেসেজ সেট\n/filter [শব্দ] [রিপ্লাই] - অটো রিপ্লাই ফিল্টার\n/filters - সব ফিল্টার দেখুন\n\n💬 _বর্তমান ভাষা: বাংলা_",
        "no_owner": "❌ এই কমান্ড শুধু বট মালিকের জন্য।",
        "no_admin": "❌ এই কমান্ড ব্যবহার করতে আপনাকে অ্যাডমিন হতে হবে।",
        "need_reply": "⚠️ দয়া করে কোন ইউজারের মেসেজে রিপ্লাই দিন।",
        "need_group": "⚠️ এই কমান্ড শুধু গ্রুপে কাজ করে।",
        "bot_not_admin": "❌ আমাকে সঠিক অধিকার সহ অ্যাডমিন হতে হবে।",
        "user_banned": "🚫 ইউজার {mention} ব্যান করা হয়েছে!",
        "user_unbanned": "✅ ইউজার {uid} এর ব্যান তুলে নেওয়া হয়েছে।",
        "user_muted": "🔇 ইউজার {mention} মিউট করা হয়েছে।",
        "user_unmuted": "🔊 ইউজার {mention} আনমিউট করা হয়েছে।",
        "user_kicked": "👢 ইউজার {mention} কিক করা হয়েছে।",
        "warn_added": "⚠️ {mention} কে সতর্ক করা হয়েছে। কারণ: {reason}। মোট সতর্কতা: {count}/3",
        "warn_max": "🚫 {mention} ৩টি সতর্কতা পাওয়ায় ব্যান করা হয়েছে!",
        "warns_list": "⚠️ {mention} এর সতর্কতা:\n{warnings}",
        "no_warns": "ℹ️ এই ইউজারের কোন সতর্কতা নেই।",
        "warn_removed": "✅ {mention} এর সব সতর্কতা মুছে ফেলা হয়েছে।",
        "pinned": "📌 মেসেজ পিন করা হয়েছে।",
        "unpinned": "📌 মেসেজ আনপিন করা হয়েছে।",
        "welcome_set": "✅ এই চ্যাটের জন্য ওয়েলকাম মেসেজ সেট করা হয়েছে।",
        "welcome_removed": "✅ ওয়েলকাম মেসেজ মুছে ফেলা হয়েছে।",
        "filter_set": "✅ '{word}' এর জন্য ফিল্টার সেট করা হয়েছে।",
        "filter_removed": "✅ ফিল্টার '{word}' মুছে ফেলা হয়েছে।",
        "filters_list": "🔎 এই চ্যাটের ফিল্টার:\n{list}",
        "no_filters": "ℹ️ কোন ফিল্টার সেট নেই।",
        "stats": "📊 *বট পরিসংখ্যান*\n\n👥 ইউজার: {users}\n👥 গ্রুপ: {groups}\n📢 চ্যানেল: {channels}",
        "all_count": "📊 *সার্বিক:*\n👤 মোট ইউজার: {users}\n👥 মোট গ্রুপ: {groups}\n📢 মোট চ্যানেল: {channels}",
        "broadcast_done": "✅ {count} টি চ্যাটে সম্প্রচার পাঠানো হয়েছে।",
        "broadcast_progress": "📨 সম্প্রচার পাঠানো হচ্ছে...",
        "ping": "🏓 পং! `{ping}ms`",
        "about": "🤖 *Mr choose* - একটি শক্তিশালী গ্রুপ ম্যানেজার বট।\n\nসৃষ্টিকর্তা: @yourusername\nভার্সন: 3.0",
        "id_private": "🆔 আপনার আইডি: `{uid}`",
        "id_group": "🆔 আপনার আইডি: `{uid}`\n💬 চ্যাট আইডি: `{chat_id}`",
        "info": "👤 *ইউজার তথ্য*\nআইডি: `{uid}`\nইউজারনেম: @{uname}\nনাম: {fname}\nপদবি: {lname}\nবট: {bot}\nচ্যাট: {chat_title}",
        "calc_result": "🧮 {expr} = `{result}`",
        "calc_error": "❌ গণনা করা যায়নি। বৈধ এক্সপ্রেশন দিন।",
        "qr_generated": "✅ QR কোড তৈরি হয়েছে:",
        "choose_lang": "আপনার ভাষা নির্বাচন করুন:",
        "lang_set": "✅ ভাষা পরিবর্তন করে {lang_name} করা হয়েছে।",
        "welcome_msg": "👋 স্বাগতম {mention} {chat_title} তে!",
        "filter_triggered": "🔎 ফিল্টার মিলেছে: {reply}",
        "warn_ban": "🚫 {mention} ৩টি সতর্কতার পর ব্যান হয়েছে।",
        "user_not_found": "❌ ইউজার পাওয়া যায়নি।",
        "invalid_id": "❌ অবৈধ ইউজার আইডি।",
        "error": "⚠️ একটি ত্রুটি ঘটেছে।",
    },
    "ru": {
        "start": "🤖 Привет! Я Mr choose, твой идеальный менеджер групп.\nИспользуй /help чтобы увидеть все команды.",
        "help_intro": "🛠️ *Помощь Mr choose*\n\n*Специальное для админа (только владелец):*\n/broadcast - Рассылка по всем чатам\n/all - Общее количество пользователей/групп/каналов\n/stats - Детальная статистика\n\n*Общие команды:*\n/start - Запустить бота\n/help - Это сообщение\n/about - О боте\n/ping - Проверка бота\n/id - Ваш ID и ID чата\n/info [ответ] - Информация о пользователе\n/calc [выражение] - Калькулятор\n/qr [текст] - Создать QR-код\n\n*Модерация (админы):*\n/ban, /unban, /mute, /unmute, /kick, /warn, /warns, /delwarn, /pin, /unpin\n\n*Управление группой:*\n/welcome [сообщ] - Установить приветствие\n/filter [слово] [ответ] - Автоответ\n/filters - Все фильтры\n\n💬 _Текущий язык: Русский_",
        "no_owner": "❌ Эта команда доступна только владельцу бота.",
        "no_admin": "❌ Вы должны быть администратором для использования этой команды.",
        "need_reply": "⚠️ Пожалуйста, ответьте на сообщение пользователя.",
        "need_group": "⚠️ Эта команда работает только в группах.",
        "bot_not_admin": "❌ Мне нужны права администратора с соответствующими разрешениями.",
        "user_banned": "🚫 Пользователь {mention} забанен!",
        "user_unbanned": "✅ Пользователь {uid} разбанен.",
        "user_muted": "🔇 Пользователь {mention} заглушен.",
        "user_unmuted": "🔊 Пользователь {mention} разглушен.",
        "user_kicked": "👢 Пользователь {mention} кикнут.",
        "warn_added": "⚠️ {mention} предупреждён. Причина: {reason}. Всего предупреждений: {count}/3",
        "warn_max": "🚫 {mention} получил 3 предупреждения и забанен!",
        "warns_list": "⚠️ Предупреждения для {mention}:\n{warnings}",
        "no_warns": "ℹ️ Нет предупреждений.",
        "warn_removed": "✅ Все предупреждения для {mention} удалены.",
        "pinned": "📌 Сообщение закреплено.",
        "unpinned": "📌 Закрепление сообщения снято.",
        "welcome_set": "✅ Приветственное сообщение установлено.",
        "welcome_removed": "✅ Приветственное сообщение удалено.",
        "filter_set": "✅ Фильтр для '{word}' установлен.",
        "filter_removed": "✅ Фильтр '{word}' удалён.",
        "filters_list": "🔎 Фильтры в этом чате:\n{list}",
        "no_filters": "ℹ️ Фильтры отсутствуют.",
        "stats": "📊 *Статистика бота*\n\n👥 Пользователей: {users}\n👥 Групп: {groups}\n📢 Каналов: {channels}",
        "all_count": "📊 *Всего:*\n👤 Пользователи: {users}\n👥 Группы: {groups}\n📢 Каналы: {channels}",
        "broadcast_done": "✅ Рассылка отправлена в {count} чатов.",
        "broadcast_progress": "📨 Идёт рассылка...",
        "ping": "🏓 Понг! `{ping}ms`",
        "about": "🤖 *Mr choose* - мощный менеджер групп.\nСоздатель: @yourusername\nВерсия: 3.0",
        "lang_set": "✅ Язык изменён на {lang_name}.",
        # ... остальные ключи аналогичны
    },
    "hi": {
        "start": "🤖 नमस्ते! मैं Mr choose हूँ, आपका ग्रुप मैनेजर।\nसभी कमांड देखने के लिए /help का उपयोग करें।",
        "help_intro": "🛠️ *Mr choose बॉट सहायता*\n\n*एडमिन स्पेशल (केवल मालिक):*\n/broadcast - सभी ग्रुप/चैनलों में संदेश भेजें\n/all - कुल यूज़र/ग्रुप/चैनल देखें\n/stats - विस्तृत आँकड़े\n\n*सामान्य कमांड:*\n/start - बॉट शुरू करें\n/help - यह संदेश\n/about - बॉट के बारे में\n/ping - बॉट जाँचें\n/id - आपकी ID और चैट ID\n/info [रिप्लाई] - यूज़र जानकारी\n/calc [गणित] - कैलकुलेटर\n/qr [टेक्स्ट] - QR कोड बनाएँ\n\n*मॉडरेशन (एडमिन):*\n/ban, /unban, /mute, /unmute, /kick, /warn, /warns, /delwarn, /pin, /unpin\n\n*ग्रुप मैनेजमेंट:*\n/welcome [संदेश] - स्वागत संदेश सेट करें\n/filter [शब्द] [रिप्लाई] - ऑटो रिप्लाई फ़िल्टर\n/filters - सभी फ़िल्टर दिखाएँ\n\n💬 _वर्तमान भाषा: हिन्दी_",
        "no_owner": "❌ यह कमांड केवल बॉट मालिक के लिए है।",
        "no_admin": "❌ इस कमांड का उपयोग करने के लिए आपको एडमिन होना चाहिए।",
        "need_reply": "⚠️ कृपया किसी यूज़र के संदेश पर रिप्लाई करें।",
        "need_group": "⚠️ यह कमांड केवल ग्रुप में उपयोग की जा सकती है।",
        "bot_not_admin": "❌ मुझे उचित अधिकारों के साथ एडमिन होना चाहिए।",
        "user_banned": "🚫 यूज़र {mention} को बैन कर दिया गया!",
        "user_unbanned": "✅ यूज़र {uid} का बैन हटाया गया।",
        "user_muted": "🔇 यूज़र {mention} म्यूट किया गया।",
        "user_unmuted": "🔊 यूज़र {mention} अनम्यूट किया गया।",
        "user_kicked": "👢 यूज़र {mention} किक किया गया।",
        "warn_added": "⚠️ {mention} को चेतावनी दी गई। कारण: {reason}। कुल चेतावनियाँ: {count}/3",
        "warn_max": "🚫 {mention} को 3 चेतावनियों के बाद बैन कर दिया गया!",
        "warns_list": "⚠️ {mention} की चेतावनियाँ:\n{warnings}",
        "no_warns": "ℹ️ इस यूज़र के लिए कोई चेतावनी नहीं।",
        "warn_removed": "✅ {mention} की सभी चेतावनियाँ हटा दीं।",
        "pinned": "📌 संदेश पिन किया गया।",
        "unpinned": "📌 संदेश अनपिन किया गया।",
        "welcome_set": "✅ इस चैट के लिए स्वागत संदेश सेट किया गया।",
        "filter_set": "✅ '{word}' के लिए फ़िल्टर सेट किया गया।",
        "filter_removed": "✅ फ़िल्टर '{word}' हटाया गया।",
        "filters_list": "🔎 इस चैट के फ़िल्टर:\n{list}",
        "no_filters": "ℹ️ कोई फ़िल्टर सेट नहीं।",
        "stats": "📊 *बॉट आँकड़े*\n\n👥 यूज़र: {users}\n👥 ग्रुप: {groups}\n📢 चैनल: {channels}",
        "all_count": "📊 *कुल:*\n👤 यूज़र: {users}\n👥 ग्रुप: {groups}\n📢 चैनल: {channels}",
        "broadcast_done": "✅ {count} चैट्स में प्रसारण भेजा गया।",
        "broadcast_progress": "📨 प्रसारण भेजा जा रहा है...",
        "ping": "🏓 पोंग! `{ping}ms`",
        "about": "🤖 *Mr choose* - एक शक्तिशाली ग्रुप मैनेजर।\nनिर्माता: @yourusername\nसंस्करण: 3.0",
        "lang_set": "✅ भाषा {lang_name} में बदल दी गई।",
        # ... बाकी keys
    }
}

# কিছু অনুপস্থিত অনুবাদ ইংরেজি থেকে নেওয়া হবে
def get_text(key: str, lang: str = "en", **kwargs) -> str:
    try:
        text = LANG[lang][key]
    except KeyError:
        text = LANG["en"].get(key, key)
    if kwargs:
        text = text.format(**kwargs)
    return text

# =================== ডেটাবেজ হেল্পার ===================
async def fetch_db(session: aiohttp.ClientSession) -> dict:
    """json.bin থেকে ডেটা পড়া"""
    async with session.get(JSONBIN_URL + "/latest", headers=JSONBIN_HEADERS) as resp:
        if resp.status == 200:
            data = await resp.json()
            return data.get("record", DB_DEFAULT.copy())
        return DB_DEFAULT.copy()

async def save_db(session: aiohttp.ClientSession, data: dict) -> bool:
    """json.bin এ ডেটা সংরক্ষণ"""
    try:
        async with session.put(JSONBIN_URL, json=data, headers=JSONBIN_HEADERS) as resp:
            return resp.status == 200
    except Exception:
        return False

def get_chat_data(chat_id: int, key: str, default: Any = None) -> Any:
    chat_id = str(chat_id)
    return DB_CACHE.setdefault("chats", {}).setdefault(chat_id, {}).get(key, default)

def set_chat_data(chat_id: int, key: str, value: Any):
    chat_id = str(chat_id)
    DB_CACHE.setdefault("chats", {}).setdefault(chat_id, {})[key] = value

def get_user_data(user_id: int, key: str, default: Any = None) -> Any:
    user_id = str(user_id)
    return DB_CACHE.setdefault("users", {}).setdefault(user_id, {}).get(key, default)

def set_user_data(user_id: int, key: str, value: Any):
    user_id = str(user_id)
    DB_CACHE.setdefault("users", {}).setdefault(user_id, {})[key] = value

# =================== কমন ফাংশন ===================
async def is_user_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """চেক করে যে ইউজার ওই চ্যাটের অ্যাডমিন কিনা"""
    chat = update.effective_chat
    user = update.effective_user
    if chat.type == ChatType.PRIVATE:
        return True  # প্রাইভেট চ্যাটে সবাই "অ্যাডমিন"
    try:
        member = await chat.get_member(user.id)
        return isinstance(member, (ChatMemberAdministrator, ChatMemberOwner))
    except (BadRequest, Forbidden):
        return False

async def is_bot_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """বট অ্যাডমিন কিনা চেক করুন"""
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        return True
    try:
        me = await chat.get_member(context.bot.id)
        return isinstance(me, (ChatMemberAdministrator, ChatMemberOwner))
    except (BadRequest, Forbidden):
        return False

def mention_user(user) -> str:
    """ইউজার মেনশন ফরম্যাট"""
    name = user.full_name
    if user.username:
        return f"@{user.username}"
    return f"[{name}](tg://user?id={user.id})"

# =================== হ্যান্ডলার ===================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    lang = get_user_data(user.id, "lang", "bn")
    text = get_text("start", lang)
    # ইনলাইন বাটন সহ মেসেজ
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📚 Help", callback_data="help"),
         InlineKeyboardButton("ℹ️ About", callback_data="about")],
        [InlineKeyboardButton("🌐 Language", callback_data="lang_menu")],
    ])
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    lang = get_user_data(user.id, "lang", "bn")
    text = get_text("help_intro", lang)
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Language", callback_data="lang_menu")],
    ])
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    text = get_text("about", lang)
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    start_time = datetime.now()
    msg = await update.message.reply_text("...")
    end_time = datetime.now()
    ping_ms = round((end_time - start_time).total_seconds() * 1000)
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    text = get_text("ping", lang, ping=ping_ms)
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN)

# =================== অ্যাডমিন স্পেশাল (মালিক) ===================
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text(get_text("no_owner", "bn"))
        return
    if not context.args:
        await update.message.reply_text("Usage: /broadcast <message>")
        return
    text_to_send = " ".join(context.args)
    sent = 0
    fail = 0
    progress_msg = await update.message.reply_text(get_text("broadcast_progress", "bn"))
    # সকল চ্যাট ঘুরে মেসেজ পাঠানো
    for chat_id in list(DB_CACHE.get("chats", {}).keys()):
        chat_id = int(chat_id)
        try:
            await context.bot.send_message(chat_id, text_to_send)
            sent += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.1)  # রেট লিমিট এড়াতে
    await progress_msg.edit_text(get_text("broadcast_done", "bn", count=sent))

async def all_count(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    users = len(DB_CACHE.get("users", {}))
    groups = len([c for c in DB_CACHE.get("chats", {}).values() if c.get("type") == "group"])
    channels = len([c for c in DB_CACHE.get("chats", {}).values() if c.get("type") == "channel"])
    await update.message.reply_text(get_text("all_count", "bn", users=users, groups=groups, channels=channels), parse_mode=ParseMode.MARKDOWN)

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    users = len(DB_CACHE.get("users", {}))
    groups = len([c for c in DB_CACHE.get("chats", {}).values() if c.get("type") == "group"])
    channels = len([c for c in DB_CACHE.get("chats", {}).values() if c.get("type") == "channel"])
    await update.message.reply_text(get_text("stats", "bn", users=users, groups=groups, channels=channels), parse_mode=ParseMode.MARKDOWN)

# =================== সাধারণ কমান্ড ===================
async def cmd_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    uid = update.effective_user.id
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("id_private", lang, uid=uid), parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text(get_text("id_group", lang, uid=uid, chat_id=chat.id), parse_mode=ParseMode.MARKDOWN)

async def cmd_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    chat_title = update.effective_chat.title or "Private"
    await update.message.reply_text(
        get_text("info", lang,
                 uid=user.id,
                 uname=user.username or "None",
                 fname=user.first_name or "",
                 lname=user.last_name or "",
                 bot="Yes" if user.is_bot else "No",
                 chat_title=chat_title),
        parse_mode=ParseMode.MARKDOWN
    )

async def cmd_calc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if not context.args:
        await update.message.reply_text("Usage: /calc 2+3*4")
        return
    expr = " ".join(context.args)
    try:
        # নিরাপদ ইভাল
        allowed_names = {"__builtins__": None, "math": math}
        result = eval(expr, allowed_names, {})
        await update.message.reply_text(get_text("calc_result", lang, expr=expr, result=result), parse_mode=ParseMode.MARKDOWN)
    except Exception:
        await update.message.reply_text(get_text("calc_error", lang))

async def cmd_qr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if not context.args:
        await update.message.reply_text("Usage: /qr <text>")
        return
    text = " ".join(context.args)
    qr_img = qrcode.make(text)
    bio = io.BytesIO()
    qr_img.save(bio, "PNG")
    bio.seek(0)
    await update.message.reply_photo(bio, caption=get_text("qr_generated", lang))

# =================== মডারেশন ===================
async def ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not await is_bot_admin(update, context):
        await update.message.reply_text(get_text("bot_not_admin", lang))
        return
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    try:
        await update.effective_chat.ban_member(user.id)
        await update.message.reply_text(get_text("user_banned", lang, mention=mention_user(user)), parse_mode=ParseMode.MARKDOWN)
    except Exception:
        await update.message.reply_text(get_text("error", lang))

async def unban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not context.args:
        await update.message.reply_text("Usage: /unban user_id")
        return
    try:
        uid = int(context.args[0])
        await update.effective_chat.unban_member(uid)
        await update.message.reply_text(get_text("user_unbanned", lang, uid=uid))
    except ValueError:
        await update.message.reply_text(get_text("invalid_id", lang))
    except Exception:
        await update.message.reply_text(get_text("error", lang))

async def mute_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not await is_bot_admin(update, context):
        await update.message.reply_text(get_text("bot_not_admin", lang))
        return
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    perms = ChatPermissions(can_send_messages=False)
    try:
        await update.effective_chat.restrict_member(user.id, perms)
        await update.message.reply_text(get_text("user_muted", lang, mention=mention_user(user)), parse_mode=ParseMode.MARKDOWN)
    except Exception:
        await update.message.reply_text(get_text("error", lang))

async def unmute_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    perms = ChatPermissions(can_send_messages=True, can_send_media_messages=True,
                            can_send_other_messages=True, can_add_web_page_previews=True)
    try:
        await update.effective_chat.restrict_member(user.id, perms)
        await update.message.reply_text(get_text("user_unmuted", lang, mention=mention_user(user)), parse_mode=ParseMode.MARKDOWN)
    except Exception:
        await update.message.reply_text(get_text("error", lang))

async def kick_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not await is_bot_admin(update, context):
        await update.message.reply_text(get_text("bot_not_admin", lang))
        return
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    try:
        await update.effective_chat.ban_member(user.id)
        await asyncio.sleep(1)
        await update.effective_chat.unban_member(user.id)
        await update.message.reply_text(get_text("user_kicked", lang, mention=mention_user(user)), parse_mode=ParseMode.MARKDOWN)
    except Exception:
        await update.message.reply_text(get_text("error", lang))

# ওয়ার্নিং সিস্টেম
async def warn_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    reason = " ".join(context.args) or "No reason"
    # ওয়ার্নিং কাউন্ট বাড়ানো
    warns = DB_CACHE.setdefault("warns", {}).setdefault(str(update.effective_chat.id), {}).setdefault(str(user.id), [])
    warns.append({"date": datetime.now().isoformat(), "reason": reason})
    count = len(warns)
    if count >= 3:
        try:
            await update.effective_chat.ban_member(user.id)
            await update.message.reply_text(get_text("warn_ban", lang, mention=mention_user(user)), parse_mode=ParseMode.MARKDOWN)
        except Exception:
            await update.message.reply_text(get_text("error", lang))
    else:
        await update.message.reply_text(get_text("warn_added", lang, mention=mention_user(user), reason=reason, count=count))

async def show_warns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    warns = DB_CACHE.get("warns", {}).get(str(update.effective_chat.id), {}).get(str(user.id), [])
    if not warns:
        await update.message.reply_text(get_text("no_warns", lang))
        return
    warn_text = "\n".join([f"• {w['date']} - {w['reason']}" for w in warns])
    await update.message.reply_text(get_text("warns_list", lang, mention=mention_user(user), warnings=warn_text), parse_mode=ParseMode.MARKDOWN)

async def del_warns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    user = update.message.reply_to_message.from_user
    chat_warns = DB_CACHE.get("warns", {}).get(str(update.effective_chat.id), {})
    if str(user.id) in chat_warns:
        del chat_warns[str(user.id)]
    await update.message.reply_text(get_text("warn_removed", lang, mention=mention_user(user)), parse_mode=ParseMode.MARKDOWN)

# পিন / আনপিন
async def pin_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not await is_bot_admin(update, context):
        await update.message.reply_text(get_text("bot_not_admin", lang))
        return
    if not update.message.reply_to_message:
        await update.message.reply_text(get_text("need_reply", lang))
        return
    try:
        await update.message.reply_to_message.pin()
        await update.message.reply_text(get_text("pinned", lang))
    except Exception:
        await update.message.reply_text(get_text("error", lang))

async def unpin_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    try:
        await update.effective_chat.unpin_all_messages()
        await update.message.reply_text(get_text("unpinned", lang))
    except Exception:
        await update.message.reply_text(get_text("error", lang))

# =================== গ্রুপ ম্যানেজমেন্ট ===================
# ওয়েলকাম সেট
async def set_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    msg = " ".join(context.args) if context.args else None
    if not msg:
        if get_chat_data(update.effective_chat.id, "welcome"):
            set_chat_data(update.effective_chat.id, "welcome", None)
            await update.message.reply_text(get_text("welcome_removed", lang))
        else:
            await update.message.reply_text("Usage: /welcome <message>")
    else:
        set_chat_data(update.effective_chat.id, "welcome", msg)
        await update.message.reply_text(get_text("welcome_set", lang))

# ফিল্টার সিস্টেম
async def add_filter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text(get_text("need_group", lang))
        return
    if not await is_user_admin(update, context):
        await update.message.reply_text(get_text("no_admin", lang))
        return
    if not context.args or not update.message.reply_to_message:
        await update.message.reply_text("Usage: /filter <keyword> (reply to the message to save)")
        return
    keyword = context.args[0].lower()
    reply_text = update.message.reply_to_message.text or ""
    filters_dict = DB_CACHE.setdefault("filters", {}).setdefault(str(update.effective_chat.id), {})
    filters_dict[keyword] = reply_text
    await update.message.reply_text(get_text("filter_set", lang, word=keyword))

async def del_filter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    if not context.args:
        return
    keyword = context.args[0].lower()
    filters_dict = DB_CACHE.setdefault("filters", {}).setdefault(str(update.effective_chat.id), {})
    if keyword in filters_dict:
        del filters_dict[keyword]
        await update.message.reply_text(get_text("filter_removed", lang, word=keyword))
    else:
        await update.message.reply_text(get_text("no_filters", lang))

async def list_filters(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_user_data(update.effective_user.id, "lang", "bn")
    filters_dict = DB_CACHE.get("filters", {}).get(str(update.effective_chat.id), {})
    if not filters_dict:
        await update.message.reply_text(get_text("no_filters", lang))
        return
    flist = "\n".join([f"• `{k}`" for k in filters_dict.keys()])
    await update.message.reply_text(get_text("filters_list", lang, list=flist), parse_mode=ParseMode.MARKDOWN)

# ফিল্টার ট্রিগার (সব মেসেজ চেক)
async def check_filters(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text or update.effective_chat.type == ChatType.PRIVATE:
        return
    text = update.message.text.lower()
    filters_dict = DB_CACHE.get("filters", {}).get(str(update.effective_chat.id), {})
    for kw, reply in filters_dict.items():
        if kw in text:
            try:
                await update.message.reply_text(reply)
            except:
                pass
            break

# ওয়েলকাম মেসেজ (নতুন মেম্বার জয়েন)
async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    lang = get_chat_data(chat.id, "lang", "bn")
    if update.message.new_chat_members:
        for member in update.message.new_chat_members:
            wel_msg = get_chat_data(chat.id, "welcome")
            if wel_msg:
                try:
                    await update.message.reply_text(
                        wel_msg.replace("{mention}", mention_user(member)).replace("{chat_title}", chat.title or ""),
                        parse_mode=ParseMode.MARKDOWN
                    )
                except:
                    pass
            else:
                # ডিফল্ট ওয়েলকাম
                default = get_text("welcome_msg", lang, mention=mention_user(member), chat_title=chat.title)
                await update.message.reply_text(default, parse_mode=ParseMode.MARKDOWN)

# =================== ভাষা পরিবর্তন ===================
async def lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        lang_map = {"en": "English", "bn": "বাংলা", "ru": "Русский", "hi": "हिन्दी"}
        lang = context.args[0]
        if lang in LANG:
            set_user_data(update.effective_user.id, "lang", lang)
            await update.message.reply_text(get_text("lang_set", lang, lang_name=lang_map[lang]))
        else:
            await update.message.reply_text("Available: en, bn, ru, hi")
    else:
        # ইনলাইন মেনু
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
             InlineKeyboardButton("🇧🇩 বাংলা", callback_data="lang_bn")],
            [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru"),
             InlineKeyboardButton("🇮🇳 हिन्दी", callback_data="lang_hi")],
        ])
        await update.message.reply_text("Choose language:", reply_markup=keyboard)

async def lang_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("lang_"):
        lang_code = data.split("_")[1]
        set_user_data(query.from_user.id, "lang", lang_code)
        lang_name = {"en": "English", "bn": "বাংলা", "ru": "Русский", "hi": "हिन्दी"}[lang_code]
        await query.edit_message_text(get_text("lang_set", lang_code, lang_name=lang_name), parse_mode=ParseMode.MARKDOWN)

# =================== চ্যাট ট্র্যাকিং ===================
async def track_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat:
        DB_CACHE.setdefault("chats", {}).setdefault(str(chat.id), {})["type"] = chat.type
        DB_CACHE.setdefault("chats", {}).setdefault(str(chat.id), {})["title"] = chat.title or ""
    user = update.effective_user
    if user:
        DB_CACHE.setdefault("users", {}).setdefault(str(user.id), {})["username"] = user.username or ""
        DB_CACHE.setdefault("users", {}).setdefault(str(user.id), {})["name"] = user.full_name

# =================== ত্রুটি হ্যান্ডলার ===================
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logging.error(msg="Exception while handling an update:", exc_info=context.error)

# =================== মেইন অ্যাপ ===================
def main() -> None:
    # লগিং
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    # অ্যাপ্লিকেশন বিল্ড
    app = Application.builder().token(BOT_TOKEN).build()

    # কমান্ড হ্যান্ডলার
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("ping", ping))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("all", all_count))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("id", cmd_id))
    app.add_handler(CommandHandler("info", cmd_info))
    app.add_handler(CommandHandler("calc", cmd_calc))
    app.add_handler(CommandHandler("qr", cmd_qr))
    app.add_handler(CommandHandler("ban", ban_user))
    app.add_handler(CommandHandler("unban", unban_user))
    app.add_handler(CommandHandler("mute", mute_user))
    app.add_handler(CommandHandler("unmute", unmute_user))
    app.add_handler(CommandHandler("kick", kick_user))
    app.add_handler(CommandHandler("warn", warn_user))
    app.add_handler(CommandHandler("warns", show_warns))
    app.add_handler(CommandHandler("delwarn", del_warns))
    app.add_handler(CommandHandler("pin", pin_message))
    app.add_handler(CommandHandler("unpin", unpin_message))
    app.add_handler(CommandHandler("welcome", set_welcome))
    app.add_handler(CommandHandler("filter", add_filter))
    app.add_handler(CommandHandler("delfilter", del_filter))
    app.add_handler(CommandHandler("filters", list_filters))
    app.add_handler(CommandHandler("lang", lang_command))

    # ক্যালব্যাক
    app.add_handler(CallbackQueryHandler(lang_callback, pattern="^lang_"))

    # অটোমেশন হ্যান্ডলার
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_new_member))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, check_filters), group=1)

    # সব মেসেজ শুনে চ্যাট/ইউজার ট্র্যাক
    app.add_handler(MessageHandler(filters.ALL, track_chat), group=0)

    # ত্রুটি
    app.add_error_handler(error_handler)

    # শুরু করার আগে ডেটাবেজ লোড
    async def load_db():
        async with aiohttp.ClientSession() as sess:
            global DB_CACHE
            DB_CACHE = await fetch_db(sess)
    import asyncio
    asyncio.get_event_loop().run_until_complete(load_db())

    # পর্যায়ক্রমিক সেভ (প্রতি ৬০ সেকেন্ড)
    async def periodic_save():
        async with aiohttp.ClientSession() as sess:
            while True:
                await asyncio.sleep(60)
                await save_db(sess, DB_CACHE)
    # ব্যাকগ্রাউন্ডে চালু
    loop = asyncio.get_event_loop()
    loop.create_task(periodic_save())

    logging.info("Bot starting...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
