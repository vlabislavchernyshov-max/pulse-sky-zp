import asyncio
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import requests
from telethon import TelegramClient, events
from telethon.sessions import StringSession

API_ID = int(os.environ.get('API_ID', 36990318))
API_HASH = os.environ.get('API_HASH', '8aad28920c384ec588a66bb9e11dfe89')
SESSION_STRING = os.environ.get('SESSION_STRING', '')
FIREBASE_URL = os.environ.get(
    'FIREBASE_URL',
    'https://pulse-of-the-sky-zaporizhzhia-default-rtdb.europe-west1.firebasedatabase.app'
)

CHANNELS = ['eyes_everywhere_ua']
LOCATIONS_FILE = 'locations_zp.json'
STATE_FILE = 'radar_state.json'
WEB_PORT = int(os.environ.get('PORT', 8000))

MAX_ACTIVE_TARGETS = 60
MAX_FEED_ITEMS = 150
FEED_CLEANUP_THRESHOLD = 60
FEED_MAX_AGE_SEC = 1800
CLEANUP_INTERVAL_SEC = 25

DEFAULT_LOCATIONS = {
    "запоріжжя": [47.8388, 35.1396],
    "зп": [47.8388, 35.1396],
    "місто": [47.8388, 35.1396],
    "центр": [47.8388, 35.1396],
    "хортиця": [47.8250, 35.0750],
    "бабурка": [47.8120, 35.0350],
    "кічкас": [47.8825, 35.1610],
    "космос": [47.7850, 35.1850],
    "космічна": [47.7820, 35.1890],
    "малина": [47.7790, 35.1760],
    "піски": [47.7720, 35.1580],
    "осипенківський": [47.8750, 35.0450],
    "бородінський": [47.8880, 35.0680],
    "шевченківський": [47.8350, 35.2150],
    "шевченківська": [47.8350, 35.2150],
    "олександрівський": [47.8150, 35.1750],
    "вознесенівський": [47.8388, 35.1396],
    "комунарський": [47.7850, 35.1850],
    "заводський": [47.8825, 35.1610],
    "хортицький": [47.8120, 35.0350],
    "дніпрогес": [47.8692, 35.0875],
    "смоляне": [47.7920, 35.0180],
    "макрянка": [47.7680, 35.2150],
    "максимівка": [47.9280, 35.5820],
    "зоря": [47.8950, 34.9620],
    "токмаківка": [47.6980, 35.4780],
    "тарасівка": [47.7340, 35.5650],
    "долинське": [47.6540, 35.3420],
    "червонодніпровка": [47.4120, 35.2450],
    "жданівський": [47.6280, 35.4320],
    "кушугум": [47.6750, 35.2120],
    "балабине": [47.7445, 35.2210],
    "малокатерінівка": [47.6580, 35.2420],
    "мала катеринівка": [47.6580, 35.2420],
    "григорівка": [47.6940, 35.3514],
    "григорівська": [47.6940, 35.3514],
    "комишуваха": [47.7167, 35.3583],
    "новоолександрівка": [47.7520, 35.3490],
    "степногірськ": [47.5892, 35.3611],
    "степне": [47.5714, 35.3658],
    "приморське": [47.6190, 35.2910],
    "кам'янське": [47.5410, 35.3730],
    "п'ятихатки": [47.5080, 35.4560],
    "оріхів": [47.5667, 35.7833],
    "мала токомачка": [47.5350, 35.8920],
    "роботине": [47.4480, 35.8380],
    "вербове": [47.4280, 35.9920],
    "гуляйполе": [47.6610, 36.2650],
    "залізничне": [47.6480, 36.1650],
    "пологи": [47.4760, 36.2540],
    "токмак": [47.2478, 35.7022],
    "молочанськ": [47.2060, 35.5950],
    "василівка": [47.4367, 35.2800],
    "дніпрорудне": [47.3766, 34.9781],
    "енергодар": [47.4989, 34.6558],
    "кам'янка-дніпровська": [47.4820, 34.4150],
    "мелітополь": [46.8489, 35.3653],
    "якимівка": [46.6960, 35.1580],
    "кирилівка": [46.3730, 35.3680],
    "бердянськ": [46.7556, 36.7889],
    "приморськ": [46.7250, 36.3530],
    "більмак": [47.3580, 36.6470],
    "розівка": [47.3890, 37.0680],
    "покровське": [47.7192, 35.5125],
    "таврійське": [47.6657, 35.7061],
    "запасне": [47.6485, 35.5339],
    "вільнянськ": [47.9430, 35.4320],
    "новомиколаївка": [47.9760, 35.9080],
    "тернувате": [47.8280, 36.1280],
    "широке": [47.9050, 34.9580],
    "біленьке": [47.6250, 35.0480],
    "розумівка": [47.7480, 35.1280],
    "нікополь": [47.5710, 34.3960],
    "марганець": [47.6450, 34.6250],
    "покров": [47.6530, 34.0840],
    "кривий ріг": [47.9105, 33.3918],
    "дніпро": [48.4647, 35.0462],
    "синельникове": [48.3180, 35.5120],
    "павлоград": [48.5340, 35.8710],
    "херсонщина": [46.6354, 32.6169],
    "північ": [48.0500, 35.1800],
    "південь": [47.3800, 35.2500],
    "схід": [47.7800, 35.9500],
    "захід": [47.7500, 34.5500]
}

STOP_PLACE_WORDS = {
    "увага", "загроза", "курс", "напрямок", "район", "область", "пуски",
    "ракета", "ракети", "дрон", "дрони", "бпла", "шахед", "шахеди",
    "реактив", "реактивний", "реактивні", "реактивка", "каб", "рсзо", "арта", "борт",
    "мінус", "мінусяра", "відбій", "впало", "впали", "приліт", "прильоти", "вибух",
    "зміна", "вектор", "маневр", "маневрує", "маневрують", "кружляє", "кружляють", "чисто",
    "загальна", "один", "два", "три", "вздовж", "перетину", "фіксація", "фіксацією",
    "повертає", "повертають", "рух", "летить", "летять", "йде", "йдуть",
    "почули", "кільце", "кільцева", "траса", "атакою", "бік", "над", "під", "вище", "нижче",
    "повз", "відповідь", "цілі", "ціль", "ймовірно"
}

IGNORE_FIX_PATTERNS = [
    "проблема з фіксацією",
    "проблеми з фіксацією",
    "проблема фіксації",
    "проблеми фіксації",
    "немає фіксації",
    "погана фіксація"
]

DISMISS_WORDS = [
    "впало", "впали", "впав", "приліт", "прильоти", "вибух", "вибухи",
    "не фіксується", "не фіксуються", "не фіксуєм", "не фіксувалось", "не бачимо",
    "почули", "мінусяра", "мінус", "збито",
    "зник", "зникла", "зникло", "зникли",
    "ліквідовано", "подавлено", "локаційно втрач", "відбій", "чисто"
]

ORBIT_WORDS = [
    "кружляє", "кружляють", "крутиться", "крутяться",
    "накручує", "круги", "барражує", "висить", "завис",
    "маневрує", "маневрують", "маневр", "слідкує", "розвідує"
]

RETURN_WORDS = [
    "відворот", "відвертає", "повертає", "повертають",
    "назад", "повертається", "на аеродром", "на базу", "у бік моря", "до моря"
]

THREATS_DICT = {
    "jet_uav": {"name": "Реактивний БпЛА", "speed": 550, "ttl": 300, "keywords": ["реактив", "реактивн", "ректив", "реактивка", "герань-3", "реактивна ціль", "швидкісний бпла"]},
    "shahed": {"name": "Шахед", "speed": 185, "ttl": 1500, "keywords": ["шахед", "герань", "мопед", "балалайка", "shahed", "шахеди"]},
    "fpv": {"name": "FPV-дрон", "speed": 95, "ttl": 420, "keywords": ["fpv", "фпв", "камікадзе", "коптер"]},
    "recon_uav": {"name": "Розвідувальний БпЛА", "speed": 110, "ttl": 1500, "keywords": ["розвідник", "розвідувальний", "орлан", "зала", "zala", "supercam", "суперкам", "мерлін", "крило"]},
    "banderol": {"name": "Бандероль", "speed": 220, "ttl": 1200, "keywords": ["бандероль", "бандеролька"]},
    "molniya": {"name": "БпЛА Молнія", "speed": 120, "ttl": 720, "keywords": ["молнія", "блискавка"]},
    "lancet": {"name": "Ланцет", "speed": 110, "ttl": 540, "keywords": ["ланцет", "lancet"]},
    "unknown_uav": {"name": "Невідомий БпЛА", "speed": 140, "ttl": 1200, "keywords": ["невідомий бпла", "неустановлений бпла", "неопізнаний бпла", "бпла", "бплa", "дрон", "дрони"]},
    "kab": {"name": "КАБ", "speed": 850, "ttl": 300, "keywords": ["каб", "уаб", "фаб", "умпк", "пуск каб", "пуски каб", "каби"]},
    "su34": {"name": "Су-34", "speed": 1150, "ttl": 540, "keywords": ["су-34", "су34", "su-34"]},
    "su35": {"name": "Су-35", "speed": 1350, "ttl": 540, "keywords": ["су-35", "су35", "su-35"]},
    "su30": {"name": "Су-30", "speed": 1250, "ttl": 540, "keywords": ["су-30", "су30", "su-30"]},
    "su57": {"name": "Су-57", "speed": 1450, "ttl": 540, "keywords": ["су-57", "су57", "su-57"]},
    "unknown_aircraft": {"name": "Авіація", "speed": 1050, "ttl": 540, "keywords": ["борт", "авіація", "тактична авіація", "невідомий борт", "винищувач"]},
    "cruise_missile": {"name": "Ракета", "speed": 850, "ttl": 480, "keywords": ["крилата", "х-101", "х-59", "х-69", "калібр", "іскандер-к", "ракета", "ракети"]},
    "ballistic": {"name": "Балістика", "speed": 3200, "ttl": 300, "keywords": ["балістика", "балістична", "іскандер-м", "с-300", "с-400", "кинджал"]},
    "mlrs": {"name": "РСЗВ", "speed": 1500, "ttl": 240, "keywords": ["рсзв", "град", "смерч", "ураган", "торнадо"]},
    "artillery": {"name": "Артилерія", "speed": 1200, "ttl": 240, "keywords": ["арта", "артилерія", "обстріл", "прильоти", "ствольна"]}
}

def load_locations():
    if os.path.exists(LOCATIONS_FILE):
        try:
            with open(LOCATIONS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict) and data:
                    clean = {k.lower(): v for k, v in data.items() if k.lower() not in STOP_PLACE_WORDS}
                    for k, v in DEFAULT_LOCATIONS.items():
                        clean.setdefault(k, v)
                    return clean
        except Exception:
            pass
    save_locations(DEFAULT_LOCATIONS)
    return dict(DEFAULT_LOCATIONS)

def save_locations(loc_dict):
    try:
        with open(LOCATIONS_FILE, 'w', encoding='utf-8') as f:
            json.dump(loc_dict, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

LOCATIONS = load_locations()
active_targets = {}
msg_to_target = {}
recent_messages = []
tg_msg_cache = {}
_geocode_inflight = set()
_state_lock = threading.Lock()

def background_geocode(place_name):
    key = place_name.strip().lower()
    if len(key) < 3 or key in STOP_PLACE_WORDS or key in LOCATIONS or key in _geocode_inflight:
        return
    _geocode_inflight.add(key)
    try:
        params = urllib.parse.urlencode({
            "q": f"{place_name}, Запорізька область, Україна",
            "format": "json",
            "limit": 1,
            "countrycodes": "ua"
        })
        url = f"https://nominatim.openstreetmap.org/search?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "PulseSkyZaporizhzhia/8.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            results = json.loads(resp.read().decode("utf-8"))
            if results:
                coords = [round(float(results[0]["lat"]), 5), round(float(results[0]["lon"]), 5)]
                LOCATIONS[key] = coords
                save_locations(LOCATIONS)
                print(f"[GEO] Додано точку: {key} -> {coords}")
    except Exception:
        pass
    finally:
        _geocode_inflight.discard(key)

def normalize_place_token(word):
    w = word.lower().strip(".,!?:;\"'()[]{}")
    if w in LOCATIONS:
        return w
    if len(w) >= 5:
        for loc_key in LOCATIONS.keys():
            if len(loc_key) >= 5:
                min_len = min(len(w), len(loc_key)) - 1
                if min_len >= 4 and w[:min_len] == loc_key[:min_len]:
                    return loc_key
    return None

def extract_locations_ordered(text):
    text_lower = text.lower()
    found_locs = []

    for loc_name, coords in LOCATIONS.items():
        if loc_name in STOP_PLACE_WORDS:
            continue
        for match in re.finditer(r'(?<!\w)' + re.escape(loc_name) + r'(?!\w)', text_lower):
            found_locs.append((match.start(), len(loc_name), loc_name, coords))

    for m in re.finditer(r'[а-яіїєґ\'\-]{4,}', text_lower):
        token = m.group(0)
        if token in STOP_PLACE_WORDS:
            continue
        norm = normalize_place_token(token)
        if norm and norm in LOCATIONS:
            found_locs.append((m.start(), len(token), norm, LOCATIONS[norm]))

    found_locs.sort(key=lambda x: (x[0], -x[1]))
    clean_locs = []
    last_end = -1
    for start, length, name, coords in found_locs:
        if start >= last_end:
            if not clean_locs or clean_locs[-1][0] != name:
                clean_locs.append((name, coords))
            last_end = start + length

    for m in re.finditer(r'\b([А-ЯІЇЄҐ][а-яіїєґ\'\-]{3,})\b', text):
        cand = m.group(1)
        if cand.lower() not in STOP_PLACE_WORDS and cand.lower() not in LOCATIONS:
            threading.Thread(target=background_geocode, args=(cand,), daemon=True).start()

    return clean_locs

def detect_threat(text):
    text_lower = text.lower()
    priority_order = [
        "jet_uav", "shahed", "fpv", "recon_uav", "banderol", "molniya", "lancet",
        "kab", "su34", "su35", "su30", "su57", "cruise_missile", "ballistic",
        "mlrs", "artillery", "unknown_aircraft", "unknown_uav"
    ]
    for t_key in priority_order:
        for kw in THREATS_DICT[t_key]["keywords"]:
            if kw in text_lower:
                return t_key
    return None

def split_distinct_threats(text):
    parts = re.split(
        r'(?=(?:реактивн|ректив|реактив|шахед|бпла|fpv|фпв|каб|ракет|балістик)\b)',
        text,
        flags=re.IGNORECASE
    )
    cleaned = [p.strip(" ,.-—\n") for p in parts if p.strip(" ,.-—\n")]
    return cleaned if len(cleaned) > 1 else [text.strip()]

def add_message_to_history(msg_id, reply_id, text, channel_title):
    tg_msg_cache[msg_id] = {"text": text, "reply_id": reply_id}
    if len(tg_msg_cache) > 400:
        for k in list(tg_msg_cache.keys())[:-400]:
            tg_msg_cache.pop(k, None)

    now_ts = int(time.time())
    fresh = [m for m in recent_messages if (now_ts - int(m.get("timestamp", 0))) <= FEED_MAX_AGE_SEC]
    if len(fresh) >= FEED_CLEANUP_THRESHOLD:
        fresh = fresh[-35:]
    fresh.append({
        "id": f"msg_{msg_id}_{now_ts}",
        "channel": channel_title,
        "text": text[:450],
        "timestamp": now_ts,
        "time_str": datetime.now().strftime("%H:%M:%S")
    })
    recent_messages[:] = fresh[-MAX_FEED_ITEMS:]

def sync_firebase(payload):
    if not FIREBASE_URL:
        return
    try:
        requests.put(f"{FIREBASE_URL}/radar.json", json=payload, timeout=4)
    except Exception:
        pass

def prune_expired_targets():
    now = time.time()
    expired = [tid for tid, t in active_targets.items() if now - t["updated_at"] > t.get("ttl", 900)]
    for tid in expired:
        del active_targets[tid]
    return bool(expired)

def build_payload():
    with _state_lock:
        prune_expired_targets()
        now = time.time()

        if len(active_targets) > MAX_ACTIVE_TARGETS:
            sorted_ids = sorted(active_targets.keys(), key=lambda k: active_targets[k]["updated_at"])
            for tid in sorted_ids[:len(active_targets) - MAX_ACTIVE_TARGETS]:
                del active_targets[tid]

        recent_messages[:] = [m for m in recent_messages if (int(now) - int(m.get("timestamp", 0))) <= FEED_MAX_AGE_SEC]

        return {
            "updated": datetime.now().strftime("%H:%M:%S"),
            "targets": list(active_targets.values()),
            "messages": list(reversed(recent_messages))
        }

def save_state():
    payload = build_payload()
    try:
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[ERR] Запис {STATE_FILE}: {e}")

    threading.Thread(target=sync_firebase, args=(payload,), daemon=True).start()
    return payload

def resolve_reply_chain(reply_id, direct_reply_text=""):
    visited = set()
    cur_id = reply_id
    found_tid = None
    found_threat = detect_threat(direct_reply_text) if direct_reply_text else None
    chain_locs = extract_locations_ordered(direct_reply_text) if direct_reply_text else []

    while cur_id and cur_id not in visited and len(visited) < 8:
        visited.add(cur_id)
        if not found_tid and cur_id in msg_to_target:
            cand_tid = msg_to_target[cur_id]
            if cand_tid in active_targets:
                found_tid = cand_tid
                if not found_threat:
                    found_threat = active_targets[cand_tid].get("type")

        cached = tg_msg_cache.get(cur_id)
        if cached:
            c_text = cached.get("text", "")
            if not found_threat:
                t = detect_threat(c_text)
                if t:
                    found_threat = t
            if not chain_locs:
                chain_locs = extract_locations_ordered(c_text)
            cur_id = cached.get("reply_id")
        else:
            break

    return found_tid, found_threat, chain_locs

def dismiss_targets_by_context(parent_tid, threat_type, locs, full_text_lower):
    removed_any = False
    if parent_tid and parent_tid in active_targets:
        active_targets.pop(parent_tid)
        removed_any = True

    place_names = {name for name, _ in locs}
    for tid in list(active_targets.keys()):
        t = active_targets[tid]
        t_type = t.get("type")
        t_places = {t.get("from_name"), t.get("to_name")}
        if (threat_type and t_type == threat_type and (not place_names or (t_places & place_names))) or ("вибух" in full_text_lower and t_type == "jet_uav"):
            active_targets.pop(tid)
            removed_any = True
            break

    if not removed_any and place_names:
        for tid in list(active_targets.keys()):
            t = active_targets[tid]
            if {t.get("from_name"), t.get("to_name")} & place_names:
                active_targets.pop(tid)
                removed_any = True
                break

    return removed_any

def upsert_block(block_text, full_text_lower, msg_id, parent_tid, chain_threat, chain_locs, fallback_threat):
    b_low = block_text.lower()
    is_dismiss = any(w in b_low for w in DISMISS_WORDS)
    is_orbiting = any(w in b_low for w in ORBIT_WORDS)
    is_returning = any(w in b_low for w in RETURN_WORDS)

    locs = extract_locations_ordered(block_text)
    explicit_threat = detect_threat(block_text)
    threat_type = explicit_threat or chain_threat or fallback_threat or ("unknown_uav" if locs else None)

    if is_dismiss and not is_orbiting:
        dismissed = dismiss_targets_by_context(parent_tid, threat_type, locs, full_text_lower)
        if dismissed:
            print(f"[-] Знято ціль: {block_text[:80]}")
        return explicit_threat

    if not threat_type and not locs:
        return None

    t_key = threat_type or "unknown_uav"
    cfg = THREATS_DICT.get(t_key, THREATS_DICT["unknown_uav"])

    if parent_tid and parent_tid in active_targets and not explicit_threat:
        t_data = active_targets[parent_tid]
        if t_data.get("type") == "jet_uav" or t_key == "jet_uav":
            t_key = "jet_uav"
            cfg = THREATS_DICT["jet_uav"]

        if locs:
            dest = locs[-1]
            prev_to_name = t_data.get("to_name")
            prev_to_coords = t_data.get("to_coords")
            if prev_to_coords and prev_to_name and prev_to_name != dest[0]:
                t_data["from_name"] = prev_to_name
                t_data["from_coords"] = prev_to_coords
            t_data["to_name"] = dest[0]
            t_data["to_coords"] = dest[1]

        t_data["type"] = t_key
        t_data["name"] = cfg["name"]
        t_data["speed"] = cfg["speed"]
        t_data["orbiting"] = bool(is_orbiting)
        t_data["ttl"] = 240 if is_returning else cfg["ttl"]
        t_data["updated_at"] = time.time()
        t_data["updated_str"] = datetime.now().strftime("%H:%M:%S")
        msg_to_target[msg_id] = parent_tid
        print(f"[~] Оновлено по reply: {cfg['name']} | {t_data['from_name']} -> {t_data['to_name']}")
        return t_key

    if len(locs) >= 2:
        from_loc, to_loc = locs[0], locs[-1]
    elif len(locs) == 1:
        if is_orbiting:
            from_loc = locs[0]
            to_loc = locs[0]
        elif is_returning:
            from_loc = locs[0]
            to_loc = ("мелітополь (відворот)", LOCATIONS.get("мелітополь", [46.8489, 35.3653]))
        elif chain_locs and chain_locs[0][0] != locs[0][0]:
            from_loc = chain_locs[0]
            to_loc = locs[0]
        else:
            from_loc = ("південний напрямок", [47.5236, 35.5881])
            to_loc = locs[0]
    else:
        from_loc = ("південний напрямок", [47.5236, 35.5881])
        to_loc = ("уточнюється напрямок", from_loc[1])

    for tid, t_data in active_targets.items():
        if t_data.get("type") == t_key and (t_data.get("to_name") == to_loc[0] or t_data.get("from_name") == from_loc[0]):
            t_data["from_name"] = from_loc[0]
            t_data["from_coords"] = from_loc[1]
            t_data["to_name"] = to_loc[0]
            t_data["to_coords"] = to_loc[1]
            t_data["orbiting"] = bool(is_orbiting)
            t_data["ttl"] = 240 if is_returning else cfg["ttl"]
            t_data["updated_at"] = time.time()
            t_data["updated_str"] = datetime.now().strftime("%H:%M:%S")
            msg_to_target[msg_id] = tid
            print(f"[~] Оновлено ціль: {cfg['name']} | {from_loc[0]} -> {to_loc[0]}")
            return t_key

    unique_idx = int(time.time() * 1000) % 100000
    new_id = f"target_{msg_id}_{unique_idx}"
    active_targets[new_id] = {
        "id": new_id,
        "type": t_key,
        "name": cfg["name"],
        "speed": cfg["speed"],
        "ttl": 240 if is_returning else cfg["ttl"],
        "orbiting": bool(is_orbiting),
        "from_name": from_loc[0],
        "from_coords": from_loc[1],
        "to_name": to_loc[0],
        "to_coords": to_loc[1],
        "updated_at": time.time(),
        "updated_str": datetime.now().strftime("%H:%M:%S")
    }
    msg_to_target[msg_id] = new_id
    print(f"[+] Додано ціль: {cfg['name']} | {from_loc[0]} -> {to_loc[0]}")
    return t_key

class RadarHTTPHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.dirname(os.path.abspath(__file__)), **kwargs)

    def do_GET(self):
        if self.path.startswith('/api/state'):
            payload = build_payload()
            body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, format, *args):
        if len(args) >= 2 and str(args[1]) in ('200', '304', '404'):
            return
        super().log_message(format, *args)

def start_http_server():
    server = ThreadingHTTPServer(('0.0.0.0', WEB_PORT), RadarHTTPHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"[WEB] Радар запущено на порту {WEB_PORT}")

def periodic_cleanup_loop():
    while True:
        time.sleep(CLEANUP_INTERVAL_SEC)
        save_state()

session = StringSession(SESSION_STRING) if SESSION_STRING else 'radar_session'
client = TelegramClient(session, API_ID, API_HASH)

@client.on(events.NewMessage(chats=CHANNELS))
async def handler(event):
    text = event.raw_text
    if not text:
        return

    msg_id = event.id
    reply_id = event.reply_to_msg_id
    text_lower = text.lower()
    channel_title = getattr(event.chat, 'title', None) or 'Пульс неба'

    print(f"[TG] ({channel_title}) {text.replace(chr(10), ' ')[:180]}")

    if any(pat in text_lower for pat in IGNORE_FIX_PATTERNS):
        return

    with _state_lock:
        add_message_to_history(msg_id, reply_id, text, channel_title)

    direct_reply_text = ""
    if reply_id:
        if reply_id in tg_msg_cache:
            direct_reply_text = tg_msg_cache[reply_id].get("text", "")
        else:
            try:
                rep_obj = await event.get_reply_message()
                if rep_obj and rep_obj.raw_text:
                    direct_reply_text = rep_obj.raw_text
                    tg_msg_cache[reply_id] = {
                        "text": direct_reply_text,
                        "reply_id": rep_obj.reply_to_msg_id
                    }
            except Exception:
                pass

    with _state_lock:
        parent_tid, chain_threat, chain_locs = resolve_reply_chain(reply_id, direct_reply_text)
        blocks = split_distinct_threats(text)
        last_threat = None

        for block in blocks:
            detected = upsert_block(
                block, text_lower, msg_id, parent_tid, chain_threat, chain_locs, last_threat
            )
            if detected:
                last_threat = detected

    save_state()

async def warmup_recent_messages():
    try:
        async for m in client.iter_messages(CHANNELS[0], limit=40):
            if m and m.id and m.raw_text:
                tg_msg_cache[m.id] = {
                    "text": m.raw_text,
                    "reply_id": m.reply_to_msg_id
                }
        print(f"[INFO] Завантажено {len(tg_msg_cache)} попередніх повідомлень для контексту.")
    except Exception as e:
        print(f"[INFO] Прогрів історії: {e}")

async def main():
    save_state()
    start_http_server()
    threading.Thread(target=periodic_cleanup_loop, daemon=True).start()
    print(f"[TG] Канал: {CHANNELS[0]} | Локацій: {len(LOCATIONS)} | Запуск...")
    await client.start()
    await warmup_recent_messages()
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
