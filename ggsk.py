#!/usr/bin/env python3

import os
import sys
import re
import ssl
import json
import time
import uuid
import hmac
import base64
import random
import hashlib
import asyncio
import socket
import struct
import threading
import traceback
import binascii
import math
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import aiohttp
import requests
import urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

import asyncio
import functools
from asyncio import selector_events

if not hasattr(asyncio, "to_thread"):
    async def to_thread(func, /, *args, **kwargs):
        loop = asyncio.get_running_loop()
        call = functools.partial(func, *args, **kwargs)
        return await loop.run_in_executor(None, call)

    asyncio.to_thread = to_thread

# Python < 3.11 Compatibility for Google Cloud Shell (sock_sendto & sock_recvfrom patch)
if not hasattr(selector_events.BaseSelectorEventLoop, "sock_sendto"):
    async def _sock_sendto(self, sock, data, address):
        try:
            return sock.sendto(data, address)
        except (BlockingIOError, InterruptedError):
            pass
        fut = self.create_future()
        fd = sock.fileno()

        def _sock_sendto_cb():
            try:
                n = sock.sendto(data, address)
            except (BlockingIOError, InterruptedError):
                pass
            except Exception as exc:
                fut.set_exception(exc)
            else:
                fut.set_result(n)
            finally:
                self.remove_writer(fd)

        def _cleanup(f):
            if f.cancelled():
                try:
                    self.remove_writer(fd)
                except Exception:
                    pass

        fut.add_done_callback(_cleanup)
        self.add_writer(fd, _sock_sendto_cb)
        return await fut

    selector_events.BaseSelectorEventLoop.sock_sendto = _sock_sendto

if not hasattr(selector_events.BaseSelectorEventLoop, "sock_recvfrom"):
    async def _sock_recvfrom(self, sock, bufsize):
        try:
            return sock.recvfrom(bufsize)
        except (BlockingIOError, InterruptedError):
            pass
        fut = self.create_future()
        fd = sock.fileno()

        def _sock_recvfrom_cb():
            try:
                res = sock.recvfrom(bufsize)
            except (BlockingIOError, InterruptedError):
                pass
            except Exception as exc:
                fut.set_exception(exc)
            else:
                fut.set_result(res)
            finally:
                self.remove_reader(fd)

        def _cleanup(f):
            if f.cancelled():
                try:
                    self.remove_reader(fd)
                except Exception:
                    pass

        fut.add_done_callback(_cleanup)
        self.add_reader(fd, _sock_recvfrom_cb)
        return await fut

    selector_events.BaseSelectorEventLoop.sock_recvfrom = _sock_recvfrom


urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    from protobuf_decoder.protobuf_decoder import Parser
    HAS_PARSER = True
except ImportError:
    HAS_PARSER = False
    Parser = None

REGION_LIST = ["IND", "ID", "TH", "ME", "EUROPE", "VN", "BD", "PK", "TW", "RU", "NA", "SAC", "BR", "SG", "US"]

REGION_LANG = {
    "ME": "ar", "IND": "hi", "ID": "id", "VN": "vi", "TH": "th",
    "BD": "bn", "PK": "ur", "TW": "zh", "EUROPE": "fr", "RU": "ru",
    "NA": "na", "SAC": "es", "BR": "pt", "SG": "ms", "US": "us",
}

REGION_GROUP = {
    "IND": "IND",
    "BR": "AMERICA", "US": "AMERICA", "NA": "AMERICA", "SAC": "AMERICA",
    "ID": "OTHERS", "TH": "OTHERS", "ME": "OTHERS", "EUROPE": "OTHERS",
    "VN": "OTHERS", "BD": "OTHERS", "PK": "OTHERS", "TW": "OTHERS",
    "RU": "OTHERS", "SG": "OTHERS",
}

REGION_URLS = {
    "IND": {"server": "https://loginbp.ppmainecoonghj.com/", "client": "https://client.ind.freefiremobile.com/"},
    "AMERICA": {"server": "https://loginbp.ppmainecoonghj.com/", "client": "https://client.us.freefiremobile.com/"},
    "OTHERS": {"server": "https://loginbp.ppmainecoonghj.com/", "client": "https://clientbp.ppmainecoonghj.com/"},
}

APP_ID = 100067
CLIENT_TYPE = 2
SOURCE = 2
SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
PASSWORD_RAW = "Eren"
PASSWORD = hashlib.sha256(PASSWORD_RAW.encode()).hexdigest().upper()

GARENA_BASE = "https://100067.connect.garena.com/api/v2/oauth"
REGISTER_URL = f"{GARENA_BASE}/guest:register"
GRANT_URL = f"{GARENA_BASE}/guest/token:grant"
DATADOME_URL = "https://datadome.garena.com/js/"
VER_URL_BASE = "https://version.ggwhitehawk.com/live/ver.php"
PLAYSTORE_URL = "https://play.google.com/store/apps/details?id=com.dts.freefireth&hl=en&gl=US"

MAX_WORKERS = 10
MIN_REGISTER_INTERVAL = 1.0
REGISTER_BACKOFF_START = 10.0
REGISTER_BACKOFF_MAX = 60.0
REGISTER_MAX_RETRIES = 6
DATADOME_MAX_RETRIES = 4
VER_MAX_ATTEMPTS = 3



USER_AGENT_MSDK = "GarenaMSDK/4.0.44(V2538 ;Android 16;en;US;app 1.132.1 2019121227;)"
USER_AGENT_UNITY = "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
USER_AGENT_WEB = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

SESSION_HASH = "1ac4b80ecf0478a44203bf8fac6120f5"


ACCOUNTS_FILE = "squad_accounts.json"
CLAN_TRACKER_FILE = "clan_tracker.json"
UDP_LOG_FILE = "udp_logs.txt"
GLORY_HISTORY_FILE = "glory_history.json"
CLAN_INFO_CACHE_FILE = "clan_info_cache.json"
JOIN_HISTORY_FILE = "join_history.json"
PACKET_CAPTURE_FILE = "packet_capture.jsonl"
CAPTURE_CMDS = {448, 449, 100, 101}

# ─────────────────────────────────────────────────────────────────────────
# ENEMY-CHASE TUNING
# ─────────────────────────────────────────────────────────────────────────
CHASE_ENEMIES     = True        # master switch: every bot dashes at nearest enemy
CHASE_STOP_DIST   = 150.0       # stop / hold when this close (in-game units)
CHASE_MAX_AGE     = 3.0         # seconds; ignore enemy positions older than this
CHASE_MAX_DIST    = 500000.0    # ignore enemies farther than this
CHASE_DASH        = True        # True = full dash toward enemy (move_state=20)
CHASE_Y_LERP      = 0.5         # blend factor for y toward enemy

def load_join_history():
    return _load_json_dict(JOIN_HISTORY_FILE)


def save_join_history(history):
    with _file_lock:
        with open(JOIN_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)

def load_clan_info_cache():
    return _load_json_dict(CLAN_INFO_CACHE_FILE)

def save_clan_info_cache(cache):
    with _file_lock:
        with open(CLAN_INFO_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, ensure_ascii=False)

def get_clan_name(clan_id):
    cache = load_clan_info_cache()
    entry = cache.get(str(clan_id))
    return entry.get("clan_name") if entry else None

def set_clan_name(clan_id, clan_name):
    cache = load_clan_info_cache()
    cache[str(clan_id)] = {
        "clan_name": clan_name,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_clan_info_cache(cache)

REGION = "BD"
LANG_CODE = "bn"
SERVER_URL = "https://loginbp.ppmainecoonghj.com/"
CLIENT_URL = "https://clientbp.ppmainecoonghj.com/"

TOTAL_ACCOUNTS = 4
SETTLE_AFTER_ALL_JOIN = 1.5
SQUAD_PLAYERS = 4
SQUAD_TIMEOUT = 1500
UDP_SILENCE_TIMEOUT = 10        # no UDP packet at all for this many seconds -> close UDP, start next match
JOIN_MAX_RETRIES = 2            # squad join (TCP): re-connect + re-send join this many times
JOIN_CONFIRM_WAIT = 6.0         # seconds to wait for GROUP/JOIN_NTF before a join retry
JOIN_FINISH_RETRIES = 2         # UDP: re-send PREPARE+POST this many times if no JOIN_MATCH_FINISHED
JOIN_FINISH_WAIT = 4.0          # seconds between those UDP retries
ROAM_WP_MIN = 40000.0           # random waypoint distance (no zone known): 40 m ..
ROAM_WP_MAX = 150000.0          #                                           .. 150 m
AIR_MODE_MIN_Y = 150000         # real plane/parachute altitude is >330000; "Peak" round's tall ground
                                 # platform sits at ~68800 — must stay well below this so it's never
                                 # mistaken for free-fall (old threshold was 60000, too low)
STUCK_WINDOW = 3.0              # seconds the server position must stay (almost) the same -> stuck
STUCK_MIN_MOVE = 2000.0         # less than 2 m moved in STUCK_WINDOW while dashing = stuck
IDENTITY_WAIT_MAX = 25.0        # max seconds a bot waits to learn its own player id before giving up guessing
CS_MODES = ("CS", "CS_RANKED")  # modes that have several rounds inside ONE match
CS_TOTAL_ROUNDS = 7             # CS match = 4 rounds -> every bot keeps its UDP alive until round 4 is over
CS_SILENCE_TIMEOUT = 10         # CS: the server can be quiet between rounds -> longer "no UDP packet" limit
CS_DEAD_IDLE = True             # CS: a dead bot keeps sending idle 2001 frames (like old.py) so it stays in the match
CS_DEAD_IDLE_EVERY = 0.5        # seconds between those idle frames
ZONE_ROAM_FRAC = 0.30           # CHASE off: roam only inside this fraction of the zone radius (= stay at the centre)
ZONE_BACK_FRAC = 0.55           # farther than this fraction from the centre -> walk straight back to the centre
ESCAPE_OFFSETS = (180, 90, -90, 135, -135, 45, -45, 0)   # back, side, side, back-diagonals, front-diagonals, front
ESCAPE_TRY_SEC = 1.1            # seconds every escape direction is tried
ESCAPE_OK_MOVE = 1500.0         # server position moved this much = this direction worked
ESCAPE_BACK_SEC = 1.6           # the FIRST escape try (straight back) is a bit longer than the others

# ---- jump / active skill / zone stand-off (all measured from the capture) ----
JUMP_EVERY = 1.0                # a jump every 1 s (set 0 to disable)
JUMP_H_VEL = 530                # capture: horizontal |vel| while jumping (x/z)
# capture jump, one entry per 100 ms tick: (height above ground, vel_y, physx_state, pose)
# pose=None -> normal ground pose (dash / stand).  Air = state 1 / pose 11, landing = state 1 / pose 0.
JUMP_PROFILE = [
    (223,  306, 1, 11), (478,  209, 1, 11), (636,  112, 1, 11), (699,   15, 1, 11),
    (666,  -82, 1, 11), (536, -179, 1, 11), (310, -276, 1, 11),
    (0,   -373, 1, 0),  (0,   -470, 0, None),
]
SKILL_ENABLED = True            # master switch for cmd 248 RUDP_USE_ACTIVE_SKILL (Homer drone)
SKILL_EVERY = 1.0               # retry interval: while the skill is READY (no cooldown) try a cast every 1 s
SKILL_COOLDOWN_SEC = 60.0       # after a SUCCESSFUL cast (538 drone created) this bot sends NO 248 for 20 s
SKILL_COOLDOWN_RESET_ON_ROUND = False   # CS: the fight phase of a new round clears the cooldown
ACTIVE_SKILL_ID = 5506          # skill id seen in the capture's 248 packets (change for another character)
FORCE_CHASE = False              # chase an enemy even while the zone is closing / we are far from the stand-off point
ZONE_SHRINK_MIN_DUR = 40.0      # capture: zone packets last 10 s (announce), 20 s (hold) and 70 s (real shrink)
ZONE_JUMP_DELAY = 13.0          # CS last-zone: naya centre aane ke itne second baad bot snap karega naye centre pe
ZONE_FAR_IGNORE = 150000.0      # zone centre farther than 150 m = next round's zone (we get teleported) -> don't run to it
CAPTURE_248_RAW = [             # raw varints of REAL 248 packets (decoded captures) - printed once in the log
    [16777217, 5506, 67896, 845, 236750, 697, 0, 151, 0],
    [16777217, 5506, 295255, 59676, 641766, 548, 676, 944, 0],
    [16777217, 5506, 2380104, 10742, 752703, 0, 0, 0, 0],
]
KNOWN_ACTIVE_SKILLS = (5506,)   # Homer (the ACTIVE skill). The equipped list [706, 5506, 4806, 4106] has the active one
                                # in the SECOND place (706 Maxim / 4806 Moco / 4106 Shirou are passives), so the
                                # list order says nothing; these ids are tried first.
SKILL_TRY_OTHER_IDS = False     # only the active skill (5506 Homer); 706/4806/4106 are passives
SKILL_AFTER_FIGHT_SEC = 1.5     # capture: skill used 0.6 .. 2.5 s after the fight phase starts (after the teleport)
SKILL_AFTER_SYNC_SEC = 2.0      # never send 248 within this time of a 144/145 (server just re-pinned our position)
SKILL_MAX_DIST = 90000.0       # Homer max distance = 100 m: only cast with an enemy at most this far (1 m = 1000)
DRONE_TARGET_MAX = 90000.0     # cmd 543: pick the enemy for the drone only if he is within 100 m of the drone
SKILL_NO_REPLY_SEC = 2.5        # no 250/538/823 this long after a 248 -> that id is wrong, try the next one
SKILL_GOOD = {"id": None, "variant": None}       # skill id the server accepted (shared by all bots of this process)
SKILL_RETRY_FAIL = 1.0          # after a 823 USE_ACTIVE_SKILL_FAIL retry (next candidate id) after this many seconds
CONFIRM_FORCE_SYNC = True       # answer server TELEPORT(145)/FORCE_SYNC(144) with cmd 146 like the capture client
ZONE_STANDOFF = 5000.0          # stay 5 m (1 m = 1000 units) short of the zone centre, never ON the centre
ZONE_STAND_ROAM = 3000.0        # tiny roam radius around that stand-off point
LAST_ZONE_HOLD = True           # LAST (very small) zone: chase OFF, go to the CURRENT zone centre, stand there and only jump
LAST_ZONE_MAX_R = 25000.0       # zone radius <= 25 m counts as the last zone (captures: 62 m -> 22 m)
LAST_ZONE_CENTER_TOL = 1000.0   # stand still while within 1 m of the centre, walk back when the centre moves farther
LAST_ZONE_JUMP = True           # keep jumping (in place) while holding the centre of the last zone

# ---- PARALLEL MATCH SYSTEM: TCP connect -> squad + start -> match data -> UDP runs in the BACKGROUND -> TCP closed
#      -> NEW_MATCH_DELAY -> TCP connect again (same accounts) -> next match ... (movement, Homer etc. run in every match) ----
PARALLELL = True                # True = parallel matches (every match keeps its UDP running) / False = old single-match flow
MATCH_TO_PLAY = 700              # how many matches this run starts in total (0 = unlimited). After that NO new match is
                                # found, the running ones play until they end and the script finishes when 0 UDP is left
MAX_MATCH = 50                   # max matches running at the same time. 5 running -> no new find; one ends (4) -> 1 new match
NEW_MATCH_DELAY = 2.0           # seconds between "TCP closed" and the next TCP connect (+ squad + start)
START_REPEAT_INTERVAL = 1.5     # parallel (CS / BR / DUO): master repeats START every N s until the match data arrives (0 = once)
PARALLEL_RELOGIN_SEC = 21600    # login the accounts again when the last login is older than this (jwt lifetime)
PARALLEL_EXIT_WHEN_DONE = True  # exit the script when MATCH_TO_PLAY matches were played and 0 UDP is active
MATCH_FIND_TIMEOUT = 100.0      # START was sent but no match data for this many seconds -> TCP reconnect, new squad, START again
TEAMCODE_TIMEOUT = 7.0        # the master gave no team code for this many seconds -> TCP reconnect, new squad
SQUAD_READY_TIMEOUT = 150.0     # squad never reached START (slaves could not join) for this long -> TCP reconnect, new squad
RECONNECT_ON_DISMISS = True      # GROUP/DISMISS_NTF after START and no match data -> TCP reconnect, new squad, all bots join, START again
DISMISS_GRACE = 5.0             # DISMISS_NTF seen AND START already sent: if NO MATCHMAKING/START_NTF within this many seconds -> reconnect

# ---- LOG FILES ON/OFF: on long runs they grow to 15-20 MB and every line = open + write (slows the device) ----
UDP_LOG_ENABLED = False         # udp_logs.txt          : False = NOTHING is written to the file (terminal output stays the same)
PACKET_CAPTURE_ENABLED = False  # packet_capture.jsonl  : False = no capture work and no file writes at all

# ---- TERMINAL OUTPUT: printing thousands of UDP/movement lines also slows the device ----
TERMINAL_PRINT = False          # True = print EVERY line (old behaviour). False = only "Active UDP / closed / total",
                                # match start/end, reconnects, errors and the lines that contain a TERMINAL_IMPORTANT word
TERMINAL_IMPORTANT = (          # (case-insensitive) a UDP/TCP log line is still shown when it contains one of these
    "err:", "error", "crash", "fail", "refused", "timeout", "not confirmed", "no team code", "cannot start",
    "start not sent", "start sent", "team_code=", "match info (", "udp connected", "udp closed", "match_end",
    "byebye", "match over", "wipeout", "quit", "dismiss_ntf", "ignoring old match", "no udp response", "matchmaking/start_ntf", "drone created", "USE_ACTIVE_SKILL", "DRONE HIT",
)

# ---- every setting above can be changed WITHOUT editing the code: bot_settings.json (created on first start) ----
SETTINGS_FILE = "bot_settings.json"
_SETTING_NAMES = (
    "CHASE_ENEMIES", "CHASE_STOP_DIST", "CHASE_MAX_DIST", "CHASE_DASH", "FORCE_CHASE",
    "JUMP_EVERY", "SKILL_ENABLED", "SKILL_EVERY", "SKILL_COOLDOWN_SEC", "SKILL_COOLDOWN_RESET_ON_ROUND",
    "SKILL_MAX_DIST", "DRONE_TARGET_MAX", "ACTIVE_SKILL_ID", "SKILL_AFTER_FIGHT_SEC",
    "ZONE_STANDOFF", "ZONE_STAND_ROAM", "LAST_ZONE_HOLD", "LAST_ZONE_MAX_R", "LAST_ZONE_CENTER_TOL",
    "LAST_ZONE_JUMP", "STUCK_WINDOW", "STUCK_MIN_MOVE", "UDP_SILENCE_TIMEOUT",
)


def _load_bot_settings():
    g = globals()
    try:
        if not os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({k: g[k] for k in _SETTING_NAMES}, f, indent=2)
            return
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        changed = []
        for k, v in data.items():
            if k not in _SETTING_NAMES:
                continue
            cur = g[k]
            if isinstance(cur, bool):
                ok = isinstance(v, bool)
            elif isinstance(cur, (int, float)):
                ok = isinstance(v, (int, float)) and not isinstance(v, bool)
                if ok:
                    v = type(cur)(v)
            else:
                ok = isinstance(v, type(cur))
            if ok:
                if v != cur:
                    changed.append(f"{k}={v}")
                g[k] = v
        if changed:
            print("bot_settings.json: " + ", ".join(changed), flush=True)
    except Exception as e:
        print(f"bot_settings.json ignored: {e!r}", flush=True)


_load_bot_settings()

_PLAY_VERSION = "2.133.18"
_OB_VERSION = "OB55"

HARDCODED_CONFIG = {
    "latest_release_version": "OB55",
    "remote_version": "2.133.18",
    "cdn_url": "https://dl-ind-production.freefiremobile.com/",
    "abhotupdate_cdn_url": "https://dl-ind-production.freefiremobile.com/",
    "client_ip": "49.15.84.6",
    "vercfg_sign": "c8e41b7a93f02d56e1a94c7b8203f5d1",
    "region": REGION,
    "lang": LANG_CODE,
    "country_code": REGION,
    "server_url": "https://loginbp.ppmainecoonghj.com/",
    "client_url": "https://clientbp.ppmainecoonghj.com/",
}

_print_lock = threading.Lock()
_file_lock = threading.Lock()
_gate_lock = threading.Lock()
_dd_lock = threading.Lock()
_count_lock = threading.Lock()

_last_register_time = 0.0
_start_time = time.time()
_total_target = 0
_success_count = 0
_failure_count = 0

_dd_session_cookie = None
_dd_expires_at = 0.0
_LOGIN_LOCKS = {}
_LOGIN_LOCKS_GUARD = threading.Lock()

def _login_lock_for(uid):
    with _LOGIN_LOCKS_GUARD:
        lk = _LOGIN_LOCKS.get(uid)
        if lk is None:
            lk = asyncio.Lock()
            _LOGIN_LOCKS[uid] = lk
        return lk


SYMBOLS = [
    "꧁", "꧂", "『", "』", "【", "】", "乂", "么", "メ", "ツ", "彡", "々", "〆", "๛",
    "✿", "❀", "✧", "✦", "★", "☆", "✪", "✯", "✰", "✮", "⚡", "☠", "☣", "☢",
    "♛", "♚", "♔", "♕", "♤", "♠", "♡", "♥", "♦", "♣", "∞", "✓", "✘", "☯",
    "卍", "۝", "༒", "༺", "༻", "⸸", "⌁", "ꨄ", "࿐", "ꪜ", "ꫂ",
]

R = "\033[0m"
B = "\033[1m"
D = "\033[2m"
GR = "\033[90m"
RD = "\033[91m"
GN = "\033[92m"
YL = "\033[93m"
BL = "\033[94m"
MG = "\033[95m"
CY = "\033[96m"
WH = "\033[97m"


def _tag(i, n):
    return f"{i:>2}/{n}"
def uleb_encode(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)

def crc7(buf):
    c = 0
    for b in buf:
        c = CRC7_TABLE[((2 * (c & 0xFF)) ^ (b & 0xFF)) & 0xFF] & 0x7F
    return c & 0x7F


def zigzag_encode(n):
    return uleb_encode((n << 1) ^ (n >> 63))



# ---- cmd 2001 settings (measured from the captured client->server 2001 frames) ----
# player_id is NOT fixed: it is derived from the server's cmd 101 (PLAYER_JOIN) packet,
# the entry whose user_id == our account_id (see dispatch_incoming -> state.set_identity).
# Capture example: 0x02000002 -> team = id >> 24 = 2, short id = id & 0xFF = 2
MOVE_HZ = 10.0                  # capture: one 2001 every ~100 ms
WALK_VEL = 358                  # capture: |vel| while walking (pose 0)
DASH_VEL = 501                  # capture: |vel| while dashing (pose 2)


async def build_movement_packet_2001(key_bytes, msg_key, player_state, x, y, z,
                                      tick, counter, move_state, account_uid,
                                      room_code, phase="game",
                                      rot=(0, 0, 0), tdir=None,
                                      vel=(0, 0, 0), aim_float=(0.0, 0.0, 0.0),
                                      ping=0, server_time=None):
    if server_time is None:
        server_time = tick if tick else 0

    x = max(-2_000_000_000, min(2_000_000_000, int(x)))
    y = max(-2_000_000_000, min(2_000_000_000, int(y)))
    z = max(-2_000_000_000, min(2_000_000_000, int(z)))

    pose = move_state if move_state in (0, 2, 8) else 0
    if move_state == 19:
        pose = 0
    elif move_state == 20:
        pose = 2

    if aim_float == (0.0, 0.0, 0.0) and rot != (0, 0, 0):
        rx, ry, rz = rot
        mag = math.sqrt(rx * rx + ry * ry + rz * rz)
        if mag > 0:
            aim_float = (rx / mag, ry / mag, rz / mag)

    if tdir is None:
        tdir = (0, 0)
        if rot != (0, 0, 0):
            rx, rz = rot[0], rot[2]
            mag = math.sqrt(rx * rx + rz * rz)
            if mag > 0:
                tdir = (int(rx / mag * 100), int(rz / mag * 100))

    body = build_player_state_upload(
        player_id=int(account_uid),
        pos=(x, y, z),
        rot=(int(rot[0]), int(rot[1]), int(rot[2])),
        tdir=(int(tdir[0]), int(tdir[1])),
        vel=(int(vel[0]), int(vel[1]), int(vel[2])),
        aim_float=(float(aim_float[0]), float(aim_float[1]), float(aim_float[2])),
        server_time=int(server_time) & 0xFFFFFFFF,
        physx_state=int(player_state) & 0xFF,
        physx_pose=pose & 0xFF,
        platform=0,
        low_grav=0,
        ping=int(ping) & 0xFFFFFFFF,
        jump=0,
        slide=0,
        custom=0,
    )

    # header field order is per session (capture: [0, 4, 1, 3]); take it from the mask
    layout = [0, 1, 3, 4]
    try:
        nr = (await layouts_from_mask(room_code))[1]
        if sorted(nr) == [0, 1, 3, 4]:
            layout = nr
    except Exception:
        pass
    hdr = await _build_state_header(msg_key, 2001, body, key_bytes, layout)
    return hdr + body

async def build_state_packet_2012(key_bytes, msg_key, players, tick):
    body = bytearray()
    body += struct.pack(">H", len(players))
    for pl in players:
        body.append(pl["short_id"] & 0xFF)
        _put_zigvarint(body, int(pl["pos"][0]))
        _put_zigvarint(body, int(pl["pos"][1]))
        _put_zigvarint(body, int(pl["pos"][2]))
        _put_zigvarint(body, int(pl.get("vel", (0, 0, 0))[0]))
        _put_zigvarint(body, int(pl.get("vel", (0, 0, 0))[1]))
        _put_zigvarint(body, int(pl.get("vel", (0, 0, 0))[2]))
        body.append(pl.get("yrot", 0) & 0xFF)
        body.append(pl.get("aim_y", 0) & 0xFF)
        body.append(pl.get("aim_xz", 0) & 0xFF)
        body.append(pl.get("physx_state", 0) & 0xFF)
        body.append(pl.get("physx_pose", 0) & 0xFF)
        _put_varint(body, int(pl.get("platform", 0)))
        body.append(pl.get("custom", 0) & 0xFF)
    body = bytes(body)
    layout = [0, 1, 3, 4]
    hdr = await _build_state_header(msg_key, 2012, body, key_bytes, layout)
    return hdr + body


async def build_state_packet_2014(key_bytes, msg_key, short_id, x, y, z, yrot):
    body = bytearray()
    body.append(short_id & 0xFF)
    _put_zigvarint(body, int(x))
    _put_zigvarint(body, int(y))
    _put_zigvarint(body, int(z))
    body.append(yrot & 0xFF)
    body = bytes(body)
    layout = [0, 1, 3, 4]
    hdr = await _build_state_header(msg_key, 2014, body, key_bytes, layout)
    return hdr + body


async def build_state_packet_2038(key_bytes, msg_key, player_state, x, y, z,
                                   tick, counter, move_state, account_uid):
    return await build_movement_packet_2001(
        key_bytes, msg_key, player_state, x, y, z,
        tick, counter, move_state, account_uid, 0, phase="game"
    )


async def build_state_packet_2054(key_bytes, msg_key, player_state, x, y, z,
                                   tick, counter, move_state, account_uid,
                                   league_rank=0, team_id=0):
    body = bytearray()
    _put_varint(body, int(account_uid))
    _put_zigvarint(body, int(x))
    _put_zigvarint(body, int(y))
    _put_zigvarint(body, int(z))
    _put_varint(body, int(player_state))
    body.append(0)
    _put_varint(body, 1)
    body += b"\x00\x00\x00\x00"
    _put_zigvarint(body, 500)
    body.append(0)
    _put_zigvarint(body, 500)
    body += b"\x00\x00"
    _put_varint(body, int(move_state))
    body += b"\x00\x00\x00"
    _put_varint(body, int(tick) & 0xFFFF)
    _put_varint(body, int(league_rank))
    body.append(team_id & 0xFF)
    body = bytes(body)
    layout = [0, 1, 3, 4]
    hdr = await _build_state_header(msg_key, 2054, body, key_bytes, layout)
    return hdr + body


async def build_packet_2000(key_bytes, msg_key, tick):
    body = bytearray()
    _put_varint(body, int(tick))
    body = bytes(body)
    layout = [0, 1, 3, 4]
    hdr = await _build_state_header(msg_key, 2000, body, key_bytes, layout)
    return hdr + body


async def build_packet_ping(key_bytes, msg_key, counter_bytes):
    body = counter_bytes
    layout = [0, 1, 3, 4]
    hdr = await _build_state_header(msg_key, 3, body, key_bytes, layout)
    return hdr + body


class RandomMover:
    """Walks/dashes like the captured client (10 Hz).
    Priority: stuck-escape > run into safe zone > chase nearest enemy (inside zone)
    > roam between random waypoints (inside the zone when known)."""

    def __init__(self, spawn_x=0, spawn_y=0, spawn_z=0,
                 yaw_jitter=1.5,
                 leash_radius=12000,
                 y_jitter=0):
        self.x = float(spawn_x)
        self.y = float(spawn_y)
        self.z = float(spawn_z)
        self.spawn = (float(spawn_x), float(spawn_y), float(spawn_z))
        self.yaw = random.uniform(0.0, 360.0)
        self.target_yaw = self.yaw
        self.yaw_jitter = float(yaw_jitter)
        self.leash_radius = float(leash_radius)
        self.mode = "dash"
        self.speed = DASH_VEL
        self.pitch = -0.02
        self._last_move_state = 20
        self.prepare_hold = False    # CS buy/shield phase (phase 1) -> stand still, jump overlay still runs

        # --- enemy chase state ---
        self.chase_target = None     # (x, y, z) or None
        self.chase_stop_dist = CHASE_STOP_DIST
        self.chase_mode = False

        # --- roaming / zone / escape state ---
        self.zone = None             # (cx, cz, radius) in world units
        self.waypoint = None         # (x, z)
        self.wp_deadline = 0.0
        self.pause_until = 0.0
        self.escape_until = 0.0
        self.escape_yaw = 0.0
        self.esc_active = False
        self.esc_queue = []
        self.esc_origin = None
        self.esc_tries = 0

        # --- zone stand-off point (5 m short of the centre) ---
        self.stand_pt = None
        self.stand_dir = None
        self._zone_sig = None

        # --- jump state (capture-style, every JUMP_EVERY seconds) ---
        self.jump_i = None
        self.next_jump_at = time.time() + JUMP_EVERY
        self.jump_lock_until = 0.0   # don't pull our ground y towards the server y while/after jumping
        self.jump_vy = 0
        self.phys_state = 0
        self.pose_override = None

    def set_chase(self, target):
        """target = (x, y, z) or None to clear."""
        self.chase_target = target

    def set_zone(self, cx, cz, radius, key=None):
        """cx,cz,radius = the CURRENT circle (called every tick). key changes when a new zone packet
        arrives / after a teleport -> the side we stand on is picked again from where we are now."""
        if not radius or radius <= 0:
            self.zone = None
            self.stand_pt = None
            self._zone_sig = None
            self.stand_dir = None
            return
        self.zone = (float(cx), float(cz), float(radius))
        if key != self._zone_sig or self.stand_dir is None:
            self._zone_sig = key
            vx, vz = self.x - cx, self.z - cz
            n = math.hypot(vx, vz)
            if n < 1.0:                      # exactly on the centre: use the opposite of our heading
                vx, vz = -math.cos(math.radians(self.yaw)), -math.sin(math.radians(self.yaw))
                n = 1.0
            self.stand_dir = (vx / n, vz / n)
        d = min(ZONE_STANDOFF, radius * 0.5)  # 5 m short of the (moving) centre, on our own side
        self.stand_pt = (cx + self.stand_dir[0] * d, cz + self.stand_dir[1] * d)

    def escape(self, now, duration):
        """Called when the server keeps us at the same spot: walk away in a new direction."""
        turn = random.choice((-1, 1)) * random.uniform(70.0, 180.0)
        self.escape_yaw = (self.yaw + turn) % 360.0
        self.escape_until = now + duration
        self.waypoint = None
        self.pause_until = 0.0

    def begin_escape(self, now, spos):
        """Stuck on a wall / container / anything: try every direction one after another
        (back, side, other side, diagonals, front). Each try lasts ESCAPE_TRY_SEC."""
        sign = random.choice((1, -1))
        self.esc_queue = [(self.yaw + o * sign) % 360.0 for o in ESCAPE_OFFSETS]
        self.esc_active = True
        self.esc_tries = 0
        self.esc_origin = (float(spos[0]), float(spos[2])) if spos is not None else None
        self.waypoint = None
        self.pause_until = 0.0
        self._next_escape_dir(now)

    def _next_escape_dir(self, now):
        if not self.esc_queue:            # every direction tried once -> random headings
            self.esc_queue = [random.uniform(0.0, 360.0) for _ in range(4)]
        self.escape_yaw = self.esc_queue.pop(0) % 360.0
        first = (self.esc_tries == 0)       # first try = straight BACK
        self.escape_until = now + (ESCAPE_BACK_SEC if first else ESCAPE_TRY_SEC)
        self.esc_tries += 1

    def escape_tick(self, now, spos):
        """Call every tick before step(). True while an escape is still running."""
        if not self.esc_active:
            return False
        if now < self.escape_until:
            return True
        moved = 0.0
        if spos is not None and self.esc_origin is not None:
            moved = math.hypot(spos[0] - self.esc_origin[0], spos[2] - self.esc_origin[1])
        if moved >= ESCAPE_OK_MOVE:
            self.esc_active = False
            self.escape_until = now + 1.2     # keep this heading a moment so we are really clear
            return False
        if spos is not None:
            self.esc_origin = (float(spos[0]), float(spos[2]))
        self._next_escape_dir(now)
        return True

    def heading(self):
        rad = math.radians(self.yaw)
        return math.cos(rad), math.sin(rad)      # (dx, dz)

    def _advance(self, scale):
        dx, dz = self.heading()
        step_len = DASH_VEL * scale
        self.x += dx * step_len
        self.z += dz * step_len
        self.speed = DASH_VEL
        self._last_move_state = 20
        return int(self.x), int(self.y), int(self.z), 20

    def _stand(self):
        self.speed = 0
        self._last_move_state = 19
        self.yaw = (self.yaw + random.uniform(-1.5, 1.5)) % 360.0
        return int(self.x), int(self.y), int(self.z), 19

    def _steer_to(self, tx, tz, max_turn=14.0):
        want = math.degrees(math.atan2(tz - self.z, tx - self.x)) % 360.0
        diff = ((want - self.yaw + 180.0) % 360.0) - 180.0
        diff = max(-max_turn, min(max_turn, diff))
        self.yaw = (self.yaw + diff + random.uniform(-self.yaw_jitter, self.yaw_jitter)) % 360.0

    def _pick_waypoint(self, now):
        if self.zone is not None and self.stand_pt is not None:
            sx, sz = self.stand_pt          # roam only around the point 5 m short of the centre
            ang = random.uniform(0.0, 2.0 * math.pi)
            rad = ZONE_STAND_ROAM * math.sqrt(random.random())
            self.waypoint = (sx + math.cos(ang) * rad, sz + math.sin(ang) * rad)
        else:
            ang = random.uniform(0.0, 2.0 * math.pi)
            dist = random.uniform(ROAM_WP_MIN, ROAM_WP_MAX)
            self.waypoint = (self.x + math.cos(ang) * dist, self.z + math.sin(ang) * dist)
        self.wp_deadline = now + 40.0

    def step(self, dt=1.0 / MOVE_HZ):
        """One 100 ms tick = normal movement + the capture-style jump overlay (every JUMP_EVERY s)."""
        now = time.time()
        px, py, pz, ms = self._step_core(dt)
        if (JUMP_EVERY > 0 and self.jump_i is None and now >= self.next_jump_at
                and (LAST_ZONE_JUMP or self.mode != "last_zone_hold")):
            self.jump_i = 0
            self.next_jump_at += JUMP_EVERY
            if self.next_jump_at < now:               # fell behind (pause / lag) -> resync
                self.next_jump_at = now + JUMP_EVERY
            self.jump_lock_until = now + 1.4
        self.jump_vy = 0
        self.phys_state = 0
        self.pose_override = None
        if self.jump_i is not None:
            h, vy, st, pose = JUMP_PROFILE[self.jump_i]
            py = int(self.y) + h
            self.jump_vy = vy
            self.phys_state = st
            self.pose_override = pose
            self.jump_i += 1
            if self.jump_i >= len(JUMP_PROFILE):
                self.jump_i = None
        return px, py, pz, ms

    def _step_core(self, dt=1.0 / MOVE_HZ):
        now = time.time()
        scale = dt / 0.1

        # ---- 0a. CS buy/shield phase: stand still and jump in place only (jump overlay lives in step()) ----
        if self.prepare_hold:
            self.mode = "prepare_hold"
            self.chase_mode = False
            self.waypoint = None
            self.pause_until = 0.0
            self.escape_until = 0.0
            self.esc_active = False
            return self._stand()

        # ---- 0. stuck escape: try one heading after another (never out of the zone) ----
        if now < self.escape_until:
            self.mode = "escape"
            self.chase_mode = False
            yaw = (self.escape_yaw + random.uniform(-3.0, 3.0)) % 360.0
            if self.zone is not None and self.esc_tries > 1:   # try #1 (back) is never skipped
                cx, cz, r = self.zone
                rad = math.radians(yaw)
                ahead = 10 * DASH_VEL * scale
                fx = self.x + math.cos(rad) * ahead
                fz = self.z + math.sin(rad) * ahead
                if (math.hypot(fx - cx, fz - cz) > r * 0.85
                        and math.hypot(fx - cx, fz - cz) > math.hypot(self.x - cx, self.z - cz)):
                    self.escape_until = 0.0      # this heading leaves the zone -> skip it
                    yaw = None
            if yaw is not None:
                self.yaw = yaw
                return self._advance(scale)

        # ---- 0b. LAST (very small) zone: no chase, no roaming, no running around - go to the CURRENT centre,
        #          stand there and only jump (the jump overlay in step() keeps running) ----
        if LAST_ZONE_HOLD and self.zone is not None and self.zone[2] <= LAST_ZONE_MAX_R:
            cx, cz, _r = self.zone
            dx = cx - self.x
            dz = cz - self.z
            dist = math.hypot(dx, dz)
            self.chase_mode = False
            self.waypoint = None
            if dist > LAST_ZONE_CENTER_TOL:
                self.mode = "last_zone_go"
                self.yaw = math.degrees(math.atan2(dz, dx)) % 360.0
                step_len = min(DASH_VEL * scale, dist)
                self.x += dx / dist * step_len
                self.z += dz / dist * step_len
                self.speed = DASH_VEL
                self._last_move_state = 20
                return int(self.x), int(self.y), int(self.z), 20
            self.mode = "last_zone_hold"
            return self._stand()

        # ---- 1. enemy chase: FORCED (also while the zone is closing); the zone only matters when not chasing ----
        tgt = self.chase_target
        if tgt is not None and self.zone is not None and not FORCE_CHASE:
            cx, cz, r = self.zone
            if math.hypot(tgt[0] - cx, tgt[2] - cz) > r * 0.95:
                tgt = None
        if tgt is not None:
            tx, ty, tz = tgt
            dx = tx - self.x
            dz = tz - self.z
            dist = math.sqrt(dx * dx + dz * dz)
            self.chase_mode = True

            if dist > self.chase_stop_dist:
                self.yaw = math.degrees(math.atan2(dz, dx)) % 360.0
                self.speed = DASH_VEL if CHASE_DASH else WALK_VEL
                step_len = self.speed * scale
                if step_len > dist:
                    step_len = dist
                if dist > 1e-6:
                    self.x += (dx / dist) * step_len
                    self.z += (dz / dist) * step_len
                dy = ty - self.y
                self.y += dy * CHASE_Y_LERP
                self.mode = "chase"
                self._last_move_state = 20 if CHASE_DASH else 19
                self.pitch = max(-0.08, min(0.02, self.pitch - 0.001))
                return int(self.x), int(self.y), int(self.z), self._last_move_state
            else:
                self.mode = "chase_hold"
                return self._stand()

        # ---- 2. no enemy: stay at the stand-off point (5 m short of the CURRENT zone centre) ----
        if self.zone is not None and self.stand_pt is not None:
            sx, sz = self.stand_pt
            if math.hypot(self.x - sx, self.z - sz) > ZONE_STAND_ROAM * 1.5:
                self.mode = "zone_run"
                self.chase_mode = False
                self.waypoint = None
                self._steer_to(sx, sz, max_turn=25.0)
                return self._advance(scale)

        # ---- 3. roam: random waypoints, short human-like pauses ----
        self.chase_mode = False
        if now < self.pause_until:
            self.mode = "pause"
            return self._stand()
        if (self.waypoint is None or now > self.wp_deadline
                or math.hypot(self.waypoint[0] - self.x, self.waypoint[1] - self.z) < (1200.0 if self.zone is not None else 2500.0)):
            if self.waypoint is not None and random.random() < 0.3:
                self.pause_until = now + random.uniform(0.5, 1.8)
            self._pick_waypoint(now)
            if now < self.pause_until:
                self.mode = "pause"
                return self._stand()
        self.mode = "roam"
        self._steer_to(self.waypoint[0], self.waypoint[1])
        return self._advance(scale)

    def frame_fields(self):
        """rot / tdir / vel / aim exactly in the capture's style."""
        dx, dz = self.heading()
        rot = (round(dx * 100), 0, round(dz * 100))
        jumping = self.jump_vy != 0 or self.phys_state == 1
        if self.speed:
            sp = JUMP_H_VEL if jumping else self.speed
            tdir = (rot[0], rot[2])
            vel = (round(dx * sp), self.jump_vy, round(dz * sp))
        else:
            tdir = (0, 0)
            vel = (0, self.jump_vy, 0)
        cp = math.sqrt(max(0.0, 1.0 - self.pitch * self.pitch))
        aim = (dx * cp, self.pitch, dz * cp)
        return rot, tdir, vel, aim


def step(tag, icon, msg, color=CY):
    with _print_lock:
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"{GR}{ts}{R} {color}{B}[{tag}]{R} {color}{icon}{R} {msg}", flush=True)


def ok(tag, msg):
    step(tag, "✔", msg, GN)


def warn(tag, msg):
    step(tag, "!", msg, YL)


def fail(tag, msg):
    step(tag, "✘", msg, RD)


def info(tag, msg):
    step(tag, "·", msg, GR)


def decorate_name(prefix, max_prefix_len=7):
    core = prefix[:max_prefix_len]
    left = ''.join(random.sample(SYMBOLS, 2))
    right = ''.join(random.sample(SYMBOLS, 2))
    return f"{left}{core}{right}"


def _wait_register_slot(tag):
    global _last_register_time
    while True:
        with _gate_lock:
            now = time.time()
            wait = MIN_REGISTER_INTERVAL - (now - _last_register_time)
            if wait <= 0:
                _last_register_time = now
                return
        time.sleep(min(wait, 0.5))


def enc_aes(data):
    return AES.new(KEY, AES.MODE_CBC, IV).encrypt(pad(data, 16))


def dec_aes(data):
    try:
        return unpad(AES.new(KEY, AES.MODE_CBC, IV).decrypt(data), 16)
    except ValueError:
        return AES.new(KEY, AES.MODE_CBC, IV).decrypt(data)


def sign_body(body):
    return hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()


def encode_open_id(open_id):
    return bytes(ord(open_id[i]) ^ _KEYSTREAM[i % len(_KEYSTREAM)] for i in range(len(open_id)))


def decode_jwt_payload(token):
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return {}
        p2 = parts[1] + "=" * (-len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(p2))
    except Exception:
        return {}


def enc_varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        out.append(b | (0x80 if v else 0))
        if not v:
            return bytes(out)


def read_varint(data, off):
    v, s = 0, 0
    while True:
        b = data[off]
        off += 1
        v |= (b & 0x7F) << s
        if not (b & 0x80):
            return v, off
        s += 7


def ptag(f, wt):
    return enc_varint((f << 3) | wt)


def f_vint(f, n):
    return ptag(f, 0) + enc_varint(n)


def f_bytes(f, b):
    return ptag(f, 2) + enc_varint(len(b)) + b


def f_str(f, s):
    b = s.encode("utf-8")
    return ptag(f, 2) + enc_varint(len(b)) + b


def parse_proto(data):
    fields = {}
    i = 0
    while i < len(data):
        try:
            key, i = read_varint(data, i)
        except Exception:
            break
        fn, wt = key >> 3, key & 7
        try:
            if wt == 0:
                v, i = read_varint(data, i)
                fields.setdefault(fn, []).append(("varint", v))
            elif wt == 1:
                v = int.from_bytes(data[i:i+8], "little")
                i += 8
                fields.setdefault(fn, []).append(("u64", v))
            elif wt == 2:
                ln, i = read_varint(data, i)
                raw = data[i:i+ln]
                i += ln
                s_ok = False
                try:
                    s = raw.decode("utf-8")
                    if s.isprintable():
                        fields.setdefault(fn, []).append(("string", s))
                        s_ok = True
                except UnicodeDecodeError:
                    pass
                if not s_ok:
                    fields.setdefault(fn, []).append(("bytes", raw.hex()))
            elif wt == 5:
                v = int.from_bytes(data[i:i+4], "little")
                i += 4
                fields.setdefault(fn, []).append(("u32", v))
            else:
                break
        except Exception:
            break
    return fields


def first_value(fields, field_num, want_kind=None):
    for kind, v in fields.get(field_num, []):
        if want_kind is None or kind == want_kind:
            return v
    return None


def _load_json_list(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _load_json_dict(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

async def leave_clan_for_account(account, clan_id):
    uid = str(account.get("uid") or "").strip()
    password = account.get("pass") or account.get("password")
    if not uid or not password:
        return False, "Missing uid or password"

    account_region = (account.get("region") or REGION).upper()
    short = uid[-4:] if len(uid) >= 4 else uid

    try:
        open_id, access_token, platform = await get_guest_token(uid, password)
    except Exception as e:
        return False, f"Token grant failed: {e}"
    if not open_id or not access_token:
        return False, "Failed to get token"

    platform = int(platform or 4)
    cfg_local = build_region_cfg(account_region)

    try:
        login = await asyncio.to_thread(
            major_login, f"[leave:{short}]", open_id, access_token,
            cfg_local, platform, account_region
        )
    except Exception as e:
        return False, f"MajorLogin failed: {e}"

    jwt = login.get("jwt")
    base_url = login.get("game_url") or cfg_local["server_url"]

    payload = decode_jwt_payload(jwt) if jwt else {}
    region_from_jwt = (payload.get("lock_region") or account_region).upper()

    url = f"{base_url}/QuitClan"
    proto_body = await CrEaTe_ProTo({1: int(clan_id)})
    payload_enc = await encrypted_proto(proto_body)

    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": _OB_VERSION,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "X-Region": region_from_jwt,
    }

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=payload_enc, headers=headers, ssl=ssl_context) as response:
                if response.status == 200:
                    resp = await response.read()
                    fields = parse_proto(resp)
                    result = first_value(fields, 1, "varint")
                    if result == 1 or result is None:
                        return True, "Left clan successfully"
                    return True, "Leave request sent"
                return False, f"HTTP {response.status}"
    except Exception as e:
        return False, f"QuitClan failed: {e}"

def load_accounts():
    accounts = _load_json_list(ACCOUNTS_FILE)
    changed = False
    for a in accounts:
        if "uid" in a and not isinstance(a["uid"], str):
            a["uid"] = str(a["uid"])
            changed = True
    if changed:
        save_accounts(accounts)
    return accounts


def save_accounts(accounts):
    with _file_lock:
        with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
            json.dump(accounts, f, indent=2, ensure_ascii=False)


def append_account(account):
    with _file_lock:
        accounts = _load_json_list(ACCOUNTS_FILE)
        accounts.append(account)
        with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
            json.dump(accounts, f, indent=2, ensure_ascii=False)


def load_clan_tracker():
    return _load_json_dict(CLAN_TRACKER_FILE)


def save_clan_tracker(tracker):
    with _file_lock:
        with open(CLAN_TRACKER_FILE, "w", encoding="utf-8") as f:
            json.dump(tracker, f, indent=2, ensure_ascii=False)


def track_account_clan(uid, clan_id, account_name="", ingame_id=""):
    tracker = load_clan_tracker()
    if "clans" not in tracker:
        tracker["clans"] = {}
    if "accounts" not in tracker:
        tracker["accounts"] = {}
    clan_key = str(clan_id)
    if clan_key not in tracker["clans"]:
        tracker["clans"][clan_key] = {"accounts": [], "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    if uid not in tracker["clans"][clan_key]["accounts"]:
        tracker["clans"][clan_key]["accounts"].append(uid)
    tracker["accounts"][uid] = {
        "clan_id": clan_key,
        "name": account_name,
        "ingame_id": ingame_id,
        "joined_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_clan_tracker(tracker)
    return True


def get_accounts_for_clan(clan_id):
    tracker = load_clan_tracker()
    clan_key = str(clan_id)
    return tracker.get("clans", {}).get(clan_key, {}).get("accounts", [])


def get_account_clan(uid):
    tracker = load_clan_tracker()
    return tracker.get("accounts", {}).get(uid, {}).get("clan_id")


def delete_accounts_for_clan(clan_id):
    tracker = load_clan_tracker()
    clan_key = str(clan_id)
    if clan_key not in tracker.get("clans", {}):
        return 0
    accounts_to_remove = tracker["clans"][clan_key].get("accounts", [])
    for uid in accounts_to_remove:
        if uid in tracker.get("accounts", {}):
            del tracker["accounts"][uid]
    del tracker["clans"][clan_key]
    save_clan_tracker(tracker)
    accounts = _load_json_list(ACCOUNTS_FILE)
    filtered = [a for a in accounts if a.get("uid") not in accounts_to_remove]
    save_accounts(filtered)
    return len(accounts_to_remove)


def filter_accounts_not_in_any_clan():
    tracker = load_clan_tracker()
    accounts_in_clans = set(tracker.get("accounts", {}).keys())
    accounts = _load_json_list(ACCOUNTS_FILE)
    return [a for a in accounts if a.get("uid") not in accounts_in_clans]


def get_play_store_version():
    headers = {"User-Agent": USER_AGENT_WEB, "Accept-Language": "en-US,en;q=0.9"}
    html = requests.get(PLAYSTORE_URL, headers=headers, timeout=15).text
    versions = re.findall(r"\b(1\.\d{1,3}\.\d{1,3})\b", html)
    if not versions:
        raise RuntimeError("no version on playstore page")
    real = [v for v in versions if v != "1.000.000"]
    return (real or versions)[-1]


def fetch_ver_config(initial_version, region=None, lang=None):
    region = region or REGION
    lang = lang or REGION_LANG.get(region, "en")
    version = initial_version
    last = None
    for attempt in range(1, VER_MAX_ATTEMPTS + 1):
        url = (
            f"{VER_URL_BASE}?version={version}"
            f"&lang={lang}&device=android&channel=3rd_party&appstore=thirdparty"
            f"&region={region}&whitelist_version=1.7.0&whitelist_sp_version=1.0.0"
            f"&device_name=vivo%20V2538"
            f"&device_CPU=ARM64%20FP%20ASIMD%20AES"
            f"&device_GPU=Adreno%20%28TM%29%20722"
            f"&device_mem=7282"
        )
        try:
            cfg = requests.get(url, timeout=15).json()
        except Exception as e:
            last = e
            time.sleep(1.0 * attempt)
            continue
        if cfg.get("code") == 0:
            grp = REGION_GROUP.get(region, "OTHERS")
            cfg["region"] = region
            cfg["lang"] = lang
            cfg["country_code"] = region
            cfg["server_url"] = REGION_URLS[grp]["server"]
            cfg["client_url"] = REGION_URLS[grp]["client"]
            return cfg
        if cfg.get("remote_version"):
            version = cfg["remote_version"]
        last = cfg
        time.sleep(1.0 * attempt)
    raise RuntimeError(f"ver.php failed: {last}")


def get_datadome(tag, force=False):
    global _dd_session_cookie, _dd_expires_at
    with _dd_lock:
        now = time.time()
        if not force and _dd_session_cookie and _dd_expires_at > now:
            return _dd_session_cookie
        headers = {
            "User-Agent": USER_AGENT_WEB,
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
            "Origin": "https://sso.garena.com",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
        }
        payload = {
            "jsType": "le",
            "eventCounters": '{"mousemove":1,"click":1,"keydown":11}',
            "ddk": "AE3F04AD3F0D3A462481A337485081",
            "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
            "request": "/universal/register?locale=en-SG",
            "responsePage": "origin",
            "ddv": "5.7.0",
        }
        last = None
        for attempt in range(1, DATADOME_MAX_RETRIES + 1):
            try:
                r = requests.post(DATADOME_URL, data=payload, headers=headers, timeout=15)
                r.raise_for_status()
                result = r.json()
            except Exception as e:
                last = e
                time.sleep(1.5 * attempt)
                continue
            if result.get("status") == 200 and result.get("cookie"):
                for part in result["cookie"].split(";"):
                    if "datadome=" in part:
                        dd = part.replace("datadome=", "").strip()
                        if dd:
                            _dd_session_cookie = dd
                            _dd_expires_at = now + 300.0
                            return dd
            last = result
            time.sleep(1.5 * attempt)
        raise RuntimeError(f"DataDome failed: {last}")


def _normalize_uid(uid):
    s = str(uid).strip()
    if s.isdigit():
        return int(s)
    return s


def guest_register(tag, device_id, max_retries=REGISTER_MAX_RETRIES):
    payload = {"app_id": APP_ID, "client_type": CLIENT_TYPE, "password": PASSWORD, "source": SOURCE}
    body = json.dumps(payload, separators=(",", ":"))
    last_err = None
    for attempt in range(1, max_retries + 1):
        _wait_register_slot(tag)
        datadome = get_datadome(tag, force=(attempt > 1 and attempt % 3 == 0))
        headers = {
            "User-Agent": USER_AGENT_MSDK,
            "Authorization": f"Signature {sign_body(body)}",
            "Cookie": f"datadome={datadome}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        try:
            r = requests.post(REGISTER_URL, data=body, headers=headers, timeout=25)
            data = r.json()
        except Exception as e:
            last_err = e
            time.sleep(2.0 * attempt)
            continue
        code = data.get("code")
        if code == 0:
            return str(data["data"]["uid"])
        if code in (1006, 1005):
            wait = min(REGISTER_BACKOFF_START * (2 ** (attempt - 1)), REGISTER_BACKOFF_MAX)
            last_err = data
            time.sleep(wait)
            continue
        raise RuntimeError(f"guest:register failed: {data}")
    raise RuntimeError(f"guest:register gave up: {last_err}")


def guest_token(tag, uid, device_id):
    uid_val = _normalize_uid(uid)
    payload = {
        "client_id": APP_ID, "client_secret": SECRET, "client_type": CLIENT_TYPE,
        "device_id": device_id, "password": PASSWORD, "response_type": "token", "uid": uid_val,
    }
    body = json.dumps(payload, separators=(",", ":"))
    datadome = get_datadome(tag)
    last_err = None
    for attempt in range(1, 5):
        headers = {
            "User-Agent": USER_AGENT_MSDK,
            "Authorization": f"Signature {sign_body(body)}",
            "Cookie": f"datadome={datadome}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        try:
            r = requests.post(GRANT_URL, data=body, headers=headers, timeout=20)
            data = r.json()
        except Exception as e:
            last_err = e
            time.sleep(2.0 * attempt)
            continue
        code = data.get("code")
        if code == 0:
            return data["data"]
        if code in (1006, 1005):
            wait = min(REGISTER_BACKOFF_START * (2 ** (attempt - 1)), REGISTER_BACKOFF_MAX)
            last_err = data
            time.sleep(wait)
            continue
        last_err = data
        if attempt < 4:
            datadome = get_datadome(tag, force=True)
            time.sleep(1.5 * attempt)
            continue
    raise RuntimeError(f"guest/token:grant failed: {last_err}")


def generate_nickname(tag, open_id, cfg):
    url = cfg["server_url"].rstrip("/") + "/GenerateNickname"
    body = f_bytes(2, encode_open_id(open_id))
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=enc_aes(body), headers=headers, timeout=20)
    fields = parse_proto(r.content)
    nickname = None
    payload = None
    for kind, v in fields.get(1, []):
        if kind == "string":
            nickname = v
            break
        if kind == "bytes":
            payload = bytes.fromhex(v)
    if nickname is None and payload is not None:
        decoded = bytes(b ^ _KEYSTREAM[i % len(_KEYSTREAM)] for i, b in enumerate(payload))
        nickname = "".join(chr(b) for b in decoded if 0x20 <= b <= 0x7E)
    if not nickname:
        raise RuntimeError(f"Nickname not found: {r.content.hex()}")
    return nickname

def select_clan_menu():
    tracker = load_clan_tracker()
    clans = tracker.get("clans", {})
    if not clans:
        print(f"\n  {RD}✘{R} No clans tracked.")
        return None
    clan_list = list(clans.items())
    cache = load_clan_info_cache()
    print(f"\n  {B}Select a clan:{R}")
    print(f"  {GR}─────────────────────────────────────────────────{R}")
    for i, (cid, data) in enumerate(clan_list, 1):
        accts = data.get("accounts", [])
        cached = cache.get(str(cid), {})
        cname = cached.get("clan_name") or "?"
        print(f"  {CY}{i:>2}.{R} {WH}{cname:<22}{R} "
              f"{GR}(ID: {cid}, {len(accts)} accounts){R}")
    print(f"  {CY} 0.{R} Cancel")
    print(f"  {GR}─────────────────────────────────────────────────{R}")
    while True:
        try:
            raw = input(f"  {CY}›{R} ").strip()
        except (EOFError, KeyboardInterrupt):
            return None
        if raw == "0" or raw == "":
            return None
        if raw.isdigit() and 1 <= int(raw) <= len(clan_list):
            return clan_list[int(raw) - 1][0]
        print(f"  {YL}!{R} Invalid selection")
def major_register(tag, open_id, access_token, name, cfg):
    url = cfg["server_url"].rstrip("/") + "/MajorRegister"
    lang = cfg.get("lang", "en")
    body = f_str(1, name)
    body += f_str(2, access_token)
    body += f_str(3, open_id)
    body += f_vint(5, 102000007)
    body += f_vint(6, 4)
    body += f_vint(7, 1)
    body += f_vint(13, 1)
    body += f_bytes(14, encode_open_id(open_id))
    body += f_str(15, lang)
    body += f_vint(16, 2)
    body += f_str(22, PASSWORD)
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=enc_aes(body), headers=headers, timeout=20)
    fields = parse_proto(r.content)
    if first_value(fields, 1, "varint") != 1:
        raise RuntimeError(f"MajorRegister failed: {fields}")


def build_major_login(open_id, access_token, cfg, platform, region=None):
    remote_version = cfg.get("remote_version") or "1.132.1"
    country = region or cfg.get("country_code") or "BD"
    lang = cfg.get("lang", "en")
    client_ip = cfg.get("client_ip", "111.119.38.133")
    vercfg_sign = cfg.get("vercfg_sign", "c8e41b7a93f02d56e1a94c7b8203f5d1")
    cdn_blob = cfg.get("cdn_blob") or "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|1c2462939e53942fc995400436a3dc7b"
    sig_base64 = "KqsHT3r+fXQIu/dyZrEa8fJBhbJ5uqDES7YsAUfu+Mck9A+Bly6lFfYk7Q7Nj68pqI8I3g4Oz3gLxWef6Eh/jKyzHug="

    b = b""
    b += f_str(3, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    b += f_str(4, "free fire")
    b += f_vint(5, 1)
    b += f_str(7, remote_version)
    b += f_str(8, "Android OS 10 / API-29 (QP1A.190711.020/V12.0.26.0.QCDINXM)")
    b += f_str(9, "Handheld")
    b += f_str(10, "Ncell")
    b += f_str(11, "WIFI")
    b += f_vint(12, 1600)
    b += f_vint(13, 720)
    b += f_str(14, "320")
    b += f_str(15, "ARMv7 VFPv3 NEON | 2001 | 8")
    b += f_vint(16, 3790)
    b += f_str(17, "PowerVR Rogue GE8320")
    b += f_str(18, "OpenGL ES 3.2 build 1.11@5425693")
    b += f_str(19, "Google|00000000-0000-0000-0000-000000000000")
    b += f_str(20, client_ip)
    b += f_str(21, lang)
    b += f_str(22, open_id)
    b += f_str(23, "4")
    b += f_str(24, "Handheld")
    b += f_str(25, "Xiaomi M2006C3LII")
    b += f_str(26, country)
    b += f_str(29, access_token)
    b += f_vint(30, 1)
    b += f_str(41, "Ncell")
    b += f_str(42, "WIFI")
    b += f_str(57, SESSION_HASH)
    b += f_vint(60, 53041)
    b += f_vint(61, 7291)
    b += f_vint(62, 2176)
    b += f_vint(64, 7395)
    b += f_vint(65, 53041)
    b += f_vint(66, 7395)
    b += f_vint(67, 53041)
    b += f_vint(70, 4)
    b += f_vint(73, 2)
    b += f_str(74, "/data/app/com.dts.freefireth-yAPXAhp2RyIlrtNAM0VzKQ==/lib/arm")
    b += f_vint(76, 1)
    b += f_str(77, "066a589fa3f5658377634fe7b1d88556|/data/app/com.dts.freefireth-yAPXAhp2RyIlrtNAM0VzKQ==/base.apk")
    b += f_vint(78, 6)
    b += f_vint(79, 1)
    b += f_str(81, "32")
    b += f_str(83, "2019121227")
    b += f_vint(85, 3)
    b += f_str(86, "OpenGLES2")
    b += f_vint(87, 3071)
    b += f_vint(88, 4)
    b += f_vint(92, 9329)
    b += f_str(93, "3rd_party")
    b += f_str(94, sig_base64)
    b += f_vint(95, 111207)
    b += f_str(96, '{"cur_rate":null,"support_etc2":false}')
    b += f_vint(97, 1)
    b += f_str(99, "4")
    b += f_str(100, "4")
    b += f_bytes(102, bytes.fromhex("42544c10530e5b0430"))
    b += f_vint(104, 47591)
    b += f_vint(105, 1)
    b += f_str(106, cdn_blob)
    b += f_str(107, vercfg_sign)
    return b


def _extract_login_fields(r_content):
    attempts = []
    attempts.append(("plain", parse_proto(r_content)))
    if len(r_content) > 64:
        attempts.append(("plain[64:]", parse_proto(r_content[64:])))
    try:
        attempts.append(("dec", parse_proto(dec_aes(r_content))))
    except Exception:
        pass
    if len(r_content) > 64:
        try:
            attempts.append(("dec[64:]", parse_proto(dec_aes(r_content[64:]))))
        except Exception:
            pass
    best = None
    best_score = -1
    for _, f in attempts:
        if not f:
            continue
        acc_id = first_value(f, 1, "varint")
        jwt = first_value(f, 8, "string")
        game_url = first_value(f, 10, "string")
        score = 0
        if jwt and isinstance(jwt, str) and jwt.count(".") == 2:
            score += 3
        if isinstance(acc_id, int) and acc_id >= 10_000_000:
            score += 2
        if game_url and isinstance(game_url, str) and ("http" in game_url or ":" in game_url):
            score += 1
        if score > best_score:
            best_score = score
            best = f
    return best or {}


def major_login(tag, open_id, access_token, cfg, platform, region=None):
    url = cfg["server_url"].rstrip("/") + "/MajorLogin"
    plain = build_major_login(open_id, access_token, cfg, platform, region=region)
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=enc_aes(plain), headers=headers, timeout=20)
    if r.status_code != 200:
        body = r.text.strip().replace("\n", " ")[:300]
        raise RuntimeError(f"MajorLogin HTTP {r.status_code}: {body or '(empty body)'}")
    fields = _extract_login_fields(r.content)
    account_id = first_value(fields, 1, "varint")
    jwt = first_value(fields, 8, "string")
    game_url = first_value(fields, 10, "string")
    region_from_jwt = None
    payload = decode_jwt_payload(jwt) if jwt else {}
    if payload:
        region_from_jwt = payload.get("noti_region") or payload.get("lock_region")
    if (not jwt) or account_id is None or (isinstance(account_id, int) and account_id < 10_000_000):
        raise RuntimeError(f"MajorLogin implausible result (fields={list(fields.keys())}, content_len={len(r.content)})")
    return {
        "account_id": account_id,
        "jwt": jwt,
        "game_url": game_url,
        "region": region_from_jwt or region,
        "fields": fields,
    }


def choose_region(tag, jwt, cfg, region):
    url = cfg["server_url"].rstrip("/") + "/ChooseRegion"
    body = f_str(1, region)
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=enc_aes(body), headers=headers, timeout=20)
    if r.status_code != 200:
        err_body = r.text.strip().replace("\n", " ")[:300]
        raise RuntimeError(f"ChooseRegion HTTP {r.status_code}: {err_body or '(empty body)'}")
    fields = parse_proto(r.content)
    confirmed = first_value(fields, 1, "string")
    if not confirmed:
        for alt in (2, 3, 4):
            confirmed = first_value(fields, alt, "string")
            if confirmed:
                break
    if not confirmed:
        raise RuntimeError("ChooseRegion returned no region")
    return confirmed


def build_get_login_data(open_id, access_token, cfg, platform, jwt):
    plain = build_major_login(open_id, access_token, cfg, platform, region=cfg.get("country_code"))
    # Token field 108 embed karna zaroori hai Datacenter IPs ke liye
    return plain + f_str(108, jwt)


def get_login_data(tag, open_id, access_token, cfg, platform, jwt, game_url=None):
    plain = build_get_login_data(open_id, access_token, cfg, platform, jwt)
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg.get("latest_release_version", _OB_VERSION),
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "X-Region": cfg.get("country_code", REGION),
    }
    # VPS/datacenter IPs often get 401 from the MajorLogin game_url host, while
    # client_url (same one start-game uses) works. Try client_url FIRST, then
    # fall back to game_url.
    bases = []
    for b in (cfg.get("game_url") or cfg.get("client_url"), cfg.get("client_url"), game_url):
        if b:
            b = b.rstrip("/")
            if b not in bases:
                bases.append(b)
    r = None
    last_status = None
    for rnd in range(1, 4):
        for base in bases:
            try:
                r = requests.post(f"{base}/GetLoginData", data=enc_aes(plain),
                                  headers=headers, timeout=20)
            except Exception as e:
                last_status = f"{type(e).__name__} @ {base}"
                continue
            if r.status_code == 200:
                break
            body = r.text.strip().replace("\n", " ")[:300]
            last_status = f"HTTP {r.status_code} @ {base}: {body or '(empty body)'}"
            r = None
        if r is not None:
            break
        time.sleep(1.0 * rnd)
    if r is None or r.status_code != 200:
        raise RuntimeError(f"GetLoginData {last_status}")
    fields = parse_proto(r.content)
    account_id = first_value(fields, 1, "varint")
    region = first_value(fields, 3, "string")
    nickname = first_value(fields, 4, "string")
    game_server = first_value(fields, 14, "string")
    event_url = first_value(fields, 16, "string")
    chat_server = first_value(fields, 32, "string")
    return {
        "account_id": account_id,
        "region": region,
        "nickname": nickname,
        "game_server": game_server,
        "chat_server": chat_server,
        "event_url": event_url,
    }


def build_region_cfg(region):
    region = region.upper()
    grp = REGION_GROUP.get(region, "OTHERS")
    cfg = dict(HARDCODED_CONFIG)
    cfg["region"] = region
    cfg["lang"] = REGION_LANG.get(region, "en")
    cfg["country_code"] = region
    cfg["server_url"] = REGION_URLS[grp]["server"]
    cfg["client_url"] = REGION_URLS[grp]["client"]
    return cfg


def create_one_account(index, total, cfg, custom_name=None):
    tag = _tag(index, total)
    t0 = time.time()
    time.sleep(random.uniform(0.05, 0.5))
    try:
        print(f"  {CY}[{tag}]{R} register…", end="", flush=True)
        device_id = "02-" + str(uuid.uuid4())
        uid = guest_register(tag, device_id)
        print(f" {GN}uid={uid}{R}", end="", flush=True)

        print(f"  {D}token…{R}", end="", flush=True)
        tokens = guest_token(tag, uid, device_id)
        open_id = tokens["open_id"]
        access_token = tokens["access_token"]
        platform = int(tokens.get("platform", tokens.get("main_active_platform", 4)) or 4)
        print(f" {GN}ok{R}", end="", flush=True)

        print(f"  {D}nick…{R}", end="", flush=True)
        if custom_name:
            nickname = decorate_name(custom_name)
        else:
            nickname = generate_nickname(tag, open_id, cfg)
        print(f" {MG}{nickname}{R}", end="", flush=True)

        print(f"  {D}majreg…{R}", end="", flush=True)
        major_register(tag, open_id, access_token, nickname, cfg)

        print(f"  {D}login…{R}", end="", flush=True)
        login = major_login(tag, open_id, access_token, cfg, platform, region=cfg["country_code"])
        payload = decode_jwt_payload(login["jwt"]) if login.get("jwt") else {}
        lock_reg = (payload.get("lock_region") or cfg["country_code"]).upper()

        cfg_use = cfg
        if lock_reg != cfg.get("country_code", cfg["region"]):
            cfg_use = build_region_cfg(lock_reg)
            login = major_login(tag, open_id, access_token, cfg_use, platform, region=lock_reg)

        print(f"  {D}data…{R}", end="", flush=True)
        ld = get_login_data(tag, open_id, access_token, cfg_use, platform, login["jwt"], game_url=login.get("game_url"))
        print(f" {GN}done{R}", flush=True)

        account = {
            "uid": uid,
            "pass": PASSWORD,
            "name": nickname,
            "ingame_id": login.get("account_id"),
            "region": lock_reg,
            "open_id": open_id,
            "access_token": access_token,
            "refresh_token": tokens.get("refresh_token"),
            "jwt": login.get("jwt"),
            "game_server": ld.get("game_server"),
            "chat_server": ld.get("chat_server"),
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        append_account(account)
        global _success_count
        with _count_lock:
            _success_count += 1
        return account
    except Exception as e:
        global _failure_count
        with _count_lock:
            _failure_count += 1
        fail(tag, f"FAILED: {e}")
        return None


def ask_region_menu(default="IND"):
    print(f"\n  {CY}?{R} {B}Choose region for new accounts:{R}")
    for i, r in enumerate(REGION_LIST, 1):
        mark = f"{GN}●{R}" if r == default else f"{GR}○{R}"
        print(f"    {mark} {D}{i:>2}.{R} {WH}{r}{R}", end="")
        if i % 3 == 0:
            print()
    if len(REGION_LIST) % 3 != 0:
        print()
    while True:
        try:
            raw = input(f"  {CY}›{R} ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)
        if not raw:
            return default
        if raw in REGION_LIST:
            return raw
        if raw.isdigit() and 1 <= int(raw) <= len(REGION_LIST):
            return REGION_LIST[int(raw) - 1]
        print(f"  {YL}!{R} invalid, try again")


def generate_accounts_interactive():
    print(f"\n  {CY}?{R} {B}Generate new accounts?{R} [y/N]: ", end="")
    try:
        choice = input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        return []
    if choice not in ("y", "yes"):
        return []

    global REGION, LANG_CODE, SERVER_URL, CLIENT_URL
    REGION = ask_region_menu(default=REGION)
    LANG_CODE = REGION_LANG.get(REGION, "en")
    grp = REGION_GROUP.get(REGION, "OTHERS")
    SERVER_URL = REGION_URLS[grp]["server"]
    CLIENT_URL = REGION_URLS[grp]["client"]
    print(f"  {GN}✔{R} region {WH}{REGION}{R}  {GR}·{R}  lang {CY}{LANG_CODE}{R}  "
          f"{GR}·{R}  group {MG}{grp}{R}")

    print(f"  {CY}?{R} {B}Enter name prefix{R}: ", end="")
    try:
        name_prefix = input().strip()
    except (EOFError, KeyboardInterrupt):
        return []

    print(f"  {CY}?{R} {B}How many accounts?{R}: ", end="")
    try:
        count = int(input().strip())
    except (ValueError, EOFError, KeyboardInterrupt):
        return []
    if count <= 0:
        return []

    cfg = build_region_cfg(REGION)

    print(f"\n  {GR}·{R} Fetching OB config for {REGION}...")
    try:
        pv = get_play_store_version()
        fresh = fetch_ver_config(pv, region=REGION, lang=LANG_CODE)
        for k, v in fresh.items():
            if v:
                cfg[k] = v
        print(f"  {GN}✔{R} OB={CY}{cfg.get('latest_release_version')}{R} "
              f"remote={CY}{cfg.get('remote_version')}{R}")
    except Exception as e:
        warn("main", f"Using hardcoded config: {e}")

    print(f"\n  {GN}✔{R} Generating {count} account(s) in {WH}{REGION}{R}...\n")

    accounts = []
    for i in range(1, count + 1):
        try:
            acc = create_one_account(i, count, cfg, name_prefix if name_prefix else None)
            if acc:
                accounts.append(acc)
        except Exception as e:
            print(f"  {RD}✘{R} [{i}/{count}] failed: {e}")
        time.sleep(0.5)

    if accounts:
        print(f"\n  {GN}✔{R} Generated {len(accounts)} account(s) saved to {ACCOUNTS_FILE}")
    return accounts


async def EnC_Vr(N):
    if N < 0:
        return b''
    H = []
    while True:
        BesTo = N & 0x7F
        N >>= 7
        if N:
            BesTo |= 0x80
        H.append(BesTo)
        if not N:
            break
    return bytes(H)


async def CrEaTe_VarianT(field_number, value):
    field_header = (field_number << 3) | 0
    return await EnC_Vr(field_header) + await EnC_Vr(value)


async def CrEaTe_LenGTh(field_number, value):
    field_header = (field_number << 3) | 2
    encoded_value = value.encode() if isinstance(value, str) else value
    return await EnC_Vr(field_header) + await EnC_Vr(len(encoded_value)) + encoded_value


async def CrEaTe_ProTo(fields):
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    nested = await CrEaTe_ProTo(item)
                    packet.extend(await CrEaTe_LenGTh(field, nested))
                elif isinstance(item, int):
                    packet.extend(await CrEaTe_VarianT(field, item))
                elif isinstance(item, (str, bytes)):
                    packet.extend(await CrEaTe_LenGTh(field, item))
        elif isinstance(value, dict):
            nested_packet = await CrEaTe_ProTo(value)
            packet.extend(await CrEaTe_LenGTh(field, nested_packet))
        elif isinstance(value, int):
            packet.extend(await CrEaTe_VarianT(field, value))
        elif isinstance(value, (str, bytes)):
            packet.extend(await CrEaTe_LenGTh(field, value))
    return packet


async def encrypted_proto(encoded_hex):
    key = b'Yg&tc%DEuh6%Zc^8'
    iv = b'6oyZDr22E3ychjM%'
    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_message = pad(bytes(encoded_hex), AES.block_size)
    return cipher.encrypt(padded_message)


async def Fix_PackEt_by_redzed(parsed_results):
    result_dict = {}
    for result in parsed_results:
        wt = result.wire_type
        if wt == "varint":
            value = result.data
        elif wt == "string":
            value = result.data
        elif wt == "bytes":
            v = result.data
            value = v.hex() if isinstance(v, (bytes, bytearray)) else v
        elif wt == "length_delimited":
            try:
                value = await Fix_PackEt_by_redzed(result.data.results)
            except Exception:
                value = str(result.data)
        else:
            value = result.data
        result_dict[str(result.field)] = value
    return result_dict


async def DeCode_PackEt(input_text):
    if not HAS_PARSER:
        return None
    try:
        parsed_results = Parser().parse(input_text)
        return await Fix_PackEt_by_redzed(parsed_results)
    except Exception:
        return None


async def GeNeRaTeAccEss(uid, password):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    versions = ['4.0.18P6', '4.0.19P7', '4.0.20P1', '4.1.0P3', '4.1.5P2', '4.2.1P8',
                '4.2.3P1', '5.0.1B2', '5.0.2P4', '5.1.0P1', '5.2.0B1', '5.2.5P3',
                '5.3.0B1', '5.3.2P2', '5.4.0P1', '5.4.3B2', '5.5.0P1', '5.5.2P3']
    models = ['SM-A125F', 'SM-A225F', 'SM-A325M', 'SM-A515F', 'SM-A725F', 'SM-M215F', 'SM-M325FV',
              'Redmi 9A', 'Redmi 9C', 'POCO M3', 'POCO M4 Pro', 'RMX2185', 'RMX3085',
              'moto g(9) play', 'CPH2239', 'V2027', 'OnePlus Nord', 'ASUS_Z01QD']
    android_versions = ['9', '10', '11', '12', '13', '14']
    languages = ['en-US', 'es-MX', 'pt-BR', 'id-ID', 'ru-RU', 'hi-IN']
    countries = ['USA', 'MEX', 'BRA', 'IDN', 'RUS', 'IND']
    ua = (f"GarenaMSDK/{random.choice(versions)}({random.choice(models)};"
          f"Android {random.choice(android_versions)};"
          f"{random.choice(languages)};{random.choice(countries)};)")
    headers = {
        "Host": "100067.connect.garena.com",
        "User-Agent": ua,
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "close"
    }
    data = {
        "uid": uid, "password": password,
        "response_type": "token", "client_type": "2",
        "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_id": "100067"
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=data) as response:
                if response.status != 200:
                    return None, None, None
                response_data = await response.json()
                open_id = response_data.get("open_id")
                access_token = response_data.get("access_token")
                platform = response_data.get("platform")
                if open_id and access_token:
                    return open_id, access_token, platform
                return None, None, None
    except Exception:
        return None, None, None


async def SendRequestJoinClan(base_url, jwt, clan_id, region):
    url = f"{base_url}/RequestJoinClan"
    proto_body = await CrEaTe_ProTo({1: int(clan_id)})
    payload = await encrypted_proto(proto_body)
    headers = {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-Ga-Sv": "1789534056",
        "Authorization": f"Bearer {jwt}",
        "X-Ga": "v1 1",
        "ReleaseVersion": _OB_VERSION,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Connection": "Keep-Alive",
        "Expect": "100-continue",
        "X-Region": region,
    }
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    async with aiohttp.ClientSession() as session:
        async with session.post(url, data=payload, headers=headers, ssl=ssl_context) as response:
            resp = await response.read()

            if response.status != 200:
                body = resp.decode("utf-8", errors="replace").strip().replace("\n", " ")[:300]
                raise RuntimeError(
                    f"RequestJoinClan HTTP {response.status}: {body or '(empty body)'}"
                )

            return response.status, resp


async def join_clan_for_account(account, clan_id):
    uid = str(account.get("uid") or "").strip()
    password = account.get("pass") or account.get("password")
    if not uid or not password:
        return False, "Missing uid or password"

    account_region = (account.get("region") or REGION).upper()
    short = uid[-4:] if len(uid) >= 4 else uid

    try:
        open_id, access_token, platform = await GeNeRaTeAccEss(uid, password)
    except Exception as e:
        return False, f"Token grant failed: {e}"
    if not open_id or not access_token:
        return False, "Failed to get token"

    platform = int(platform or 4)
    cfg_local = build_region_cfg(account_region)

    try:
        login = await asyncio.to_thread(
            major_login, f"[clan:{short}]", open_id, access_token,
            cfg_local, platform, account_region
        )
    except Exception as e:
        return False, f"MajorLogin failed: {e}"

    jwt = login.get("jwt")
    base_url = login.get("game_url") or cfg_local["server_url"]

    payload = decode_jwt_payload(jwt) if jwt else {}
    region_from_jwt = (payload.get("lock_region") or account_region).upper()

    try:
        status, resp = await SendRequestJoinClan(base_url, jwt, clan_id, region_from_jwt)
    except Exception as e:
        return False, f"JoinClan failed: {e}"

    if status == 200:
        track_account_clan(uid, clan_id, account.get("name", ""), account.get("ingame_id", ""))
        return True, "Successfully sent join request"
    return False, f"HTTP {status}"


async def join_clan_interactive():
    clan_id = select_clan_menu()
    if clan_id is None:
        print(f"\n  {CY}?{R} {B}Enter Clan ID (or 0 to cancel){R}: ", end="")
        try:
            manual = input().strip()
        except (EOFError, KeyboardInterrupt):
            return
        if not manual or manual == "0":
            return
        if not manual.isdigit():
            print(f"  {RD}✘{R} Clan ID must be numeric")
            return
        clan_id = manual

    accounts = load_accounts()
    if not accounts:
        print(f"\n  {RD}✘{R} No accounts found. Generate accounts first.")
        return

    tracker = load_clan_tracker()
    accounts_in_clans = tracker.get("accounts", {})
    available = [a for a in accounts if a.get("uid") not in accounts_in_clans]

    print(f"\n  {GR}·{R} Clan: {WH}{clan_id}{R}")
    print(f"  {GR}·{R} Total accounts: {len(accounts)}")
    print(f"  {GR}·{R} Available (not in any clan): {len(available)}")

    if not available:
        print(f"\n  {YL}!{R} All accounts are already in clans.")
        return

    print(f"\n  {CY}?{R} {B}How many accounts to send join request?{R} "
          f"{D}(1-{len(available)}, 0=all){R}: ", end="")
    try:
        raw = input().strip()
    except (EOFError, KeyboardInterrupt):
        return

    if raw == "0" or raw == "":
        limit = len(available)
    elif raw.isdigit():
        limit = min(int(raw), len(available))
        if limit <= 0:
            print(f"  {RD}✘{R} Invalid count")
            return
    else:
        print(f"  {RD}✘{R} Invalid input")
        return

    to_send = available[:limit]
    print(f"\n  {GR}·{R} Sending join requests to clan {clan_id} "
          f"for {len(to_send)} account(s)...\n")

    success = 0
    failed = 0
    succeeded_uids = []

    for i, acc in enumerate(to_send, 1):
        tag = f"[{i}/{len(to_send)}]"
        print(f"  {tag} uid={acc.get('uid')} name={acc.get('name', '?')}")
        ok_flag, msg = await join_clan_for_account(acc, clan_id)
        if ok_flag:
            print(f"  {GN}✔{R} {msg}")
            success += 1
            succeeded_uids.append(acc.get("uid"))
        else:
            print(f"  {RD}✘{R} {msg}")
            failed += 1
        await asyncio.sleep(1.0)

    history = load_join_history()
    if "joins" not in history:
        history["joins"] = []
    history["joins"].append({
        "clan_id": str(clan_id),
        "attempted": len(to_send),
        "success": success,
        "failed": failed,
        "uids": succeeded_uids,
        "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    if len(history["joins"]) > 200:
        history["joins"] = history["joins"][-200:]
    save_join_history(history)

    print(f"\n  {GN}✔{R} Success: {success}  {RD}✘{R} Failed: {failed}")
    print(f"  {GR}·{R} Tracker saved to {CLAN_TRACKER_FILE}")


async def leave_clan_interactive():
    clan_id = select_clan_menu()
    if clan_id is None:
        print(f"  {GR}·{R} Cancelled")
        return

    tracker = load_clan_tracker()
    clans = tracker.get("clans", {})
    clan_data = clans.get(str(clan_id), {})
    uids = clan_data.get("accounts", [])

    if not uids:
        print(f"\n  {RD}✘{R} No accounts tracked for clan {clan_id}")
        return

    accounts = load_accounts()
    clan_accounts = [a for a in accounts if str(a.get("uid")) in [str(u) for u in uids]]

    if not clan_accounts:
        print(f"\n  {RD}✘{R} No matching accounts found in {ACCOUNTS_FILE}")
        return

    print(f"\n  {B}Accounts in clan {WH}{clan_id}{R}:")
    for i, a in enumerate(clan_accounts, 1):
        print(f"  {CY}{i:>2}.{R} uid={a.get('uid')} name={a.get('name', '?')}")

    print(f"\n  {CY}?{R} {B}How many accounts to quit?{R} "
          f"{D}(1-{len(clan_accounts)}, 0=all){R}: ", end="")
    try:
        raw = input().strip()
    except (EOFError, KeyboardInterrupt):
        return

    if raw == "0" or raw == "":
        limit = len(clan_accounts)
    elif raw.isdigit():
        limit = min(int(raw), len(clan_accounts))
        if limit <= 0:
            print(f"  {RD}✘{R} Invalid count")
            return
    else:
        print(f"  {RD}✘{R} Invalid input")
        return

    to_quit = clan_accounts[:limit]
    print(f"\n  {YL}!{R} Quit {len(to_quit)} account(s) from clan {clan_id}? [y/N]: ", end="")
    try:
        confirm = input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        return
    if confirm not in ("y", "yes"):
        print(f"  {GR}·{R} Cancelled")
        return

    print(f"\n  {GR}·{R} Sending quit requests...\n")
    success = 0
    failed = 0
    quit_uids = []

    for i, acc in enumerate(to_quit, 1):
        tag = f"[{i}/{len(to_quit)}]"
        print(f"  {tag} uid={acc.get('uid')} name={acc.get('name', '?')}")
        ok_flag, msg = await leave_clan_for_account(acc, clan_id)
        if ok_flag:
            print(f"  {GN}✔{R} {msg}")
            success += 1
            quit_uids.append(str(acc.get("uid")))
        else:
            print(f"  {RD}✘{R} {msg}")
            failed += 1
        await asyncio.sleep(1.0)

    if quit_uids:
        tracker = load_clan_tracker()
        clan_key = str(clan_id)
        if clan_key in tracker.get("clans", {}):
            remaining = [u for u in tracker["clans"][clan_key].get("accounts", [])
                         if str(u) not in quit_uids]
            tracker["clans"][clan_key]["accounts"] = remaining
            if not remaining:
                del tracker["clans"][clan_key]
        for uid in quit_uids:
            tracker.get("accounts", {}).pop(uid, None)
        save_clan_tracker(tracker)

    print(f"\n  {GN}✔{R} Quit: {success}  {RD}✘{R} Failed: {failed}")
    print(f"  {GR}·{R} Tracker updated in {CLAN_TRACKER_FILE}")


async def _try_login_with_region(rec, account_region, tag):
    uid = rec.get("uid")
    password = rec.get("pass") or rec.get("password")
    open_id = rec.get("open_id")
    access_token = rec.get("access_token")
    platform = rec.get("platform")

    if not open_id or not access_token:
        open_id, access_token, platform = await get_guest_token(uid, password)
        rec["open_id"] = open_id
        rec["access_token"] = access_token
        rec["platform"] = platform
    platform = int(platform or 4)

    cfg_local = build_region_cfg(account_region)

    login = None
    last_err = None
    async with _login_lock_for(str(uid)):
        for attempt in range(1, 5):
            try:
                login = await asyncio.to_thread(major_login, tag, open_id,
                                                access_token, cfg_local, platform, account_region)
                break
            except Exception as e:
                last_err = e
                wait = min(2.0 * attempt, 10.0)
                await asyncio.sleep(wait)
        if login is None:
            raise RuntimeError(f"{tag} major_login gave up: {last_err}")

    payload = decode_jwt_payload(login["jwt"]) if login.get("jwt") else {}
    lock_reg = (payload.get("lock_region") or "").upper()

    if lock_reg and lock_reg != account_region:
        account_region = lock_reg
        cfg_local = build_region_cfg(lock_reg)
        login = await asyncio.to_thread(major_login, tag, open_id,
                                        access_token, cfg_local, platform, lock_reg)

    ld = await asyncio.to_thread(get_login_data, tag, open_id, access_token,
                                 cfg_local, platform, login["jwt"])
    fields = login["fields"]
    ts = first_value(fields, 21, "varint")
    key_raw = first_value(fields, 22, "bytes") or first_value(fields, 22, "string")
    iv_raw = first_value(fields, 23, "bytes") or first_value(fields, 23, "string")
    if ts is None or key_raw is None or iv_raw is None:
        raise RuntimeError(f"{tag} missing key/iv/ts")

    return {
        "tag": tag, "uid": uid, "ingame_id": login["account_id"],
        "open_id": open_id, "access_token": access_token, "jwt": login["jwt"],
        "key": _to_bytes(key_raw), "iv": _to_bytes(iv_raw), "ts": ts,
        "game_server": ld["game_server"], "chat_server": ld["chat_server"],
        "server_url": login.get("game_url"), "name": rec.get("name", "?"),
        "cfg": cfg_local,
        "region": account_region,
    }


async def login_account(rec, cfg, tag):
    account_region = (rec.get("region") or REGION).upper()
    attempts = [account_region]
    for fallback in ("IND", "BD", "ME", "SG", "ID", "TH", "VN", "PK"):
        if fallback not in attempts:
            attempts.append(fallback)
    last_err = None
    for reg in attempts:
        try:
            acct = await _try_login_with_region(rec, reg, tag)
            if reg != account_region:
                rec["region"] = reg
            return acct
        except Exception as e:
            last_err = e
            if "implausible result" in str(e) or "HTTP" in str(e):
                rec["open_id"] = None
                rec["access_token"] = None
                rec["platform"] = None
                continue
            raise
    raise RuntimeError(f"{tag} login failed for all regions: {last_err}")


async def get_guest_token(uid, password, max_retries=6):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    versions = ['4.0.18P6', '4.0.19P7', '4.0.20P1', '4.1.0P3', '4.1.5P2', '4.2.1P8',
                '4.2.3P1', '5.0.1B2', '5.0.2P4', '5.1.0P1', '5.2.0B1', '5.2.5P3',
                '5.3.0B1', '5.3.2P2', '5.4.0P1', '5.4.3B2', '5.5.0P1', '5.5.2P3']
    models = ['SM-A125F', 'SM-A225F', 'SM-A325M', 'SM-A515F', 'SM-A725F', 'SM-M215F', 'SM-M325FV',
              'Redmi 9A', 'Redmi 9C', 'POCO M3', 'POCO M4 Pro', 'RMX2185', 'RMX3085',
              'moto g(9) play', 'CPH2239', 'V2027', 'OnePlus Nord', 'ASUS_Z01QD']
    android_versions = ['9', '10', '11', '12', '13', '14']
    languages = ['en-US', 'es-MX', 'pt-BR', 'id-ID', 'ru-RU', 'hi-IN']
    countries = ['USA', 'MEX', 'BRA', 'IDN', 'RUS', 'IND']
    ua = (f"GarenaMSDK/{random.choice(versions)}({random.choice(models)};"
          f"Android {random.choice(android_versions)};"
          f"{random.choice(languages)};{random.choice(countries)};)")
    headers = {
        "Host": "100067.connect.garena.com",
        "User-Agent": ua,
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "close",
    }
    data = {
        "uid": _normalize_uid(uid), "password": password,
        "response_type": "token", "client_type": "2",
        "client_secret": SECRET, "client_id": "100067",
    }
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, data=data) as r:
                    if r.status != 200:
                        last_err = f"HTTP {r.status}"
                        await asyncio.sleep(min(2.0 * attempt, 10.0))
                        continue
                    j = await r.json()
                    oid = j.get("open_id")
                    tok = j.get("access_token")
                    plat = j.get("platform", 4)
                    if oid and tok:
                        return oid, tok, int(plat or 4)
                    last_err = f"missing fields: {j}"
        except Exception as e:
            last_err = str(e)
        await asyncio.sleep(min(2.0 * attempt, 10.0))
    raise RuntimeError(f"guest token grant failed after {max_retries} tries: {last_err}")


def _fv(decoded, key):
    v = decoded.get(key) if isinstance(decoded, dict) else None
    if isinstance(v, dict) and "data" in v:
        return v.get("data")
    return v


AUTH_AES_KEY = bytes([0x19, 0x47, 0xB9, 0x74, 0xD9, 0x73, 0xF3, 0x7F,
                      0x42, 0x06, 0x01, 0x38, 0x42, 0x00, 0x10, 0x30])
AUTH_AES_IV = bytes([0x28, 0x7F, 0xCA, 0x7A, 0xF9, 0x67, 0xF3, 0x7A,
                     0x65, 0x02, 0x01, 0x10, 0x40, 0x40, 0x00, 0x30])
AUTH_CMD = 0x65


def _auth_region_byte(region):
    reg = str(region or "IND").upper()
    if reg == "IND":
        return 0x14
    if reg == "BD":
        return 0x19
    if reg == "ME":
        return 0x15
    return 0x15


async def build_auth_datagram(token, account_id, region=REGION):
    payload = token.encode("utf-8") if isinstance(token, str) else token
    p = 16 - (len(payload) % 16)
    data = AES.new(AUTH_AES_KEY, AES.MODE_CBC, AUTH_AES_IV).encrypt(
        payload + bytes([p]) * p)
    out = bytearray()
    out.append(AUTH_CMD & 0xFF)
    out.append(_auth_region_byte(region) & 0xFF)
    out += struct.pack(">Q", int(account_id) & 0xFFFFFFFFFFFFFFFF)
    out += struct.pack(">I", int(time.time()) & 0xFFFFFFFF)
    out += struct.pack(">i", len(data))
    out += data
    return bytes(out)


async def build_auth_packet(account_id, token, server_time, key, iv, region=REGION, typ="OnLine"):
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(token.encode(), 16)).hex()
    enc_len = f"{len(enc) // 2:08x}"
    reg = str(region).upper()
    if reg == "BD":
        pre_on, pre_chat = "7119", "9219"
    elif reg == "IND":
        pre_on, pre_chat = "7114", "9214"
    else:
        pre_on, pre_chat = "7115", "9215"
    if typ == "OnLine":
        return bytes.fromhex(pre_on + uid_hex + ts_hex + "00000000" + enc_len + enc)
    return bytes.fromhex(pre_chat + uid_hex + ts_hex + enc_len + enc)


async def send_keep_alive(region=REGION):
    reg = str(region).upper()
    return bytes.fromhex("0214" if reg == "IND" else ("0219" if reg == "BD" else "0215"))


CRC7_TABLE = bytes([
    0,9,18,27,36,45,54,63,72,65,90,83,108,101,126,119,25,16,11,2,61,52,47,38,
    81,88,67,74,117,124,103,110,50,59,32,41,22,31,4,13,122,115,104,97,94,87,
    76,69,43,34,57,48,15,6,29,20,99,106,113,120,71,78,85,92,100,109,118,127,
    64,73,82,91,44,37,62,55,8,1,26,19,125,116,111,102,89,80,75,66,53,60,39,
    46,17,24,3,10,86,95,68,77,114,123,96,105,30,23,12,5,58,51,40,33,79,70,
    93,84,107,98,121,112,7,14,21,28,35,42,49,56,65,72,83,90,101,108,119,126,
    9,0,27,18,45,36,63,54,88,81,74,67,124,117,110,103,16,25,2,11,52,61,38,
    47,115,122,97,104,87,94,69,76,59,50,41,32,31,22,13,4,106,99,120,113,78,
    71,92,85,34,43,48,57,6,15,20,29,37,44,55,62,1,8,19,26,109,100,127,118,73,
    64,91,82,60,53,46,39,24,17,10,3,116,125,102,111,80,89,66,75,23,30,5,12,
    51,58,33,40,95,86,77,68,123,114,105,96,14,7,28,21,42,35,56,49,70,79,84,
    93,98,107,112,121,
])

_DELTA = 0x9E3779B9
_ROUNDS = 16
_FIELD_SIZES = {0: 1, 1: 2, 2: 2, 3: 1, 4: 2}
_FIELD_NAMES = {0: "sendOption", 1: "cmd", 2: "orderId", 3: "flags", 4: "length"}

HDR_RELIABLE = 10
UDP_HEAD_AND_ENCRY_SIZE = 40
MTU_LIMIT = 1300
_SALT_LEN, _ZERO_LEN = 2, 7


def optimize_udp_socket(sock):
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)
    except Exception:
        pass


async def crc7_buff(crc, buf):
    c = crc & 0x7F
    for b in buf:
        c = CRC7_TABLE[((2 * (c & 0xFF)) ^ (b & 0xFF)) & 0xFF] & 0x7F
    return c & 0x7F


async def uleb_encode(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


async def tea_enc(v0, v1, k0, k1, k2, k3):
    s = 0
    for _ in range(_ROUNDS):
        s = (s + _DELTA) & 0xFFFFFFFF
        v0 = (v0 + (((((v1 << 4) & 0xFFFFFFFF) + k0) & 0xFFFFFFFF ^ ((v1 + s) & 0xFFFFFFFF) ^ (((v1 >> 5) + k1) & 0xFFFFFFFF)))) & 0xFFFFFFFF
        v1 = (v1 + (((((v0 << 4) & 0xFFFFFFFF) + k2) & 0xFFFFFFFF ^ ((v0 + s) & 0xFFFFFFFF) ^ (((v0 >> 5) + k3) & 0xFFFFFFFF)))) & 0xFFFFFFFF
    return v0, v1


async def tea_dec(v0, v1, k0, k1, k2, k3):
    s = (_DELTA * _ROUNDS) & 0xFFFFFFFF
    for _ in range(_ROUNDS):
        v1 = (v1 - (((((v0 << 4) & 0xFFFFFFFF) + k2) & 0xFFFFFFFF ^ ((v0 + s) & 0xFFFFFFFF) ^ (((v0 >> 5) + k3) & 0xFFFFFFFF)))) & 0xFFFFFFFF
        v0 = (v0 - (((((v1 << 4) & 0xFFFFFFFF) + k0) & 0xFFFFFFFF ^ ((v1 + s) & 0xFFFFFFFF) ^ (((v1 >> 5) + k1) & 0xFFFFFFFF)))) & 0xFFFFFFFF
        s = (s - _DELTA) & 0xFFFFFFFF
    return v0, v1


async def tea_cbc_encrypt(padded, key_bytes):
    k0, k1, k2, k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0, 4, 8, 12))
    out = bytearray(len(padded))
    prev_cipher = bytearray(8)
    prev_intermediate = bytearray(8)
    for i in range(0, len(padded), 8):
        xored = bytearray(8)
        for j in range(8):
            xored[j] = padded[i + j] ^ prev_cipher[j]
        e0, e1 = await tea_enc(struct.unpack_from("<I", xored, 0)[0],
                               struct.unpack_from("<I", xored, 4)[0], k0, k1, k2, k3)
        enc = bytearray(8)
        struct.pack_into("<I", enc, 0, e0)
        struct.pack_into("<I", enc, 4, e1)
        for j in range(8):
            out[i + j] = enc[j] ^ prev_intermediate[j]
        prev_cipher[:] = out[i:i + 8]
        prev_intermediate[:] = xored
        if i % 64 == 0:
            await asyncio.sleep(0)
    return bytes(out)


async def tea_cbc_decrypt(body, key_bytes):
    k0, k1, k2, k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0, 4, 8, 12))
    out = bytearray(len(body))
    prev_intermediate = bytearray(8)
    prev_cipher = bytearray(8)
    xored = bytearray(8)
    dec = bytearray(8)
    for i in range(0, len(body), 8):
        for j in range(8):
            xored[j] = body[i + j] ^ prev_intermediate[j]
        d0, d1 = await tea_dec(struct.unpack_from("<I", xored, 0)[0],
                               struct.unpack_from("<I", xored, 4)[0], k0, k1, k2, k3)
        struct.pack_into("<I", dec, 0, d0)
        struct.pack_into("<I", dec, 4, d1)
        for j in range(8):
            out[i + j] = dec[j] ^ prev_cipher[j]
        prev_cipher[:] = body[i:i + 8]
        prev_intermediate[:] = dec
        if i % 64 == 0:
            await asyncio.sleep(0)
    return bytes(out)


async def build_padded(content):
    pad_len = (8 - (len(content) + 10) % 8) % 8
    return bytes([pad_len, 0, 0]) + b"\x00" * pad_len + content + b"\x00" * 7


async def oicq_unpad(padded):
    if not padded or len(padded) < 8:
        return None
    if not all(padded[-1 - i] == 0 for i in range(7)):
        return None
    pad_len = padded[0] & 0x07
    s = 3 + pad_len
    e = len(padded) - 7
    return padded[s:e] if s < e else b""


async def encode_header(layout, so, cmd, oid, flags, length, k, v80):
    out = bytearray()
    for code in layout:
        value = {0: so, 1: cmd, 2: oid, 3: flags, 4: length}[code]
        if _FIELD_SIZES[code] == 1:
            out.append((value & 0xFF) ^ k)
        else:
            v = ((value & 0xFFFF) ^ v80) & 0xFFFF
            out.append(v & 0xFF)
            out.append((v >> 8) & 0xFF)
    return bytes(out)


async def layouts_from_mask(mask):
    s = str(mask).strip()
    try:
        ru = [int(c) for c in s]
    except ValueError:
        ru = [0, 1, 2, 3, 4]
    if sorted(ru) != [0, 1, 2, 3, 4]:
        ru = [0, 1, 2, 3, 4]
    return ru, [c for c in ru if c != 2]


async def build_packet(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    body = await tea_cbc_encrypt(await build_padded(content), key) if encrypted else content
    hdr = bytearray([msg_key, 0])
    for code in layout:
        value = {0: so, 1: cmd, 2: oid, 3: flags, 4: len(body)}[code]
        if _FIELD_SIZES[code] == 1:
            hdr.append((value & 0xFF) ^ k)
        else:
            v = ((value & 0xFFFF) ^ v80) & 0xFFFF
            hdr.append(v & 0xFF)
            hdr.append((v >> 8) & 0xFF)
    packet = bytearray(hdr + body)
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet)


async def build_hello_packet(text, key, layout):
    data = text.encode("utf-8")[:25]
    content = len(data).to_bytes(4, "little") + data + b"\x00" * 9
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    layout = [int(c) for c in str(layout).strip()]
    enc_body = await tea_cbc_encrypt(await build_padded(content), key)
    header_bytes = await encode_header(layout, 1, 1, 0, 1, len(enc_body), k, v80)
    packet = bytearray([0x63, 0x00]) + header_bytes + enc_body
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet).hex()


def _put_varint(out, v):
    v = int(v)
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    out.append(v & 0x7F)


def _put_zigvarint(out, v):
    z = (int(v) << 1) ^ (int(v) >> 63)
    _put_varint(out, z & 0xFFFFFFFFFFFFFFFF)


def _put_float_bits(out, f):
    bits = struct.unpack("<I", struct.pack("<f", float(f)))[0]
    _put_varint(out, bits)


def _put_string(out, s):
    raw = s.encode("utf-8") if isinstance(s, str) else s
    _put_zigvarint(out, len(raw))
    out += raw


def _rd_varint(b, p):
    v = i = 0
    while True:
        c = b[p + i]
        v |= (c & 0x7F) << (7 * i)
        i += 1
        if not c & 0x80:
            return v, p + i


def _zag(v):
    return (v >> 1) ^ -(v & 1)
def _put_varint(out, v):
    v = int(v)
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    out.append(v & 0x7F)


def _put_zigvarint(out, v):
    z = (int(v) << 1) ^ (int(v) >> 63)
    _put_varint(out, z & 0xFFFFFFFFFFFFFFFF)


def _rd_varint(b, p):
    v = i = 0
    while True:
        c = b[p + i]
        v |= (c & 0x7F) << (7 * i)
        i += 1
        if not c & 0x80:
            return v, p + i


def _zag(v):
    return (v >> 1) ^ -(v & 1)


async def crc7_buff(crc, buf):
    c = crc & 0x7F
    for b in buf:
        c = CRC7_TABLE[((2 * (c & 0xFF)) ^ (b & 0xFF)) & 0xFF] & 0x7F
    return c & 0x7F

def _tea_encrypt_len(n):
    t = 1 + _SALT_LEN + n + _ZERO_LEN
    r = t % 8
    return t + (8 - r if r else 0)


def _dg_size(token_len, reliable=True):
    zv = bytearray()
    _put_zigvarint(zv, token_len)
    body = len(zv) + token_len
    return (HDR_RELIABLE if reliable else 8) + _tea_encrypt_len(body)


def split_token_bytes(token_bytes):
    n = len(token_bytes)
    raw = int(n * 0.85)
    p1 = raw - (raw % 40)
    while UDP_HEAD_AND_ENCRY_SIZE + _dg_size(p1) > MTU_LIMIT and p1 > 40:
        p1 -= 40
    return token_bytes[:p1], token_bytes[p1:]


# New client (capture 2.133.18): token = PREPARE#0 (1060B) + PREPARE#1 (660B) + tail inside POST
JOIN_PREPARE_CHUNKS = (1060, 660)


def split_token_chunks(token_bytes):
    """-> (chunk0, chunk1, tail).  chunk0/chunk1 go in two RUDP PREPARE packets
    (oid 0 and 1), tail goes inside the POST (oid 2)."""
    n = len(token_bytes)
    c1, c2 = JOIN_PREPARE_CHUNKS
    if n < c1 + c2 + 1:
        c1 = max(20, (int(n * 0.584) // 20) * 20)
        c2 = max(20, (int(n * 0.364) // 20) * 20)
    return token_bytes[:c1], token_bytes[c1:c1 + c2], token_bytes[c1 + c2:]


def _pb_top_fields(raw):
    """Minimal protobuf walker -> {field_no: bytes|int} (last value wins)."""
    out = {}
    p = 0
    try:
        while p < len(raw):
            tag, p = _rd_varint(raw, p)
            f, w = tag >> 3, tag & 7
            if w == 0:
                v, p = _rd_varint(raw, p)
                out[f] = v
            elif w == 2:
                ln, p = _rd_varint(raw, p)
                out[f] = bytes(raw[p:p + ln])
                p += ln
            elif w == 1:
                p += 8
            elif w == 5:
                p += 4
            else:
                break
    except Exception:
        pass
    return out


def extract_client_version_code(join_token, default):
    """The server puts the expected client version code (e.g. 2019118527) in the
    prepare token: JWT payload -> MatchPrepareInfo (base64 protobuf) -> field 237.
    Reading it from the token keeps the join valid after every game update."""
    try:
        tok = join_token.decode() if isinstance(join_token, (bytes, bytearray)) else str(join_token)
        payload = tok.strip().split(".")[1]
        payload += "=" * (-len(payload) % 4)
        info = json.loads(base64.urlsafe_b64decode(payload))["MatchPrepareInfo"]
        raw = base64.b64decode(info + "=" * (-len(info) % 4))
        code = _pb_top_fields(raw).get(237)
        if isinstance(code, (bytes, bytearray)):
            code = code.decode("ascii", "ignore")
        if code and str(code).isdigit():
            return str(code)
    except Exception:
        pass
    return default


def _join_device_values(account_id):
    """Stable per-account values for the 4 device fields of the POST."""
    r = random.Random(int(account_id) ^ 0x5EED1234)
    dev_num = r.randint(11_000_000_000, 16_000_000_000)
    dev_tag = "NO" + "".join(r.choice("0123456789abcdef") for _ in range(10))
    session = r.randint(1 << 60, (1 << 61) - 1)
    return dev_num, dev_tag, session


def build_join_info_head(account_id, game_mode=15, match_mode=1, map_id=1,
                         country="IN", client_version="1.132.16",
                         client_version_code="2019121229",
                         client_url=("csoversea.stronghold.freefiremobile.com;"
                                     "0.0.0.0;34.126.76.45;34.87.177.14;"
                                     "34.87.170.230;35.185.183.57"),
                         room_id=0, match_id=0,
                         drift_bottle_owner_id=0, drift_bottle_owner_name="",
                         enable_antihack_tick=1, friend_count=0,
                         client_ip="", client_fingerprint="0",
                         session_tag=0, is_emulator=0):
    room = int(match_id or room_id)
    b = bytearray()

    _put_varint(b, int(account_id))
    _put_varint(b, room)
    b.append(1)
    b.append(int(game_mode) & 0xFF)
    _put_varint(b, room)
    b.append(int(map_id) & 0xFF)

    b.append(0)
    _put_varint(b, 0)
    _put_varint(b, 0)
    b.append(0)
    b.append(int(is_emulator) & 0xFF)
    b.append(0)
    b.append(1)
    b.append(2)
    b.append(3)
    b.append(int(enable_antihack_tick) & 0xFF)
    b.append(1)

    _put_string(b, country)
    _put_varint(b, 0)

    b.append(1)
    b.append(3)
    b.append(0)
    b.append(3)
    b.append(1)
    b.append(0)
    b.append(4)

    _put_string(b, client_version)
    _put_string(b, client_version_code)
    _put_string(b, client_url)

    b.append(0)
    b.append(0)
    _put_varint(b, int(friend_count))
    b.append(0)

    _put_varint(b, int(drift_bottle_owner_id))
    _put_string(b, drift_bottle_owner_name or "")

    b.append(1)
    _put_string(b, "")
    _put_string(b, "")

    b.append(0)
    _put_varint(b, 0)
    _put_varint(b, 0)

    b.append(0)
    b.append(0)
    b.append(0)

    _put_varint(b, 0)
    _put_string(b, "")
    _put_varint(b, 0)

    b.append(0)
    b.append(1)
    b.append(0)
    b.append(0)

    _put_varint(b, 0)
    _put_varint(b, 0)

    b.append(0)
    b.append(1)

    _put_string(b, "")
    _put_varint(b, 0)

    b.append(0)
    b.append(0)
    b.append(0)

    b.append(int(match_mode) & 0xFF)
    b.append(0)

    _put_varint(b, int(session_tag))

    b.append(2)
    b.append(0)

    _put_string(b, client_ip or "")
    _put_string(b, client_fingerprint or "")

    return bytes(b)


def build_join_post_body(account_id, token_part2, **kw):
    body = bytearray()
    body += build_join_info_head(account_id, **kw)
    _put_string(body, token_part2)
    return bytes(body)


async def build_join_match_startup(join_token, udp_key, match_code, account_id, block_val,
                                   server_ip="", region="BD",
                                   client_version="1.132.16",
                                   client_version_code="2019121229",
                                   access_token="",
                                   match_id=0, country="IN",
                                   map_id=1, game_mode=15, match_mode=1,
                                   client_fingerprint="0",
                                   session_tag=0,
                                   is_emulator=0):
    join_token = join_token.strip()
    udp_key_b = bytes.fromhex(udp_key)
    match_code = [int(c) for c in str(match_code).strip()]
    enc_token = join_token.encode("utf-8") if isinstance(join_token, str) else join_token
    client_version_code = extract_client_version_code(join_token, client_version_code)
    chunk0, chunk1, tail = split_token_chunks(enc_token)
    prepare_pkts = []
    for oid, chunk in enumerate((chunk0, chunk1)):
        prepare_body = bytearray()
        _put_string(prepare_body, chunk)
        prepare_pkts.append((await build_packet(
            random.randint(0x5A, 0x63), match_code, 2, 447, oid, 1,
            bytes(prepare_body), udp_key_b)).hex())
    post_body = build_join_post_body(
        account_id, tail,
        game_mode=game_mode, match_mode=match_mode, map_id=map_id,
        country=country,
        client_version=client_version,
        client_version_code=client_version_code,
        match_id=int(match_id or block_val),
        client_ip=server_ip.split(":")[0] if server_ip else "",
        client_fingerprint=client_fingerprint,
        session_tag=session_tag,
        is_emulator=is_emulator,
    )
    post_pkt = await build_packet(random.randint(0x5A, 0x63), match_code, 2, 448,
                                  len(prepare_pkts), 1, post_body, udp_key_b)
    return prepare_pkts, post_pkt.hex()


async def decode_packet(packet, key, mask=None):
    import itertools
    data = bytes(packet) if isinstance(packet, bytes) else bytes.fromhex(packet)
    if len(data) < 8:
        return None
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    crc_ok = (data[1] & 0x7F) == await crc7_buff(0, data[2:])
    if mask:
        ru, nr = await layouts_from_mask(mask)
        server_ru = [0, 2, 3, 4, 1]  # Capture verified: Server RUDP packets use this layout
        layouts = [("RUDP", ru), ("nonRUDP", nr)]
    else:
        layouts = [("RUDP", list(p)) for p in itertools.permutations([0, 1, 2, 3, 4])]
        layouts += [("nonRUDP", list(p)) for p in itertools.permutations([0, 1, 3, 4])]
    cands = []
    for kind, layout in layouts:
        off = 2
        f = {}
        ok = True
        for code in layout:
            size = _FIELD_SIZES[code]
            if off + size > len(data):
                ok = False
                break
            f[_FIELD_NAMES[code]] = (data[off] ^ k) if size == 1 else \
                ((data[off] | (data[off + 1] << 8)) ^ v80) & 0xFFFF
            off += size
        if not ok:
            continue
        if f["flags"] > 7 or f["sendOption"] > 7:
            continue
        if f["length"] != len(data) - off:
            continue
        body = data[off:off + f["length"]]
        content = None
        if f["flags"] & 1:
            if len(body) < 8 or len(body) % 8 != 0:
                continue
            content = await oicq_unpad(await tea_cbc_decrypt(body, key))
            if content is None:
                continue
        else:
            content = body
        score = (1 if crc_ok else 0) + (1 if content is not None else 0)
        cands.append({"kind": kind, "layout": layout, "headerLen": off, "msgKey": data[0],
                      "cmd": f["cmd"], "flags": f["flags"], "sendOrder": f["sendOption"],
                      "orderId": f.get("orderId"), "length": f["length"],
                      "content": content, "crcOk": crc_ok, "score": score})
    if not cands:
        return None
    cands.sort(key=lambda c: c["score"], reverse=True)
    return cands[0]


PROTOCOL = {0: "NONE", 1: "INIT", 2: "HEARTBEAT", 3: "MATCHMAKING", 4: "STATS", 5: "GROUP",
            6: "FRIEND", 7: "MAIL", 8: "INVENTORY", 9: "BACKPACK", 10: "ACTIVITY", 11: "ACCOUNT",
            12: "CLAN", 13: "PROFILE", 14: "ROOM", 15: "PRESENCE", 16: "ELITEPASS",
            17: "RECONNECTION", 18: "CHANNEL", 19: "STORE", 21: "PET", 22: "MANUAL",
            23: "CHAMPIONSHIP", 24: "ANTIADDICTION", 25: "FRESH", 26: "LINKAGE", 27: "ATTENDANCE",
            28: "LIMITEDEVENT", 29: "FFANTI", 30: "CHAT", 31: "CUP", 32: "VIPCARD", 34: "CREDITSCORE",
            35: "GAMESERVERMANAGER", 36: "MINIGAME", 37: "WORKSHOP", 38: "CUSTOMEVENT",
            39: "ACHIEVEMENT", 40: "GIN", 41: "WEAPONPOWER", 42: "CSRANKINGMATCH",
            43: "BRRANKINGMATCH", 44: "OCCUPATION", 45: "MODESTATS", 46: "HIPPOINVENTORY",
            47: "PRIME", 48: "TEAMTOPUP", 49: "RELAYMART", 50: "REMATCH", 51: "GOOGLE_PLAY",
            52: "LBS", 53: "SHAREDGACHA", 54: "ESPORTS", 55: "SOCIALHALL"}

GROUP_CMD = {0: "NONE", 1: "CREATE", 2: "INVITE", 3: "INVITE_NTF", 4: "ACCEPT", 5: "REFUSE",
             6: "JOIN_NTF", 7: "LEAVE", 8: "LEAVE_NTF", 9: "START", 10: "START_NTF", 11: "STOP",
             12: "STOP_NTF", 13: "DISMISS_NTF", 14: "GROUPINFO", 15: "READY", 16: "READY_NTF",
             17: "CHANGE", 18: "CHANGE_NTF", 19: "JOINROOM", 20: "SPECTATEROOM",
             21: "SHOWEMOTE", 22: "SHOWEMOTE_NTF", 33: "JOIN", 34: "JOINREQUEST_NTF",
             35: "KICKOUT", 44: "ACCEPTJOIN_NTF", 45: "START_ROOM_MATCHMAKING",
             46: "STOP_ROOM_MATCHMAKING", 47: "START_ROOM_MATCHMAKING_NTF",
             48: "STOP_ROOM_MATCHMAKING_NTF", 49: "CREATE_ROOM", 55: "MIGRATE_GROUP",
             56: "MIGRATE_GROUP_NTF", 57: "TRANSFER_LEADER", 58: "TRANSFER_LEADER_NTF",
             102: "GROUP_NOTIFY_102"}

MATCHMAKING_CMD = {0: "NONE", 1: "START", 2: "CANCEL", 3: "GROUPSTART", 4: "GROUPCANCEL",
                   5: "MATCHMAKINGSUSS_NTF", 6: "DROPMATCH", 7: "GAMEOPENINGINFO",
                   8: "CHECKINGAMEPLAYER", 9: "CLEARINGAMEPLAYER", 10: "ANTIADDICTION_NTF",
                   11: "START_NTF", 14: "STOP_NTF", 15: "RANKING_BANNED",
                   16: "TEAMMATE_RANKING_BANNED", 17: "CDT_HACKER_NTF",
                   18: "GETMATCHMAKINGINFO", 19: "PUNISHINGAMEPLAYER", 23: "SPECTATE"}

RECONNECTION_CMD = {0: "NONE", 1: "RECONNECT", 2: "TIMEOUT", 3: "MATCHMAKINGSUSS_NTF",
                    4: "CANCEL", 5: "GROUPINFO", 6: "LEAVEMATCH_NTF"}

STATS_CMD = {0: "NONE", 1: "MATCHSTATS_NTF", 2: "UPDATEMMR_NTF"}

CMD_TABLES = {3: MATCHMAKING_CMD, 4: STATS_CMD, 5: GROUP_CMD, 17: RECONNECTION_CMD}

UDP_CMD = {1: "UDP_HELLO", 2: "UDP_ACK", 3: "UDP_PING", 4: "UDP_BYEBYE", 5: "UDP_LONGTIMENOSEE",
           6: "MUDP_CONNECT_ACK", 100: "RUDP_JOIN_MATCH", 101: "RUDP_PLAYER_JOIN",
           102: "RUDP_PLAYER_QUIT", 103: "RUDP_MATCH_END", 107: "RUDP_DEAD",
           110: "RUDP_BATTLE_START", 116: "RUDP_SYNC_SCENE_INFO", 117: "RUDP_SAFE_ZONE",
           130: "RUDP_JOIN_MATCH_FINISHED", 551: "RUDP_QUICK_CHAT",
           1901: "RUDP_GRI_SYNC", 2000: "RUDP_SERVER_TIME",
           2001: "RUDP_MY_STATE", 2012: "RUDP_OTHER_STATES",
           447: "RUDP_JOIN_MATCH_PREPARE", 448: "RUDP_JOIN_MATCH_POST"}

LEAVE_REASONS = {0: "NORMAL", 1: "OFFLINE", 2: "DROPMATCH", 3: "ALLJOINROOM",
                 4: "SOLOJOINROOM", 5: "KICKOUT", 6: "MERGEGROUP", 7: "TIMEOUT"}


def describe(ptype, cmd):
    p = PROTOCOL.get(ptype, f"UNKNOWN_{ptype}")
    if isinstance(cmd, int):
        return f"{p}/{CMD_TABLES.get(ptype, {}).get(cmd, f'CMD_{cmd}')}"
    return p


def udp_cmd_name(cmd):
    return UDP_CMD.get(cmd, f"CMD_{cmd}")


def _to_bytes(v):
    if isinstance(v, bytes):
        return v
    if isinstance(v, str):
        try:
            return bytes.fromhex(v)
        except ValueError:
            return v.encode()
    if v is None:
        raise ValueError("cannot convert None")
    return bytes(v)


def _rbyte(region):
    reg = str(region or "IND").upper()
    return 0x14 if reg == "IND" else (0x19 if reg == "BD" else 0x15)


def _idc_entries(region):
    reg = str(region or REGION).upper()
    return [{1: "IDC1", 2: 75, 3: reg}, {1: "IDC2", 2: 123, 3: reg}]


class _F64:
    __slots__ = ("v",)
    def __init__(self, v):
        self.v = v & 0xFFFFFFFFFFFFFFFF


def _vi(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _one(field, v):
    if isinstance(v, dict):
        body = _pb(v)
        return _vi((field << 3) | 2) + _vi(len(body)) + body
    if isinstance(v, _F64):
        return _vi((field << 3) | 1) + v.v.to_bytes(8, "little")
    if isinstance(v, int):
        return _vi(field << 3) + _vi(v)
    if isinstance(v, (str, bytes)):
        b = v.encode() if isinstance(v, str) else v
        return _vi((field << 3) | 2) + _vi(len(b)) + b
    raise TypeError(type(v))


def _pb(fields):
    out = bytearray()
    for f, v in fields.items():
        if isinstance(v, list):
            for it in v:
                out += _one(f, it)
        else:
            out += _one(f, v)
    return bytes(out)


def _br_rbyte(region):
    r = str(region or "BD").upper()
    return 0x19 if r == "BD" else (0x14 if r == "IND" else 0x15)


def _br_frame(ptype, region, proto, key, iv):
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(proto, 16))
    return bytes([ptype, _br_rbyte(region)]) + len(enc).to_bytes(4, "big") + enc


def _br_idc(reg, pings=(75, 123)):
    return [{1: "IDC1", 2: pings[0], 3: reg},
            {1: "IDC2", 2: pings[1], 3: reg}]


_C_S1 = "0200044B122D3B02010000000000000000000000000000E3172CED00"
_C_14_1 = b"\x32" + bytes([len(_C_S1)]) + _C_S1.encode() + b"\x30\x30" * 3
_C_14_3 = bytes.fromhex(
    "7e585c521207074f5d030c5c545104570455070f0a555a085201095701025b560601545606010f07100802487d5c4043481e07"
    "1f081a1709034c0757787500566b45627e7a6548407565577a700e7708627a047e7e041005447b5d655070547e437c607f7656"
    "5675704e5877525b5a5b515662410a105f5c5a4c1e637f1c7147430b4f6c557778605b67416b50635850500056575e005a7606"
    "057005067e0c15060045455e56447a665a6672694b5046524b057b79427c715560577b575f0a120e4b470e631b536262186b0f"
    "73406359475343795c481d7918564b47790c13054d1d714b5d75451740515f7e586d414e40595a03000e654e0741507a091b08"
    "4c6668777b1c4c676517505d6e7a4c4e7d7c791f5269057f42440207041005004d7e5c5977037d4a631f560255026b7a647e6b"
    "0007015503746353500e1a0048701a0153626506774f18065e0558610457421856007313771b60010b140745554d7f50477d68"
    "770662600646696876026242541c4a49037f74750a1204074f487402135059457f517b415266604a434506064e79004c5a7b4f"
    "700d14044a58454a5a7c5e5f5b764354425e1267735041537d6041180a6d694305"
)
_C_14_7 = bytes.fromhex("1d02474b420204030506171d677c716374687d5f557051565753")
_C_14_11 = b"\x03" + (
    "bbSQ69i8H3F5AdV2KyoVlWj2cgPtsEL3Pi8QcWkc/NJiGxtxXsmeZDDwFPKPbvd56sULGeaD3qha9S6hKIkIb3oXVAAFErlI76uU2p2AqNdJyaucxz1ba5ecHPCBohQR6E5Y1UzpsgpxutURpI8pbqY0tCpeL1bOT+F5UaysgFmTeoIalHxxEYPQx7OVJHElCV5el0vpIs98JSA3nB8FWin6ckz5Fd0sG4n2g0B7OUOvcreqilCT737xI24wPxLdidSr1AJ2MK0/m3ugV1iqzPXhttKyvfmMNVY8DoXBBUcYt3vpK7mgbnietrOqJIbJC3O4ygX6IWl/hkp+ngsjfeOZSornpzFnxM/kkqZgZjVOweXe61FRU6JsGSeTeY63kqA/mbCPfdwodSYJE2hXfVJofxRG1644gFPYRkCPUjJazd2l9WAh9kd86kYbjphbxwz55ciWvZ3sDJR11W96ezyxJPhJPD8FQoQVmno6BP4e7QI1xe+h35bkS1epZq6K6xUP5YtHFvqbhARMNQKUYYzXQWRFMNL1JgAeMJNO0+eCPL57+RXzRKtlgM/rVsIWhNw8Oo9SdP+7wsGrMK+HIOJaF1apAXNRQ9mCqxI="
).encode()

def pkt_create_team_br(region, client_version, key, iv, group_mode=1):
    reg = str(region or "IND").upper()
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("01"), 3: group_mode, 4: 3, 5: "en",
            8: _br_idc(reg),
            9: 1,
            10: bytes.fromhex("01090a0b1219202729"),
            11: 2, 13: 1,
            14: {
                1: "08FBA33B4BABE2790205390333330000009700050092005F72697EB2134DCBB2467625142201040e38e848dc0e748c3f6aa04d81000000ff1113090dcacfa16d",
                2: 478,
                3: "7e585d55110201440555560d0103035104575b0e0d0d0d040708050206010201050c0452045600541b0605487d5c41444b1b0114061d1709034d00547d730b586c45627e7b624b45736e597d700e770965790178750a1705447b5c62537552754d7b607f7657517675485379555b5a5b505161440c1b515b5a4c1e62781f7441480648636a664100414754425b4163134b7948450a68777f5f416a1e47080f10000b4b425e56447b6159637462455746524b047c7a477a7a5b67577b575e0d110b4d4c00641b5362631f680a754b6d5e475343785b4b187f13584c47790c12024e187740537245174050587d5d6b4a4047595a030109664b014a5e7d091b084d616b727d1742606517505c6979494876727e1f526904784141040c0a1705004d7f5b5a72057644641f56025405687f62756507070155027360565605140748701a00546160007c411f065e0559660752441358077313771a67020e120c4b524d7f50467a6b7200696e01466968770561475217444e037f74740d11010144467302135058427c547d4a5c61604a434401054b7f0b425d7b4f700c13074f5e4e445d7c5e5f5a71405144551c60735041527a63441e01636e4305",
                4: "y[Z]", 6: 12, 7: "15686677735a7506101c",
                8: str(client_version or "1.132.9"), 9: 3, 10: 1,
                11: "036262535136377541744a7369416456324b796f566c6635484c354651547049535a717050414561414156744d436a7555533853514a492f42594f6b5075326e34595836376f4862364d3161594c352b6e745a67446a7a6339786876524674344f686d794271696e7a70417a665135486555476e5a5344374b77746f6d786a70363377347279547a2b595442792f6c4c676d356738745a784f6d51474433484d303974456a6142332b3071445a68432f752b34616671504c4531355077794e6f71677a7a66786d57787030574d4377584d347a685066354d52566676747a763056592b6a416a4768383045664e392f55366b377530314a54527374747564333977493078765a48727247437870547455584b4a38354a656844797a2f53474a4a49455a6b754141535a2f6f706c42764b2b314a70367578776a70377176414a652f4e664d75347450786343646f5573444f535351476f6d634f2f6f3569795063796b68437544777a477a536f774a6b6d494a7833345a456637624f72494f6130747937736e692f536630353638655367585a544664414143307a6c747141386167695772624955392f4c41474278727a496e62415235524b346d4b426d6d2b74784c462b6f544d6b627032776a626d63497a66524c363646715339515a30646c2b6c7a6861446a4d6477342f6747776f7241777a346e7939725744466e3577515670617a4a4778615964654b564843594b4b6c5a542b74736e632b597062596437696361316b6a442f462f4c45354a485233776f56317933754a385a733873483178384446647a32692b586461383030663761507954685554344958566e4257634d5676724f4152634c2b416566594e6a5633485339385846493967506e647a6f4c30727847614e6c716f42694770617771502f665667786d46496f4f4b773d3d",
            },
            19: 329, 21: bytes.fromhex("374f521955"),
            24: {1: 21}, 27: "a_6534489873065906362",
        }
    }
    return _br_frame(0x05, reg, _pb(fields), key, iv)


async def has_ssan_zig(n):
    z = (int(n) << 1) & 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while z >= 0x80:
        out.append((z & 0x7F) | 0x80)
        z >>= 7
    out.append(z & 0x7F)
    return bytes(out)

async def build_br_match_startup(token, udp_key, match_code, account_id, block_val,
                                 server_ip="", region="BD", client_version="1.132.9",
                                 client_version_code="2019118527", access_token=""):
    token = token.strip()
    client_version_code = extract_client_version_code(token, client_version_code)
    udp_key_b = bytes.fromhex(udp_key)
    match_code_list = [int(ch) for ch in str(match_code).strip()]

    thunder_jwt = token[:660] if len(token) > 660 else token
    sharma_jwt = token[660:] if len(token) > 660 else ""
    encoded_thunder_jwt = thunder_jwt.encode() if isinstance(thunder_jwt, str) else thunder_jwt
    encoded_sharma_jwt = sharma_jwt.encode() if isinstance(sharma_jwt, str) else sharma_jwt

    garena420 = (await has_ssan_zig(len(encoded_thunder_jwt))) + encoded_thunder_jwt
    reg = str(region).upper() if region else "BD"

    # Exact BR csoversea block from engine.py
    csoversea_block = bytes.fromhex(
        "ca0163736f7665727365612e7374726f6e67686f6c642e66726565666972656d6f62696c652e636f6d"
        "3b302e302e302e303b33342e3132362e37362e34353b33342e38372e3137372e31343b33342e38372e"
        "3137302e3233303b33352e3138352e3138332e35370000000000000100000000000000000000000001"
        "00000000000100010000000100b09df8c5fad88bdf110200"
    )

    mid = bytes.fromhex('0000000001000102030101') + (await has_ssan_zig(len(reg))) + reg.encode()
    mid += bytes.fromhex('0001030003000004')
    mid += (await has_ssan_zig(len(client_version))) + client_version.encode()
    mid += (await has_ssan_zig(len(client_version_code))) + client_version_code.encode()
    mid += csoversea_block

    clean_ip = server_ip.split(':')[0] if server_ip else "0.0.0.0"
    mid += (await has_ssan_zig(len(clean_ip))) + clean_ip.encode()

    # logic.py fix: SessionKeyHandshakeHex ko empty ("") rakhna hai taaki gameplay packets decrypt ho sakein
    mid += await has_ssan_zig(0)

    mid += (await has_ssan_zig(len(encoded_sharma_jwt))) + encoded_sharma_jwt

    tg_garena420 = (
        (await uleb_encode(int(account_id))) +
        (await uleb_encode(int(block_val))) +
        (await uleb_encode(1)) +
        (await uleb_encode(1)) +  # BR Mode = 1
        (await uleb_encode(int(block_val))) +
        (await uleb_encode(1)) +
        mid
    )

    process = await build_packet(0x5E, match_code_list, 2, 447, 0, 1, garena420, udp_key_b)
    loading = await build_packet(0x5A, match_code_list, 2, 448, 1, 1, tg_garena420, udp_key_b)
    return [process.hex()], loading.hex()


_BRR_14_1 = "088B823F5EADA61E020101000000000000130002001100014F7328B60F0000004676251400000000000000000000000000000000000000ff00000000cacfa16d"
_BRR_14_3 = (
    "7e585b531407064e5c060f5c545605510454060e0f565a0855000f5700035a530501545107070f061109074b7d5c47424e1e"
    "061e091f1409034b0651787401576e46627e7d644e407464567f730e770f637c047f7f051506447b5a645670557f4279637f"
    "76515773704f597657585a5b565764410b115e59594c1e647e1a714642094a606a66470644425348544360134b7f4e400f6f"
    "7d705d426a1e410e0a150701447c7d404954417d7c43047e42537d64797c07467f780c5c6e0e797e0b140e4a460f66185362"
    "65196d0f7241625c4453437e5d4e1d7819574e44790c14044b1d704a5c70461740565e78586c404f455a5a03070f634e0640"
    "517f0a1b084b734f02707b5b4f79080300447a664575624c725b7d5552565b5c02051506004d060f475f4e737f7d5f0c6773"
    "42414c7066536701705f70615d4c510f1b054b701a0652646507764e1d055e055f600257431957057013771c61070b150644"
    "504e7f50407c6e770763610345696871036442551d4b4c007f74720b1404064e49710113505e4479517a405363634a434207"
    "004e78014d5f784f700a15024a59444b5f7f5e5f5c774554435f1362705041547c6641190b6c6c4005"
)
_BRR_14_7 = "1c07444b420505050507161c627f716373697b5f547150535453"
_BRR_14_11 = (
    "bbSQ68RnTqvPAtV2KyoVlUpGpMXJXdsTiFVIfJ+7BSOgmZQUjUvIfl0abSNF8A1HaobXTtLCKIlke271rUesYIqWs6tBxcqptWSE"
    "Nyp+OpIiHEebgPPkp8mJfTKx7/xyTOd5+r5nUtDiWOsvk4x70kFRzYYsXslFyxgcs7i+Gd8pistEh4oIKBhK/pqObAPonP2MRfyk"
    "XVlwr2aqYNWaiKvwg160yg5QMrxBhKPEktDUEREOLOOqTn7BgyPCchOSmO3O8665pTjHzZx4wKV+Hz7KcuPNqZMWBrsFwcw8/eAC"
    "ZfvSWDZKhXivvchspGQatFjdQV83z+czsP+ALOPx2Rvf1Yw1LAp5PgOw2clCOQ9hOxyyv8mq4RDK1cJDGOT/L8xrv08eZpExjA7g"
    "5P6uf0B8To3U8sKTKHevbdoRAC/lUfWL9PaS6jLp9cN9VLgpe1/xpLkc8dw9X4PpGswKOeeuR2Vm8oX15lhOWj3oLMfzgXssimHx"
    "rAQrRG/nHre5Nn4cXhnA/MAG3SrDErspw+lquHeq4ZGjUpxo+fjKk2SymcYgAO2RW0IsyV9b9vJ5j771OZd2PJs05ThGtVgFA/hW"
    "g/tAmYv5S0y4y52b1AOiaqtkmp6HNjguqYIaE90v5uOmlBOBeMwMD/Lb3mRs9vQRTZNxN3nsQ/2FZwMbt52n3pUNmSvfLyacmJ1n"
    "Zy2LDTIXAbRXgk561x4="
)

def pkt_create_team_br_ranked(region, client_version, key, iv):
    reg = str(region or "IND").upper()
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("01"), 3: 1, 4: 3, 5: "en",
            8: [{1: "IDC2", 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 3: reg}],
            9: 2,
            10: bytes.fromhex("01090a0b1219202729"),
            11: 1, 13: 1,
            14: {
                1: _BRR_14_1,
                2: 181,
                3: bytes.fromhex(_BRR_14_3),
                4: "vYY]", 6: 12,
                7: bytes.fromhex(_BRR_14_7),
                8: str(client_version or "1.132.11"), 9: 6, 10: 1,
                11: b"\x03" + _BRR_14_11.encode(),
            },
            19: 329, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
                 {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
        }
    }
    return _br_frame(0x05, reg, _pb(fields), key, iv)


def br_ranked_start_squad_pkt(uid, region, key, iv):
    reg = str(region or "IND").upper()
    return _br_frame(0x05, reg,
                     _pb({1: 9, 2: {1: int(uid),
                                    7: [{1: "IDC2", 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 3: reg}]}}),
                     key, iv)

async def build_br_ranked_match_startup(token, udp_key, match_code, account_id, block_val,
                                        server_ip="", region="BD", client_version="1.132.9",
                                        client_version_code="2019118527", access_token=""):
    token = token.strip()
    client_version_code = extract_client_version_code(token, client_version_code)
    udp_key_b = bytes.fromhex(udp_key)
    match_code_list = [int(ch) for ch in str(match_code).strip()]

    thunder_jwt = token[:660] if len(token) > 660 else token
    sharma_jwt = token[660:] if len(token) > 660 else ""
    encoded_thunder_jwt = thunder_jwt.encode() if isinstance(thunder_jwt, str) else thunder_jwt
    encoded_sharma_jwt = sharma_jwt.encode() if isinstance(sharma_jwt, str) else sharma_jwt

    garena420 = (await has_ssan_zig(len(encoded_thunder_jwt))) + encoded_thunder_jwt
    reg = str(region).upper() if region else "BD"

    # BR RANKED csoversea block (captured from real BR Ranked match)
    # last part = zigzag(.NET ticks) timestamp, dynamic banaya hai
    csoversea_head = bytes.fromhex(
        "ca0163736f7665727365612e7374726f6e67686f6c642e66726565666972656d6f62696c652e636f6d"
        "3b302e302e302e303b33342e3132362e37362e34353b33342e38372e3137372e31343b33342e38372e"
        "3137302e3233303b33352e3138352e3138332e35370000000000000100000000000000000000000001"
        "00000000000100000000000200"
    )
    ticks = 621355968000000000 + (time.time_ns() // 100)
    csoversea_block = csoversea_head + (await has_ssan_zig(ticks)) + bytes.fromhex("0200")

    mid = bytes.fromhex('0000000000000101060101') + (await has_ssan_zig(len(reg))) + reg.encode()
    mid += bytes.fromhex('0001030001000004')
    mid += (await has_ssan_zig(len(client_version))) + client_version.encode()
    mid += (await has_ssan_zig(len(client_version_code))) + client_version_code.encode()
    mid += csoversea_block

    clean_ip = server_ip.split(':')[0] if server_ip else "0.0.0.0"
    mid += (await has_ssan_zig(len(clean_ip))) + clean_ip.encode()

    # logic.py fix: SessionKeyHandshakeHex ko empty ("") rakhna hai taaki gameplay packets decrypt ho sakein
    mid += await has_ssan_zig(0)

    mid += (await has_ssan_zig(len(encoded_sharma_jwt))) + encoded_sharma_jwt

    tg_garena420 = (
        (await uleb_encode(int(account_id))) +
        (await uleb_encode(int(block_val))) +
        (await uleb_encode(1)) +
        (await uleb_encode(1)) +  # BR Mode = 1
        (await uleb_encode(int(block_val))) +
        (await uleb_encode(1)) +
        mid
    )

    process = await build_packet(0x5E, match_code_list, 2, 447, 0, 1, garena420, udp_key_b)
    loading = await build_packet(0x5A, match_code_list, 2, 448, 1, 1, tg_garena420, udp_key_b)
    return [process.hex()], loading.hex()

# ── CS RANKED (captured from the real client: GROUP_05.json, byte-exact) ──────────
_CSR_14_1 = "080380376341081B02010100000000000008000200060000C15C55820F0000004676251400000000000000000000000000000000000000ff00000000cacfa16d"
_CSR_14_3 = (
    "7e585a571707014d5104005c54570152045305030d595a0854040c57070057510a01545003040f01120405447d5c4646"
    "4d1e011d041d1b09034a02527873025a6c49627e7c604d4073675b7d7c0e770e677f04787c081709447b5b605570527c"
    "4f7b6c7f7650537070485a7b55575a5b575367410c12535b564c1e657a1971414104486f6a6646024742544b59416f13"
    "4b7e4a430f687e7d5f4d6a1e400a091500024973614f62657860731a5c59650c7c5f6c195c0067524f5f7b747e7b0f17"
    "0e4d450264175362641d6e0f75426f5e4b53437f594d1d7f1a5a4c4b790c1500481d77495172491740575a7b586b4342"
    "47555a03060b604e01435c7d051b084a477660706270075a510166435e7475424f725f5768617f7c715264081709004d"
    "4f7d1b62075d73025c4b6b626b5670656b1e42015d6959796758600c160744701a075667650075431f0a5e055e640157"
    "441a5a077f13771d65040b12054952417f5041786d7700606c014a696870076742521e464e0f7f74730f1704014d4473"
    "0e13505f407a517d435e616c4a434303034e7f02405d774f700b11014a5e47465d705e5f5d734654445c1e607f504155"
    "7865411e08616e4f05"
)
_CSR_14_4 = "{[V]"
_CSR_14_7 = "11054b4b420401060500151160707163726d785f53725d515b53"
_CSR_14_11 = (
    "bbSQ6zjSrMHOAtV2KyoVlfw7SfDWq7Fx5w/Mv7C91CYs+T4unhxBb7ZEJFHdgJJtTCVjjtMix5QYc4zAcA0S1FHPVU/lTI8hBcDZ"
    "ABnz3bHyksVxJuq3Ek6Uf+Swut3usu0qp/6W5rZE0hKpuO326C1+kyPZjX05RFNdFou5At/9bevayfxTzJ9d4lEVg9aYmHUuDzco"
    "ufPDTRMbTU91Mp2WghnpyFucZ2upkcpeIXkFtcuUZ1ClbYEmjJU85JsA1OLhBtmWDJP6fc+cpAqH4/JfYm5ARKF7/OwE0YoChCHY"
    "4YjdlyZ+3MSy8x2zB0J/DTjJkV1p61xcFpmGzBvMzeCjjkl/gbbdHmmwqZf6jvQABjRVN1ybWHtm5L14gRc8CvaQ2k8YvPa/kVDA"
    "WgOpztTRJFu+KbwcX6K0V5Suj++tZE0hTOC0Rd2ZFOchT9VgWrYP5KFgKCLlSGNgNFmfO1WsKqmg6puyf9ZH+x7WqfKN5R+N0yoM"
    "zjqoaUp9xhEn/fNrhATf1pFR1rsQjZYYTwLt3DhdfL9wskRWavofPgtkYC5fsUdQxFvFZzSM8no//jrH3y9l/KiCy5hqbogUg3M4"
    "W/vC/3HFnux1uM+HO0VIPCv2uSAGrH0dzq0IpHEQ/62Hpc+97ob9jB+8hmhaniyx1ZR8pscfNgraq49rmvmebBhDBZBE5AQvtv9D"
    "2eFuJMoygTrk9y7MQA=="
)


def pkt_create_team_cs_ranked(region, client_version, key, iv):
    reg = str(region or "BD").upper()
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("01"), 3: 15, 4: 3, 5: "en",
            8: [{1: "IDC2", 2: 1, 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 2: 1, 3: reg}],
            9: 6,
            10: bytes.fromhex("01090a0b1219202729"),
            11: 1, 13: 1,
            14: {
                1: _CSR_14_1,
                2: 151,
                3: bytes.fromhex(_CSR_14_3),
                4: _CSR_14_4, 6: 12,
                7: bytes.fromhex(_CSR_14_7),
                8: str(client_version or "1.132.13"), 9: 6, 10: 1,
                11: b"\x03" + _CSR_14_11.encode(),
            },
            19: 324, 20: 43, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
                 {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
        }
    }
    return _br_frame(0x05, reg, _pb(fields), key, iv)


def cs_ranked_start_squad_pkt(uid, region, key, iv):
    """START matchmaking in squad (op 9)."""
    reg = str(region or "BD").upper()
    return _br_frame(0x05, reg,
                     _pb({1: 9, 2: {1: int(uid),
                                    7: [{1: "IDC2", 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 3: reg}]}}),
                     key, iv)


def cs_ranked_cancel_pkt(uid, region, key, iv):
    """CANCEL matchmaking in squad (op 11)."""
    reg = str(region or "BD").upper()
    return _br_frame(0x05, reg, _pb({1: 11, 2: {1: int(uid)}}), key, iv)


def ask_game_mode_menu():
    print(f"\n  {CY}?{R} {B}Choose Game Mode:{R}")
    print(f"    {GN}1.{R} {WH}Clash Squad (CS){R}")
    print(f"    {GN}2.{R} {WH}Battle Royale (BR){R}")
    print(f"    {GN}3.{R} {WH}Battle Royale Ranked (BR Ranked){R}")
    print(f"    {GN}4.{R} {WH}Clash Squad Ranked (CS Ranked){R}")
    try:
        raw = input(f"  {CY}›{R} ").strip()
    except (EOFError, KeyboardInterrupt):
        return "CS"
    if raw == "4" or raw.upper().replace(" ", "_") in ("CSR", "CS_RANKED"):
        return "CS_RANKED"
    if raw == "3" or raw.upper() in ("BRR", "BR_RANKED", "BR RANKED"):
        return "BR_RANKED"
    if raw == "2" or raw.upper() == "BR":
        return "BR"
    return "CS"


def br_create_squad_pkt(region, client_version, key, iv):
    reg = str(region or "IND").upper()
    f = {
        1: 1,
        2: {
            2: b"\x01", 3: 15, 4: SQUAD_PLAYERS - 1, 5: "en",
            8: _br_idc(reg), 9: 1,
            10: bytes.fromhex("01090a0b12191a202729"),
            11: 1, 13: 1,
            14: {1: _C_14_1, 2: 40, 3: _C_14_3, 4: "w\\Z]", 6: 12, 7: _C_14_7,
                 8: client_version or "1.132.9", 9: 6, 10: 2, 11: _C_14_11},
            19: 329, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
                 {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
            30: ("https://dl-ind-production.freefiremobile.com/"
                 "2832022628717E276054_7104117490_107_1767713981_0"),
        },
    }
    return _br_frame(0x05, reg, _pb(f), key, iv)

def lw_create_duo_pkt(region, client_version, key, iv):
    reg = str(region or "IND").upper()
    f = {
        1: 1,
        2: {
            2: b"\x01", 3: 43, 4: 1, 5: "en",
            8: _br_idc(reg), 9: 1,
            10: bytes.fromhex("01090a0b12191a202729"),
            11: 1, 13: 1,
            14: {1: _C_14_1, 2: 40, 3: _C_14_3, 4: "w\\Z]", 6: 12, 7: _C_14_7,
                 8: client_version or "1.132.9", 9: 6, 10: 2, 11: _C_14_11},
            19: 329, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
                 {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
            30: ("https://dl-ind-production.freefiremobile.com/"
                 "2832022628717E276054_7104117490_107_1767713981_0"),
        },
    }
    return _br_frame(0x05, reg, _pb(f), key, iv)


def br_join_team_pkt(code, region, client_version, key, iv):
    reg = str(region or "IND").upper()
    field9 = {1: _C_14_1, 2: 40, 3: _C_14_3, 4: "w\\Z]", 6: 12, 7: _C_14_7,
              8: client_version or "1.132.9", 9: 6, 10: 2, 11: _C_14_11}
    f = {1: 4, 2: {
        4: bytes.fromhex("01090a0b121619201d2729"),
        5: str(code), 6: 6, 8: 1,
        9: field9,
        11: _br_idc(reg, (99, 136)),
        13: "en", 16: bytes.fromhex("374f521955"),
        20: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
             {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
        27: {1: 2, 2: 4}}}
    return _br_frame(0x05, reg, _pb(f), key, iv)


def br_start_squad_pkt(uid, region, key, iv):
    reg = str(region or "IND").upper()
    return _br_frame(0x05, reg,
                     _pb({1: 9, 2: {1: int(uid), 7: _br_idc(reg)}}),
                     key, iv)


async def send_op31(group_id, region, key, iv):
    fields = {1: 31, 2: {1: int(group_id)}}
    pkt = f"05{_rbyte(region):02x}"
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), pkt, key, iv)


async def GeneRaTePk(Pk, N, K, V):
    PkEnc = await EnC_PacKeT(Pk, K, V)
    _ = await DecodE_HeX(int(len(PkEnc) // 2))
    if len(_) == 2:
        HeadEr = N + "000000"
    elif len(_) == 3:
        HeadEr = N + "00000"
    elif len(_) == 4:
        HeadEr = N + "0000"
    elif len(_) == 5:
        HeadEr = N + "000"
    else:
        HeadEr = N + "0000"
    return bytes.fromhex(HeadEr + _ + PkEnc)

async def _build_state_header(msg_key, cmd, body, key_bytes, layout):
    k = key_bytes[0]
    v80 = ((k << 8) | k) & 0xFFFF
    h = bytearray()
    h.append(msg_key & 0xFF)
    h.append(0x00)
    for code in layout:
        value = {0: 0, 1: cmd, 3: 0, 4: len(body)}[code]
        if _FIELD_SIZES[code] == 1:
            h.append((value & 0xFF) ^ k)
        else:
            v = ((value & 0xFFFF) ^ v80) & 0xFFFF
            h.append(v & 0xFF)
            h.append((v >> 8) & 0xFF)
    h[1] = await crc7_buff(0, bytes(h[2:]) + body) & 0x7F
    return bytes(h)


async def EnC_PacKeT(HeX, K, V):
    return AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(HeX), 16)).hex()


async def DecodE_HeX(H):
    R = hex(H)
    F = str(R)[2:]
    if len(F) == 1:
        F = "0" + F
        return F
    else:
        return F


SEND_HZ = 1.0
MOVE_INTERVAL = 1.0 / SEND_HZ
WALK_SPEED = 5150.0
STEP_PER_TICK = WALK_SPEED / SEND_HZ
ZONE_RADIUS_SCALE = 1000.0

RANDOM_MOVE_HZ = 2.0
RANDOM_STEP_MIN = 250
RANDOM_STEP_MAX = 650
RANDOM_Y_JITTER = 60

CMD_PLAYER_JOIN = 101
CMD_MATCH_END = 103
CMD_DEAD = 107
CMD_SAFE_ZONE = 117
CMD_SERVER_TIME = 2000
CMD_MY_STATE = 2001
CMD_OTHER_STATES = 2012
CMD_QUICK_CHAT = 551
CMD_GRI_SYNC = 1901
CMD_FORCE_SYNC = 144            # RUDP_FORCE_SYNC_PLAYER_STATE   [pid, kind, zz x, zz y, zz z, ...]
CMD_TELEPORT = 145              # RUDP_TELEPORT_PLAYER           [pid, kind, zz x, zz y, zz z, ...]
CMD_ACTIVE_SKILL_STATE = 250    # RUDP_SYNC_ACTIVE_SKILL_STATE   (server answer to our 248)
CMD_PRESET_INFO = 1658          # RUDP_S2C_SyncPresetInfo        (contains this character's active skill id)
CMD_USE_SKILL_FAIL = 823         # RUDP_USE_ACTIVE_SKILL_FAIL (empty body)
CMD_AUTOFLIGHTBOMB = 538        # RUDP_SYNC_AUTOFLIGHTBOMB_CREATE (what the captured skill 5506 spawns)

PHASE_PREPARE = 1
PHASE_SPAWN = 2
PHASE_FIGHT = 3
PHASE_TRANSITION = 4
PHASE_ROUND_END = 5

POSE_STANDING = 0
POSE_DASHING = 2

QUICK_CHAT_FOLLOW = 1
QUICK_CHAT_HELP = 2


def _f32_bits(f):
    return struct.unpack("<I", struct.pack("<f", float(f)))[0]


def build_player_state_upload(player_id, pos, rot, tdir, vel, aim_float,
                              server_time, physx_state=0, physx_pose=0,
                              platform=0, low_grav=0, ping=0,
                              jump=0, slide=0, custom=0):
    """cmd 2001 client->server body. Layout verified byte-exact against capture
    (1634/1634 frames): aim vector is 3 float32 bit-patterns written as VARINTS,
    last field is the client time in ms."""
    o = bytearray()
    _put_varint(o, int(player_id))
    for v in (pos[0], pos[1], pos[2], rot[0], rot[1], rot[2],
              tdir[0], tdir[1], vel[0], vel[1], vel[2]):
        _put_zigvarint(o, int(v))
    o.append(physx_state & 0xFF)
    o.append(physx_pose & 0xFF)
    for a in aim_float:
        _put_varint(o, _f32_bits(a))
    _put_varint(o, int(platform))
    o.append(1 if low_grav else 0)
    _put_varint(o, int(ping))
    o.append(jump & 0xFF)
    _put_varint(o, int(slide))
    o.append(custom & 0xFF)
    _put_varint(o, int(server_time) & 0xFFFFFFFF)
    return bytes(o)


def parse_dead(body):
    """RUDP_DEAD (107): PlayerID(victim), KillerID, KillerName ..."""
    if not body or len(body) < 3:
        return None
    try:
        victim, p = _rd_varint(body, 0)
        killer, p = _rd_varint(body, p)
        n, p = _rd_varint(body, p)
        n = _zag(n)
        name = body[p:p + n].decode("utf-8", "replace") if 0 <= n < 64 else ""
        return victim, killer, name
    except (IndexError, ValueError):
        return None


def squad_mark_dead(squad, tag):
    if squad is None or not tag:
        return
    dead = squad.setdefault("dead_tags", set())
    if tag in dead:
        return
    dead.add(tag)
    total = squad.get("total", 4)
    udp_log_print(f"[+] 💀 {tag} DEAD  ({len(dead)}/{total} bots dead)")
    if len(dead) >= total:
        squad["all_dead_event"].set()
        udp_log_print("[+] 💀 SQUAD WIPEOUT — all bots dead, UDP may close now")


def squad_unmark_dead(squad, tag):
    """New round: this bot is alive again (every bot only clears its OWN entry)."""
    if squad is None or not tag:
        return
    dead = squad.setdefault("dead_tags", set())
    if tag in dead:
        dead.discard(tag)
        ev = squad.get("all_dead_event")
        if ev is not None and ev.is_set():
            ev.clear()
        udp_log_print(f"[+] 💚 {tag} ALIVE again  ({len(dead)}/{squad.get('total', 4)} bots dead)")


def squad_all_dead(squad):
    return squad is None or squad["all_dead_event"].is_set()


def cs_match_over(st):
    """CS / CS Ranked: one match = CS_TOTAL_ROUNDS rounds (st.round_no = rounds already finished)."""
    return st.round_no is not None and st.round_no >= CS_TOTAL_ROUNDS


def udp_may_close(game_mode, st, squad, cmd, tag=""):
    """UDP_BYEBYE (4) / MATCH_END (103): may this bot close its UDP now (-> next match)?
    Capture: after the 4th CS_CURROUND_RESULT (415) the server sends MATCH_END (103); BYEBYE (4) is the
    server closing the session. Both mean 'match over', so both close the UDP and the next match starts."""
    if cmd == 4:
        return True                        # server ends the session -> nothing left to do here
    if game_mode in CS_MODES:
        st.end_signals = getattr(st, "end_signals", 0) + 1
        done = (cs_match_over(st) or getattr(st, "cs_results", 0) >= CS_TOTAL_ROUNDS
                or (st.round_no is not None and st.round_no >= CS_TOTAL_ROUNDS - 1 and st.end_signals >= 1)
                or st.end_signals >= 2)
        if done:
            return True
        udp_log_print(f"{tag}   cmd={cmd} ignored - CS match not over "
                      f"(round {st.round_no}/{CS_TOTAL_ROUNDS}, results {getattr(st, 'cs_results', 0)})")
        return False
    return squad_all_dead(squad) or game_mode in ("BR", "BR_RANKED")


def parse_player_join(body):
    if body is None or len(body) < 4:
        return None
    try:
        p = 0
        user_id, p = _rd_varint(body, p)
        _samo, p = _rd_varint(body, p)
        player_id, p = _rd_varint(body, p)
        raw_len, p = _rd_varint(body, p)
        n = _zag(raw_len)
        name = body[p:p + n].decode("utf-8", "replace") if (n > 0 and p + n <= len(body)) else ""
        return user_id, player_id, name
    except (IndexError, ValueError):
        return None

def decode_my_state(body):
    if body is None or len(body) < 6:
        return None, None
    try:
        pid = None
        if body[:2] == b"\x00\x02":
            p = 3
        else:
            p = 0
            pid, p = _rd_varint(body, p)
        x, p = _rd_varint(body, p)
        y, p = _rd_varint(body, p)
        z, p = _rd_varint(body, p)
        return (_zag(x), _zag(y), _zag(z)), pid
    except (IndexError, ValueError):
        return None, None


def decode_players_v2(body):
    players = {}
    if body is None or len(body) < 4:
        return players
    count = struct.unpack_from(">H", body, 0)[0]
    p = 2
    for _ in range(count):
        if p >= len(body):
            break
        try:
            short_id = body[p]
            p += 1
            x, p = _rd_varint(body, p)
            y, p = _rd_varint(body, p)
            z, p = _rd_varint(body, p)
            vx, p = _rd_varint(body, p)
            vy, p = _rd_varint(body, p)
            vz, p = _rd_varint(body, p)
            yrot = body[p]
            p += 1
            aim_y = body[p]
            p += 1
            aim_xz = body[p]
            p += 1
            pstate = body[p]
            p += 1
            ppose = body[p]
            p += 1
            _plat, p = _rd_varint(body, p)
            _cust = body[p]
            p += 1
        except (IndexError, ValueError):
            break
        pos = (_zag(x), _zag(y), _zag(z))
        if not (1 <= short_id <= 64):
            break
        if any(abs(v) > 4000000 for v in pos):
            break
        players[short_id] = {
            "pos": pos,
            "vel": (_zag(vx), _zag(vy), _zag(vz)),
            "yrot": yrot, "aim_y": aim_y, "aim_xz": aim_xz,
            "physx_state": pstate, "physx_pose": ppose,
        }
    return players

def decode_server_time(body):
    if not body:
        return None
    try:
        tick, p = _rd_varint(body, 0)
        phase = body[p] if p < len(body) else 0
    except (IndexError, ValueError):
        return None
    return tick, phase


def _read_vec2pos(b, p):
    x, p = _rd_varint(b, p)
    z, p = _rd_varint(b, p)
    return (_zag(x), _zag(z)), p


def decode_safezone(body):
    if not body:
        return None
    try:
        p = 0
        stage = body[p]
        p += 1
        outer_center, p = _read_vec2pos(body, p)
        outer_radius, p = _rd_varint(body, p)
        inner_center, p = _read_vec2pos(body, p)
        inner_radius, p = _rd_varint(body, p)
        _tst = body[p] if p < len(body) else 0
        p += 1
        start_time, p = _rd_varint(body, p)
        end_time, p = _rd_varint(body, p)
    except (IndexError, ValueError):
        return None
    return {"stage": stage,
            "outer_center": outer_center, "outer_radius": outer_radius,
            "inner_center": inner_center, "inner_radius": inner_radius,
            "start": start_time, "end": end_time}


def parse_gri_block(body):
    if body is None or len(body) < 2:
        return {}
    try:
        block_len = struct.unpack_from("<H", body, 0)[0]
    except struct.error:
        return {}
    p = 2
    end = min(2 + block_len, len(body))
    fields = {}
    while p < end:
        fid = body[p]
        p += 1
        if p >= end:
            break
        try:
            v, p = _rd_varint(body, p)
        except (IndexError, ValueError):
            break
        fields[fid] = v
    return fields


def get_match_phase(body):
    fields = parse_gri_block(body)
    if 3 not in fields:
        return None
    value = fields[3]
    if value < 0x10000:
        return None
    phase = (value >> 16) & 0xFFFF
    start = (value >> 32) & 0xFFFFFFFF
    end = value & 0xFFFF
    return phase, fields.get(2), start, end


def decode_quick_chat(body):
    if body is None or len(body) < 3:
        return None
    try:
        p = 0
        chat_id, p = _rd_varint(body, p)
        _item, p = _rd_varint(body, p)
        sender, p = _rd_varint(body, p)
    except (IndexError, ValueError):
        return None
    return chat_id, sender & 0xFF, sender


class MovementState:
    def __init__(self, account_id):
        self.account_id = int(account_id)
        self.my_id = None
        self.my_short = None
        self.my_pos = None
        self.server_pos = None
        self.target_short = None
        self.target_pos = None
        self.target_seen = None
        self.target_vel = (0.0, 0.0)
        self.target_pose = 0
        self.target_state = 0
        self.target_yrot = 0
        self.target_aim_y = 0
        self.target_aim_xz = 0
        self.zone_center = None
        self.zone_radius = 0.0
        self.phase = None
        self.round_no = None
        self.server_tick = None
        self.tick_local = None
        self.tick_rate = 30.0
        self.alive = True
        self.downed = {}
        self.roster = {}
        self.joined_at = None
        self.blocked = 0
        self.yaw = 0.0
        self.orbit_angle = 0.0
        # ── NEW: enemies (short_id -> {"pos","vel","seen",...}) ──
        self.enemies = {}
        self.last_chase_short = None
        self.in_waiting_lobby = False
        self.quit_sent = False
        self.quit_at = None
        self.tag = ""
        self.squad = None
        self.ping_ms = 0
        self.conn_start = time.time()
        self.send_reliable = None
        self.force_sync = None        # {"cmd","kind","pos"} set by dispatch_incoming on 144/145
        self.zone_pkt = None          # last safe-zone packet (outer -> inner shrink data)
        self.active_skill_id = None   # learned from cmd 1658
        self.skill_candidates = []    # all skill ids of the preset (slot 1 first)
        self.join_skills = None       # skill ids in OUR PLAYER_JOIN (None = not seen yet, [] = none equipped)
        self.skill_idx = 0
        self.skill_failed_at = None   # set by 823 USE_ACTIVE_SKILL_FAIL
        self.skill_ok = False         # set by 250 / 538 (server accepted the skill)
        self.cs_results = 0           # number of 415 CS_CURROUND_RESULT seen
        self.own_skill_seen = None    # skill id from OUR 250 SYNC_ACTIVE_SKILL_STATE
        self.seen_skills = []         # skill ids seen in other players' 250
        self.last_skill_sent = 0.0
        self.last_skill_id = None
        self.skill_good_id = None     # id the server really accepted
        self.skill_try = 0
        self.skill_variant_i = 0
        self.last_skill_variant = None
        self.last_skill_variant_label = ""
        self.skill_resp = []          # server cmds seen within 3 s after our 248 (diagnostics)
        self.skill_reported = True    # False while we wait for the reply to the last 248
        self.drone_pending = None     # (bomb_id, x, y, z, t) from 542 state 2 -> we must answer with 543
        self.my_bombs = set()         # bomb ids of OUR drones (from 538)
        self.skill_cd_until = 0.0     # no 248 before this time (set by a successful 538)

    def zone_now(self, now):
        """Circle that is ACTIVE right now.
        - Long packets (dur >= ZONE_SHRINK_MIN_DUR): interpolate outer -> inner over the duration (BR real shrink).
        - Short packets, SAME centre: pre-info / hold for the existing zone -> prog = 0 (stay put).
        - Short packets, DIFFERENT centre: a new zone was announced. Wait ZONE_JUMP_DELAY seconds
          (measured from the FIRST packet with that inner centre) and then snap to the INNER
          (new) centre so the bot actually runs to it instead of camping the old one."""
        z = self.zone_pkt
        if not z:
            return None
        centers_differ = (z["oc"] != z["ic"])
        if z["dur"] < ZONE_SHRINK_MIN_DUR:
            if centers_differ:
                inner_now = tuple(z["ic"])
                if getattr(self, "_zone_jump_inner", None) != inner_now:
                    self._zone_jump_inner = inner_now
                    self._zone_jump_from = now
                elapsed = now - self._zone_jump_from
                prog = 1.0 if elapsed >= ZONE_JUMP_DELAY else 0.0
            else:
                self._zone_jump_inner = None
                prog = 0.0
        else:
            prog = (now - z["recv"]) / z["dur"]
            prog = 0.0 if prog < 0.0 else (1.0 if prog > 1.0 else prog)
            self._zone_jump_inner = None
        cx = z["oc"][0] + (z["ic"][0] - z["oc"][0]) * prog
        cz = z["oc"][1] + (z["ic"][1] - z["oc"][1]) * prog
        r = z["orad"] + (z["irad"] - z["orad"]) * prog
        return cx, cz, r

    def teammates(self):
        if self.my_id is None:
            return set()
        team = (self.my_id >> 24) & 0xFF
        return {s for s, (fid, _) in self.roster.items()
                if (fid >> 24) & 0xFF == team and s != self.my_short}

    def set_identity(self, full_id):
        self.my_id = int(full_id)
        self.my_short = self.my_id & 0xFF
        if self.joined_at is None:
            self.joined_at = time.time()
        if self.squad is not None:
            self.squad.setdefault("ids", {})[self.my_id] = self.tag

    def add_player(self, full_id, name):
        self.roster[int(full_id) & 0xFF] = (int(full_id), name)

    def full_id_of(self, short):
        entry = self.roster.get(short)
        return entry[0] if entry else None

    def name_of(self, short):
        entry = self.roster.get(short)
        return entry[1] if entry else "?"

    def seed_my_pos(self, pos):
        self.server_pos = pos
        if self.my_pos is None:
            self.my_pos = pos
            self.blocked = 0
            return
        dx = pos[0] - self.my_pos[0]
        dy = pos[1] - self.my_pos[1]
        dz = pos[2] - self.my_pos[2]
        gap = math.sqrt(dx * dx + dy * dy + dz * dz)
        # Teleport / Plane drop / Height change update
        if gap > 25000.0:
            self.my_pos = pos
            self.blocked = 0
        elif gap > self.snap_tolerance():
            self.blocked += 1
            if self.blocked >= 4:
                self.my_pos = pos
                self.blocked = 0
        else:
            self.blocked = 0

    def snap_tolerance(self):
        """Server echoes arrive ~ping late; while dashing we are ahead of the echo by
        speed*latency. The old fixed 1500 limit made laggy bots snap back to their own
        stale position forever (= standing still). Scale the limit with ping."""
        ping_s = (self.ping_ms or 0) / 1000.0
        return max(6000.0, DASH_VEL * 10.0 * (ping_s + 0.8))

    def set_target(self, short):
        if self.my_short is not None and short == self.my_short:
            return False
        if short != self.target_short:
            self.target_pos = None
        self.target_vel = (0.0, 0.0)
        self.target_seen = None
        self.target_short = short
        return True

    def update_target(self, info, now):
        prev_pos, prev_seen = self.target_pos, self.target_seen
        self.target_pos = info["pos"]
        self.target_seen = now
        if prev_pos is not None and prev_seen is not None:
            dt = now - prev_seen
            if 0.01 < dt < 2.0:
                vx = (info["pos"][0] - prev_pos[0]) / dt
                vz = (info["pos"][2] - prev_pos[2]) / dt
                if abs(vx) < 30000 and abs(vz) < 30000:
                    self.target_vel = (vx, vz)
        self.target_yrot = info.get("yrot", self.target_yrot)
        self.target_aim_y = info.get("aim_y", self.target_aim_y)
        self.target_aim_xz = info.get("aim_xz", self.target_aim_xz)
        self.target_state = info.get("physx_state", self.target_state)
        self.target_pose = info.get("physx_pose", self.target_pose)

    # ── NEW: enemy helpers ──────────────────────────────────────────────
    def update_enemy(self, short, info, now):
        self.enemies[short] = {
            "pos": info.get("pos"),
            "vel": info.get("vel", (0, 0, 0)),
            "yrot": info.get("yrot", 0),
            "aim_y": info.get("aim_y", 0),
            "aim_xz": info.get("aim_xz", 0),
            "physx_state": info.get("physx_state", 0),
            "physx_pose": info.get("physx_pose", 0),
            "seen": now,
        }

    def prune_enemies(self, max_age=None):
        if max_age is None:
            max_age = CHASE_MAX_AGE * 2
        now = time.time()
        dead = [sid for sid, info in self.enemies.items()
                if now - info.get("seen", 0) > max_age]
        for sid in dead:
            self.enemies.pop(sid, None)

    def nearest_enemy(self, my_pos=None, max_age=None, max_dist=None):
        """Return (short_id, info_dict, dist) for the closest fresh enemy."""
        if not CHASE_ENEMIES:
            return None
        if my_pos is None:
            my_pos = self.my_pos
        if my_pos is None or not self.enemies:
            return None
        if max_age is None:
            max_age = CHASE_MAX_AGE
        if max_dist is None:
            max_dist = CHASE_MAX_DIST
        now = time.time()
        best = None
        best_d = None
        for sid, info in self.enemies.items():
            if now - info.get("seen", 0) > max_age:
                continue
            p = info.get("pos")
            if p is None:
                continue
            # skip "downed" enemies (physx_pose == 8, matches teammate downed check)
            if info.get("physx_pose") == 8:
                continue
            dx = p[0] - my_pos[0]
            dz = p[2] - my_pos[2]
            d = math.sqrt(dx * dx + dz * dz)
            if d > max_dist:
                continue
            if best_d is None or d < best_d:
                best = (sid, info, d)
                best_d = d
        return best

    def sync_clock(self, tick, now):
        if self.server_tick is not None and self.tick_local is not None:
            dt = now - self.tick_local
            dtick = tick - self.server_tick
            if dt > 0.5 and 0 < dtick < 10000:
                self.tick_rate = self.tick_rate * 0.7 + (dtick / dt) * 0.3
        self.server_tick = tick
        self.tick_local = now

    def server_time(self, now):
        if self.server_tick is None:
            if self.joined_at is None:
                return 0
            return int((now - self.joined_at) * 1000.0) & 0xFFFFFFFF
        elapsed = now - self.tick_local
        ticks = self.server_tick + elapsed * self.tick_rate
        return int(ticks * 1000.0 / self.tick_rate) & 0xFFFFFFFF


class MovementPlanner:
    def __init__(self, step=STEP_PER_TICK, orbit_fraction=0.55,
                 orbit_speed=6.0, dodge=500.0, turn_degrees=0.0,
                 auto_zone=True, move_in_prepare=True,
                 stick_dist=150.0, max_step=None, coast_limit=3.0):
        self.step = float(step)
        self.max_step = float(max_step or step * 1.25)
        self.orbit_fraction = float(orbit_fraction)
        self.orbit_speed = float(orbit_speed)
        self.dodge = float(dodge)
        self.turn_degrees = float(turn_degrees)
        self.auto_zone = bool(auto_zone)
        self.move_in_prepare = bool(move_in_prepare)
        self.stick_dist = float(stick_dist)
        self.coast_limit = float(coast_limit)
        self._last_yaw = 0.0
        self._slide_sign = 1.0
        self._slide_until = 0.0
        self._dodge_tries = 1

    def next_yaw(self):
        if self.turn_degrees:
            self._last_yaw = (self._last_yaw + self.turn_degrees) % 360.0
        return self._last_yaw

    def aim_point(self, st, now):
        rescue = self._rescue_point(st)
        if rescue is not None:
            return rescue
        target = self._target_point(st, now)
        zone = self._zone_point(st)
        if target is None:
            return zone
        if zone is not None and self._outside_zone(st, target):
            return zone
        return target

    def _target_point(self, st, now):
        if st.target_pos is None:
            return None
        if st.target_seen is not None:
            gap = now - st.target_seen
            if 0.05 < gap < self.coast_limit:
                vx, vz = st.target_vel
                return (st.target_pos[0] + vx * gap,
                        st.target_pos[1],
                        st.target_pos[2] + vz * gap)
        return st.target_pos

    def _rescue_point(self, st):
        if not st.downed or st.my_pos is None:
            return None
        best, best_d = None, None
        for pos in st.downed.values():
            if pos is None:
                continue
            dx = pos[0] - st.my_pos[0]
            dz = pos[2] - st.my_pos[2]
            d = math.sqrt(dx * dx + dz * dz)
            if best_d is None or d < best_d:
                best, best_d = pos, d
        return best

    def _zone_point(self, st):
        if not self.auto_zone or st.zone_center is None or st.zone_radius <= 0:
            return None
        cx, cz = st.zone_center[0], st.zone_center[-1]
        y = st.my_pos[1] if st.my_pos else 0
        ring = st.zone_radius * self.orbit_fraction
        if st.my_pos is not None:
            dx = st.my_pos[0] - cx
            dz = st.my_pos[2] - cz
            here = math.sqrt(dx * dx + dz * dz)
            if here <= ring * 1.15:
                if here > 1:
                    st.orbit_angle = math.degrees(math.atan2(dz, dx))
                stride = float(self.step)
                max_deg = math.degrees(stride / max(ring, 1)) * 0.85
                st.orbit_angle = (st.orbit_angle + min(self.orbit_speed, max_deg)) % 360.0
                rad = math.radians(st.orbit_angle)
                return (cx + ring * math.cos(rad), y, cz + ring * math.sin(rad))
        return (cx, y, cz)

    def _outside_zone(self, st, point):
        if st.zone_center is None or st.zone_radius <= 0:
            return False
        cx, cz = st.zone_center[0], st.zone_center[-1]
        dx = point[0] - cx
        dz = point[2] - cz
        return math.sqrt(dx * dx + dz * dz) > st.zone_radius * 0.75

    def plan(self, st, now):
        if st.my_pos is None or st.my_id is None:
            return None
        my = st.my_pos
        if st.phase is None:
            return my, 0.0, False
        phases = (PHASE_FIGHT,)
        if self.move_in_prepare:
            phases = (PHASE_FIGHT, PHASE_PREPARE, 2, 9)
        if st.phase not in phases:
            return my, 0.0, False
        aim = self.aim_point(st, now)
        if aim is None:
            return my, 0.0, False
        dx = aim[0] - my[0]
        dz = aim[2] - my[2]
        dist = math.sqrt(dx * dx + dz * dz)
        ty = aim[1] if len(aim) > 2 else my[1]
        new_y = int(my[1] + (ty - my[1]) * 0.35)
        if dist <= self.stick_dist or dist < 1e-6:
            return (my[0], new_y, my[2]), dist, False
        step = float(self.step)
        if dist > 8000.0:
            step = self.max_step
        move = step if dist > step else dist
        nx = my[0] + dx / dist * move
        nz = my[2] + dz / dist * move
        return (int(nx), new_y, int(nz)), dist, True


def _build_position_body(player_id, old_pos, new_pos, aim_yaw,
                         server_time, moving):
    if moving and old_pos is not None:
        dx = new_pos[0] - old_pos[0]
        dz = new_pos[2] - old_pos[2]
        dist = math.sqrt(dx * dx + dz * dz)
        if dist >= 1:
            ux, uz = dx / dist, dz / dist
            vel = (int(ux * 500), 0, int(uz * 500))
            rot = (int(ux * 100), 0, int(uz * 100))
            tdir = (int(ux * 100), int(uz * 100))
            aim = (ux, 0.0, uz)
            pose = POSE_DASHING
        else:
            vel = (0, 0, 0)
            rot = (0, 0, 0)
            tdir = (0, 0)
            aim = (0.0, 0.0, 0.0)
            pose = POSE_STANDING
    else:
        vel = (0, 0, 0)
        rad = math.radians(aim_yaw)
        fx, fz = math.sin(rad), math.cos(rad)
        rot = (int(fx * 100), 0, int(fz * 100))
        tdir = (int(fx * 100), int(fz * 100))
        aim = (fx, 0.0, fz)
        pose = POSE_STANDING
    return build_player_state_upload(
        player_id, new_pos, rot, tdir, vel, aim, server_time,
        physx_state=0, physx_pose=pose, ping=90)


def parse_force_sync(body):
    """144 / 145 body: varint pid, varint kind, zigzag x, y, z, ... (capture-verified)"""
    try:
        p = 0
        pid, p = _rd_varint(body, p)
        kind, p = _rd_varint(body, p)
        x, p = _rd_varint(body, p)
        y, p = _rd_varint(body, p)
        z, p = _rd_varint(body, p)
        return {"pid": pid, "kind": kind, "pos": (_zag(x), _zag(y), _zag(z))}
    except (IndexError, ValueError):
        return None


def parse_preset_skill(body):
    """cmd 1658 SyncPresetInfo: ... 0, <skill_id>, 1, <skill_id>, 2, ... -> the skill in slot 1
    is the character's active skill (capture: 5506)."""
    try:
        p = 0
        vals = []
        while p < len(body):
            v, p = _rd_varint(body, p)
            vals.append(v)
    except (IndexError, ValueError):
        return None
    for i in range(1, len(vals) - 1):
        if vals[i - 1] == 0 and 100 <= vals[i] <= 99999 and vals[i + 1] == 1:
            return vals[i]
    return None


def parse_preset_skills(body):
    """All (skill_id, slot) pairs of cmd 1658 in order: ... 0, 5506,1, 4906,2, 706,3, ..."""
    try:
        p = 0
        vals = []
        while p < len(body):
            v, p = _rd_varint(body, p)
            vals.append(v)
    except (IndexError, ValueError):
        return []
    for i in range(1, len(vals) - 1):
        if vals[i - 1] == 0 and 100 <= vals[i] <= 99999 and vals[i + 1] == 1:
            out = []
            j = i
            while j + 1 < len(vals) and 100 <= vals[j] <= 99999 and 1 <= vals[j + 1] <= 9:
                out.append((vals[j], vals[j + 1]))
                j += 2
            return out
    return []


def parse_join_skills(body):
    """Skill ids inside a PLAYER_JOIN (101) body.  Skill ids look like N*100+6 (5506, 4906, 706, 2506) and
    sit in a run of varints that ends with 0x00.  Verified on both captures: the player's own join gives
    [5506] (script equipped) / [5506, 4906, 706, 2506] (manual); players without skills give [].
    The first id is the ACTIVE skill (the one used with cmd 248)."""
    out = []
    n = len(body)
    for i in range(n):
        if i > 0 and body[i - 1] >= 0x80:
            continue
        try:
            v, p = _rd_varint(body, i)
        except (IndexError, ValueError):
            continue
        if p - i < 2 or not (100 <= v <= 99999 and v % 100 == 6):
            continue
        chain = [v]
        q = p
        while q < n:
            try:
                v2, q2 = _rd_varint(body, q)
            except (IndexError, ValueError):
                break
            if q2 - q >= 2 and 100 <= v2 <= 99999 and v2 % 100 == 6:
                chain.append(v2)
                q = q2
            else:
                break
        if q < n and body[q] == 0x00 and (i == 0 or body[i - 1] in (0x00, 0x02, 0x08)):
            for c in chain:
                if c not in out:
                    out.append(c)
    return out


def dispatch_incoming(cmd, body, st, tag, verbose=True):
    if (getattr(st, "last_skill_sent", 0) and time.time() - st.last_skill_sent < 3.0
            and cmd not in (0, 2, 3, 2000, 2001, 2003, 2012, 1900) and cmd not in st.skill_resp):
        st.skill_resp.append(cmd)
    if body is None:
        return
    if cmd == CMD_PLAYER_JOIN:
        info = parse_player_join(body)
        if info is None:
            return
        uid, full_id, name = info
        st.add_player(full_id, name)
        if st.squad is not None:
            # every bot sees everybody's PLAYER_JOIN; share them so a bot that lost
            # its own join packet can still learn its id from a teammate's copy
            st.squad.setdefault("by_uid", {})[int(uid)] = int(full_id)
        if verbose:
            udp_log_print(f"{tag}   join short={full_id & 0xFF} id=0x{full_id:08X} {name}")
        if uid == st.account_id:
            st.set_identity(full_id)
            udp_log_print(f"{tag}   ★ that is us: 0x{full_id:08X} (short {full_id & 0xFF})")
            st.join_skills = parse_join_skills(body)
            if st.join_skills:
                act = [k for k in KNOWN_ACTIVE_SKILLS if k in st.join_skills]
                st.active_skill_id = act[0] if act else st.join_skills[0]
                udp_log_print(f"{tag}   ★ OUR equipped skills (from PLAYER_JOIN) = {st.join_skills} -> active = {st.active_skill_id}"
                              + ("" if act else "  (no known active skill in the list!)"))
            else:
                udp_log_print(f"{tag}   ⚠ our PLAYER_JOIN has NO skill id -> this account has no active skill equipped "
                              f"(server ignores 248). join body hex: {body[:80].hex()}...")

    elif cmd == 2038:
        # waiting-lobby: same list format as 2012 (u16 count + entries).
        st.in_waiting_lobby = True
        players = decode_players_v2(body)
        me = players.get(st.my_short) if st.my_short is not None else None
        if me is not None:
            st.seed_my_pos(me["pos"])
            st.lobby_spawn = me["pos"]

    elif cmd == CMD_MY_STATE:
        st.in_waiting_lobby = False
        pos, pid = decode_my_state(body)
        if pid and st.my_id is not None and pid != st.my_id:
            return          # someone else's state
        if pos is not None:
            st.seed_my_pos(pos)
        if pid and st.my_id is None:
            st.set_identity(pid)

    elif cmd == CMD_OTHER_STATES:
        players = decode_players_v2(body)
        mates = st.teammates()
        now = time.time()
        for short, info in players.items():
            if short == st.my_short:
                continue
            if short in mates:
                if info.get("physx_pose") == 8:
                    st.downed[short] = info["pos"]
                elif short in st.downed:
                    st.downed.pop(short, None)
            else:
                st.update_enemy(short, info, now)
        st.prune_enemies()
        if st.target_short is not None:
            info = players.get(st.target_short)
            if info is not None:
                st.update_target(info, time.time())

    elif cmd == CMD_SERVER_TIME:
        parsed = decode_server_time(body)
        if parsed is not None:
            st.sync_clock(parsed[0], time.time())

    elif cmd == CMD_GRI_SYNC:
        parsed = get_match_phase(body)
        if parsed is not None:
            phase, round_no, _s, _e = parsed
            prev_phase = st.phase
            prev_round = st.round_no

            # ── NEW ROUND DETECTION ─────────────────────────────────
            # CS capture: 1 = buy/prepare, 2 = fight starts (zone appears), 3 = round over
            # (same second as the 4 deaths + CS_CURROUND_RESULT), 4 = transition,
            # 5 = result (round=N), then 1 again.  A new round = PREPARE after 3/4/5,
            # or FIGHT start, or the counter changing outside the result phase.
            new_round = False
            if phase == PHASE_PREPARE and prev_phase in (PHASE_FIGHT, PHASE_TRANSITION, PHASE_ROUND_END):
                new_round = True
            if (round_no is not None and prev_round is not None
                    and round_no != prev_round and phase != PHASE_ROUND_END):
                new_round = True
            if phase == PHASE_SPAWN and prev_phase not in (None, PHASE_SPAWN):
                new_round = True

            if new_round:
                st.alive = True
                st.downed.clear()
                st.enemies.clear()
                st.last_chase_short = None
                squad_unmark_dead(st.squad, st.tag or tag)
                # Keep my_pos — the server's cmd 2001 will re-seed if needed
                udp_log_print(
                    f"{tag}   ★ NEW ROUND (#{round_no}) — alive reset, "
                    f"prev_phase={prev_phase} → phase={phase}"
                )

            st.phase = phase
            if round_no is not None:
                st.round_no = round_no
            udp_log_print(f"{tag}   phase → {phase} round={round_no}")

    elif cmd == CMD_SAFE_ZONE:
        zone = decode_safezone(body)
        if zone is None:
            return
        oc = zone.get("outer_center"); orad = zone.get("outer_radius") or 0
        ic = zone.get("inner_center"); irad = zone.get("inner_radius") or 0
        if not oc or orad <= 0:
            oc, orad = ic, irad
        if oc and orad > 0:
            if not ic or irad <= 0:            # no target circle yet -> stays at the outer one
                ic, irad = oc, orad
            dur = max(0.0, (zone.get("end", 0) - zone.get("start", 0)) / 1000.0)
            st.zone_pkt = {"oc": (float(oc[0]), float(oc[1])), "orad": orad * ZONE_RADIUS_SCALE,
                           "ic": (float(ic[0]), float(ic[1])), "irad": irad * ZONE_RADIUS_SCALE,
                           "dur": dur, "recv": time.time(), "stage": zone.get("stage")}
            zc = st.zone_now(time.time())
            st.zone_center = (zc[0], 0, zc[1])
            st.zone_radius = zc[2]
            udp_log_print(f"{tag}   zone outer={oc} r={orad} -> inner={ic} r={irad} over {dur:.0f}s "
                          f"(bot follows the CURRENT circle, not the final one)")

    elif cmd in (CMD_TELEPORT, CMD_FORCE_SYNC):
        info = parse_force_sync(body)
        if info is not None and (st.my_id is None or info["pid"] == st.my_id):
            st.force_sync = {"cmd": cmd, "kind": info["kind"], "pos": info["pos"]}
            udp_log_print(f"{tag}   {'TELEPORT' if cmd == CMD_TELEPORT else 'FORCE_SYNC'} "
                          f"-> pos={info['pos']} kind={info['kind']}")

    elif cmd == CMD_PRESET_INFO:
        pairs = parse_preset_skills(body)
        if pairs:
            st.skill_candidates = [sid for sid, _slot in sorted(pairs, key=lambda x: x[1])]
            act = [k for k in KNOWN_ACTIVE_SKILLS if k in st.skill_candidates]
            st.active_skill_id = act[0] if act else st.skill_candidates[0]
            st.skill_idx = 0
            udp_log_print(f"{tag}   preset skills (id,slot)={pairs} -> active skill id = {st.active_skill_id}")
        else:
            udp_log_print(f"{tag}   preset info: skill list not found, raw={body[:60].hex()} (using ACTIVE_SKILL_ID={ACTIVE_SKILL_ID})")

    elif cmd == CMD_ACTIVE_SKILL_STATE:
        # 250 is sent at join for every player AND after a real skill use -> only an answer that comes
        # right after OUR 248 counts as "works".
        vals = []
        try:
            q = 0
            while q < len(body):
                v, q = _rd_varint(body, q)
                vals.append(v)
        except (IndexError, ValueError):
            pass
        pid_, sid_ = (vals[0], vals[1]) if len(vals) > 1 else (None, None)
        mine = (st.my_id is not None and pid_ == st.my_id)
        if sid_ and 100 <= sid_ <= 99999:
            if mine:
                st.own_skill_seen = sid_
                udp_log_print(f"{tag}   250 (own) skill id={sid_} vals={vals[:8]}")
            elif sid_ not in st.seen_skills:
                st.seen_skills.append(sid_)
        elif mine:
            udp_log_print(f"{tag}   250 (own) has no skill id, raw={body[:40].hex()}")
        if mine and time.time() - st.last_skill_sent < 3.0 and st.last_skill_id:
            st.skill_ok = True
            st.skill_good_id = st.last_skill_id
            SKILL_GOOD["id"] = st.last_skill_id
            if getattr(st, "last_skill_variant", None) is not None:
                SKILL_GOOD["variant"] = st.last_skill_variant
            udp_log_print(f"{tag}   ★ server accepted our skill {st.last_skill_id} (250 after 248) "
                          f"variant #{getattr(st, 'last_skill_variant', None)} {getattr(st, 'last_skill_variant_label', '')}")

    elif cmd == 168:                      # RUDP_SHOW_DAMAGE [attacker, victim, dmg, ?, weapon/skill id=61 for the drone]
        vals = []
        try:
            q = 0
            while q < len(body) and len(vals) < 6:
                v, q = _rd_varint(body, q)
                vals.append(v)
        except (IndexError, ValueError):
            pass
        if len(vals) >= 5 and st.my_id is not None and vals[0] == st.my_id and vals[4] == 61:
            udp_log_print(f"{tag}   ★★ DRONE HIT: {vals[2]} damage on 0x{vals[1]:08X} (skill works!)")

    elif cmd == CMD_AUTOFLIGHTBOMB:
        if time.time() - st.last_skill_sent < 3.0 and getattr(st, "last_skill_variant", None) is not None:
            SKILL_GOOD["variant"] = st.last_skill_variant
            udp_log_print(f"{tag}   ★★★ SUCCESS: variant #{st.last_skill_variant} {getattr(st, 'last_skill_variant_label', '')}")
        try:
            q = 0
            _bid, q = _rd_varint(body, q)
            _owner, q = _rd_varint(body, q)
            if st.my_id is not None and _owner == st.my_id:
                st.my_bombs.add(_bid)
                st.skill_cd_until = time.time() + SKILL_COOLDOWN_SEC
                udp_log_print(f"{tag}   ★ drone created for US (538, bomb id {_bid}) -> no 248 for {SKILL_COOLDOWN_SEC:.0f} s")
        except (IndexError, ValueError):
            pass
        if time.time() - st.last_skill_sent < 3.0 and st.last_skill_id:
            st.skill_ok = True
            st.skill_good_id = st.last_skill_id
            SKILL_GOOD["id"] = st.last_skill_id
            udp_log_print(f"{tag}   ★ skill effect created (538) after our skill {st.last_skill_id}")

    elif cmd == 542:                      # AUTOFLIGHTBOMB_PUSHSTATE [bomb_id, state, zig x, y, z]
        try:
            q = 0
            _bid, q = _rd_varint(body, q)
            _stt, q = _rd_varint(body, q)
            _bx, q = _rd_varint(body, q)
            _by, q = _rd_varint(body, q)
            _bz, q = _rd_varint(body, q)
            if _bid in st.my_bombs and _stt == 2:      # drone is armed -> client must pick the target (543)
                st.drone_pending = (_bid, _zag(_bx), _zag(_by), _zag(_bz), time.time())
                udp_log_print(f"{tag}   drone {_bid} armed (542 state 2) at ({_zag(_bx)},{_zag(_by)},{_zag(_bz)}) -> sending 543")
        except (IndexError, ValueError):
            pass

    elif cmd == CMD_USE_SKILL_FAIL:
        st.skill_failed_at = time.time()
        udp_log_print(f"{tag}   ✘ server REFUSED the skill (823 USE_ACTIVE_SKILL_FAIL) id={st.last_skill_id}")

    elif cmd == 415:                      # CS_CURROUND_RESULT: one per finished round
        st.cs_results = getattr(st, "cs_results", 0) + 1

    elif cmd == CMD_QUICK_CHAT:
        parsed = decode_quick_chat(body)
        if parsed is None:
            return
        chat_id, short, _raw = parsed
        if chat_id in (QUICK_CHAT_FOLLOW, QUICK_CHAT_HELP):
            if st.set_target(short):
                udp_log_print(f"{tag}   quick_chat={chat_id} → follow short={short} "
                              f"({st.name_of(short)})")

    elif cmd == CMD_DEAD:
        info = parse_dead(body)
        if info is None:
            return
        victim, killer, kname = info
        squad = st.squad
        if squad is not None:
            vtag = squad.get("ids", {}).get(victim)
            if vtag:
                squad_mark_dead(squad, vtag)
        if st.my_id is not None and victim == st.my_id:
            if st.alive:
                st.alive = False
                udp_log_print(f"{tag}   ☠️ WE DIED (victim=0x{victim:08X} killer=0x{killer:08X} {kname}). "
                              f"Keeping UDP open until whole squad is dead.")
                squad_mark_dead(squad, st.tag or tag)


async def movement_loop_random(sock, remote_addr, udp_key_b, match_code,
                               state, stop_event, tag, send_hz=MOVE_HZ,
                               step_min=None, step_max=None, y_jitter=8,
                               game_mode="CS", squad_done=None):
    """Sends cmd 2001 exactly like the captured client:
       lobby  (2038 phase)  : ~5 Hz, small wander around the spawn, state 0
       plane/skydive        : mirrors the server position, state 4, jumps once (cmd 3582)
       ground               : 10 Hz, dash/stand, state 0 pose 2/0
       dead                 : no more 2001 (capture stops too); PING/ACK keep running"""
    loop = asyncio.get_event_loop()
    ru_layout, nr_layout = await layouts_from_mask(match_code)

    tag_str = str(tag)
    slot_num = 1
    if "S1" in tag_str: slot_num = 2
    elif "S2" in tag_str: slot_num = 3
    elif "S3" in tag_str: slot_num = 5
    slot_entity_id = (1 << 24) | slot_num

    def _resolve_identity():
        """Find our own player id even if our own PLAYER_JOIN packet was lost."""
        if state.my_id is not None:
            return True
        sq = state.squad
        if sq is None:
            return False
        fid = sq.get("by_uid", {}).get(state.account_id)
        if fid:
            state.set_identity(fid)
            udp_log_print(f"{tag} movement: id recovered from teammates' roster 0x{fid:08X}")
            return True
        return False

    def _infer_identity():
        """Last resort: the only team-id that nobody in the squad has claimed."""
        sq = state.squad
        if sq is None:
            return False
        claimed = set(sq.get("ids", {}).keys())
        if not claimed:
            return False
        teams = {(i >> 24) & 0xFF for i in claimed}
        pool = set(sq.get("by_uid", {}).values()) | {f for f, _n in state.roster.values()}
        cands = [f for f in pool if ((f >> 24) & 0xFF) in teams and f not in claimed]
        if len(cands) == 1:
            state.set_identity(cands[0])
            udp_log_print(f"{tag} movement: id inferred 0x{cands[0]:08X}")
            return True
        return False

    waited = 0.0
    while state.my_id is None and not stop_event.is_set():
        if _resolve_identity():
            break
        if waited >= IDENTITY_WAIT_MAX and _infer_identity():
            break
        await asyncio.sleep(0.2)
        waited += 0.2
        if int(waited * 5) % 100 == 0:
            udp_log_print(f"{tag} movement: still waiting for own player id ({int(waited)}s)")
    if stop_event.is_set():
        return

    waited = 0.0
    while state.my_pos is None and waited < 8.0 and not stop_event.is_set():
        await asyncio.sleep(0.2)
        waited += 0.2
    if state.my_pos is None:
        udp_log_print(f"{tag} movement: no spawn position from server yet - waiting")
        while state.my_pos is None and not stop_event.is_set():
            await asyncio.sleep(0.3)
        if stop_event.is_set():
            return

    udp_log_print(f"{tag} movement: id=0x{state.my_id:08X} spawn={state.my_pos} "
                  f"lobby={state.in_waiting_lobby} hz={send_hz}")

    t_conn = state.conn_start
    mover = None
    lobby_origin = tuple(state.my_pos)
    lobby_pos = [float(v) for v in lobby_origin]
    lobby_yaw = random.uniform(0, 360)
    lobby_pause = 0.0
    last_air = None            # (t, x, y, z)
    plane_since = None
    jumps = 0
    last_jump = 0.0
    mode_prev = None
    due_log = time.time() + 2.0
    SPEED_LOBBY = 358
    stuck_hist = []
    stuck_count = 0
    stuck_cooldown = 0.0
    next_skill_at = 0.0
    skills_sent = 0
    last_skill_phase = None
    y_off_since = None
    loadout_sent = False
    phase2_at = 0.0
    last_force_at = 0.0
    cap_printed = False
    next_tick = time.time()

    while not stop_event.is_set():
        now = time.time()
        if not state.alive:
            squad_mark_dead(squad_done, state.tag or tag)
            if CS_DEAD_IDLE and game_mode in CS_MODES and state.my_id is not None:
                try:
                    dp = state.server_pos or state.my_pos
                    if dp is not None:
                        ibody = build_player_state_upload(
                            player_id=int(state.my_id), pos=(int(dp[0]), int(dp[1]), int(dp[2])),
                            rot=(0, 0, 100), tdir=(0, 0), vel=(0, 0, 0), aim_float=(0.0, 0.0, 1.0),
                            server_time=int((now - t_conn) * 1000), physx_state=0,
                            physx_pose=POSE_STANDING, platform=0, low_grav=0,
                            ping=int(state.ping_ms or random.randint(60, 120)))
                        ihdr = await _build_state_header(random.randint(0x64, 0x6D), 2001, ibody,
                                                         udp_key_b, nr_layout)
                        await loop.sock_sendto(sock, ihdr + ibody, remote_addr)
                except Exception as e:
                    udp_log_print(f"{tag} movement dead-idle err: {e!r}")
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=CS_DEAD_IDLE_EVERY)
            except asyncio.TimeoutError:
                pass
            continue

        interval = 0.1
        try:
            pid = state.my_id
            sp = state.server_pos or state.my_pos
            if sp is None:
                await asyncio.sleep(0.2)
                continue
            x, y, z = sp
            elapsed_ms = int((now - t_conn) * 1000)

            # ---- server TELEPORT (145) / FORCE_SYNC (144): take its position and CONFIRM with cmd 146
            #      (capture: [pid, client_ms, kind]).  Without this the server keeps ignoring our
            #      movement -> bot "runs in place", can't jump, and dies to the zone. ----
            fs = state.force_sync
            if fs is not None:
                state.force_sync = None
                fx, fy, fz = fs["pos"]
                state.my_pos = (fx, fy, fz)
                state.server_pos = (fx, fy, fz)
                x, y, z = fx, fy, fz
                if mover is not None:
                    mover.x, mover.y, mover.z = float(fx), float(fy), float(fz)
                    mover.escape_until = 0.0
                    mover.esc_active = False
                    mover.jump_i = None
                    mover.waypoint = None
                    mover._zone_sig = None       # pick the stand-off side again from the new spot
                lobby_pos = [float(fx), float(fy), float(fz)]
                stuck_hist.clear()
                stuck_cooldown = now + 1.0
                y_off_since = None
                last_force_at = now
                if CONFIRM_FORCE_SYNC and state.send_reliable and pid is not None:
                    cb = bytearray()
                    _put_varint(cb, int(pid))
                    _put_varint(cb, elapsed_ms)
                    _put_varint(cb, int(fs["kind"]))
                    try:
                        await state.send_reliable(146, bytes(cb))
                        udp_log_print(f"{tag} movement: confirmed {'TELEPORT' if fs['cmd'] == CMD_TELEPORT else 'FORCE_SYNC'} (146) pos=({fx},{fy},{fz})")
                    except Exception as e:
                        udp_log_print(f"{tag} confirm 146 err: {e!r}")
            ping_val = state.ping_ms or random.randint(60, 120)
            mk = random.randint(0x64, 0x6D)

            if state.in_waiting_lobby:
                mode = "lobby"; interval = 0.1       # capture: lobby 2001 also ~100 ms
            elif y > AIR_MODE_MIN_Y:
                mode = "air"; interval = 0.1
            else:
                mode = "ground"; interval = 0.1

            if mode != mode_prev:
                udp_log_print(f"{tag} movement: mode {mode_prev} -> {mode} pos=({int(x)},{int(y)},{int(z)})")
                if mode == "ground":
                    mover = RandomMover(spawn_x=x, spawn_y=y, spawn_z=z, y_jitter=y_jitter)
                    next_skill_at = now + SKILL_EVERY
                if mode == "lobby":
                    lobby_pos = [float(x), float(y), float(z)]
                mode_prev = mode

            if mode == "lobby":
                if lobby_pause > 0:
                    lobby_pause -= interval
                    moving = False
                else:
                    moving = True
                    lobby_yaw = (lobby_yaw + random.uniform(-12, 12)) % 360
                    dxo = lobby_pos[0] - lobby_origin[0]
                    dzo = lobby_pos[2] - lobby_origin[2]
                    if math.hypot(dxo, dzo) > 2500:
                        lobby_yaw = math.degrees(math.atan2(-dzo, -dxo)) % 360
                    if random.random() < 0.04:
                        lobby_pause = random.uniform(0.6, 2.0)
                rad = math.radians(lobby_yaw)
                dx, dz = math.cos(rad), math.sin(rad)
                if moving:
                    lobby_pos[0] += dx * SPEED_LOBBY * interval * 3
                    lobby_pos[2] += dz * SPEED_LOBBY * interval * 3
                px, py, pz = int(lobby_pos[0]), int(lobby_pos[1]), int(lobby_pos[2])
                rot = (round(dx * 100), 0, round(dz * 100))
                tdir = (rot[0], rot[2]) if moving else (0, 0)
                vel = (round(dx * SPEED_LOBBY), 0, round(dz * SPEED_LOBBY)) if moving else (0, 0, 0)
                aim = (dx * 0.96, -0.2, dz * 0.96)
                phys_state, pose = 0, (2 if moving else 0)
                state.my_pos = (px, py, pz)

            elif mode == "air":
                px, py, pz = int(x), int(y), int(z)
                vx = vy = vz = 0
                if last_air is not None and 0.02 < now - last_air[0] < 1.5:
                    dt = now - last_air[0]
                    vx = int((x - last_air[1]) / dt * 0.1 * 10)
                    vy = int((y - last_air[2]) / dt)
                    vz = int((z - last_air[3]) / dt)
                    vx = max(-3000, min(3000, vx)); vy = max(-3000, min(3000, vy)); vz = max(-3000, min(3000, vz))
                last_air = (now, x, y, z)
                in_plane = y > 330000 and not jumps
                falling = vy < -300
                if y > 330000 and plane_since is None:
                    plane_since = now
                # jump once the plane has been flying for a while (capture: ~13 s after plane spawn)
                if (plane_since is not None and y > 330000 and now - plane_since > 12.0
                        and jumps < 3 and now - last_jump > 6.0 and state.send_reliable):
                    body_j = bytearray()
                    _put_varint(body_j, int(pid))
                    body_j += bytes([0x01, 0x03, 0x04, 0x00, 0x00])
                    _put_varint(body_j, 400)
                    await state.send_reliable(3582, bytes(body_j))
                    jumps += 1; last_jump = now
                    udp_log_print(f"{tag} movement: JUMP request sent (3582) #{jumps}")
                rot = (0, 0, 100)
                tdir = (0, 0)
                vel = (vx, vy, vz)
                aim = (0.0, -0.966 if falling else 0.0, 0.25)
                phys_state = 4 if (y > AIR_MODE_MIN_Y) else 0
                pose = 5 if falling and y < 330000 else 0
                state.my_pos = (px, py, pz)

            else:  # ground
                if state.my_pos is not None and state.server_pos is not None:
                    gap = math.hypot(state.my_pos[0] - mover.x, state.my_pos[2] - mover.z)
                    if gap > state.snap_tolerance():
                        mover.x, mover.z = float(state.my_pos[0]), float(state.my_pos[2])
                # ground y follows the server, but NOT its echo of our own jump height
                if mover.jump_i is None:
                    dys = y - mover.y
                    if abs(dys) < 150.0:
                        mover.y += dys * 0.3
                        y_off_since = None
                    elif y_off_since is None:
                        y_off_since = now
                    elif now - y_off_since > 2.0:      # really a different height (stairs / fell) -> snap
                        mover.y = float(y)
                        y_off_since = None
                zc = state.zone_now(now)               # the zone that is ACTIVE now (shifts / shrinks slowly)
                if zc is not None and math.hypot(mover.x - zc[0], mover.z - zc[1]) > ZONE_FAR_IGNORE:
                    zc = None                          # next round's zone (we get teleported there) -> don't run to it
                if zc is not None:
                    mover.set_zone(zc[0], zc[1], zc[2], key=state.zone_pkt["recv"])
                else:
                    mover.set_zone(0, 0, 0)

                # ---- CS buy/shield phase (phase 1): stand in the shield, jump only, no walking ----
                mover.prepare_hold = (game_mode in CS_MODES and state.phase == PHASE_PREPARE)

                # ---- stuck detection: server position not changing although we dash ----
                spn = state.server_pos
                escaping = mover.escape_tick(now, spn)
                if escaping:
                    stuck_hist.clear()
                elif spn is not None and mover.speed > 0 and now >= stuck_cooldown:
                    stuck_hist.append((now, spn[0], spn[2]))
                else:
                    stuck_hist.clear()
                while stuck_hist and now - stuck_hist[0][0] > STUCK_WINDOW:
                    stuck_hist.pop(0)
                if (not escaping and len(stuck_hist) >= 15
                        and now - stuck_hist[0][0] >= STUCK_WINDOW - 0.3):
                    moved = math.hypot(stuck_hist[-1][1] - stuck_hist[0][1],
                                       stuck_hist[-1][2] - stuck_hist[0][2])
                    if moved < STUCK_MIN_MOVE:
                        stuck_count += 1
                        mover.x, mover.z = float(spn[0]), float(spn[2])
                        mover.begin_escape(now, spn)
                        stuck_cooldown = now + 0.5
                        stuck_hist.clear()
                        udp_log_print(f"{tag} movement: STUCK at ({int(spn[0])},{int(spn[2])}) "
                                      f"-> escape #{stuck_count} (back/side/diagonal/front, "
                                      f"{ESCAPE_TRY_SEC:.1f}s each)")
                    else:
                        if moved > 8000.0:
                            stuck_count = 0
                if CHASE_ENEMIES:
                    try:
                        nearest = state.nearest_enemy((mover.x, mover.y, mover.z))
                        if nearest is not None:
                            mover.set_chase(nearest[1].get("pos"))
                            state.last_chase_short = nearest[0]
                        else:
                            mover.set_chase(None)
                    except Exception:
                        pass
                px, py, pz, _ms = mover.step(interval)
                rot, tdir, vel, aim = mover.frame_fields()
                phys_state = mover.phys_state
                pose = POSE_DASHING if mover.speed else POSE_STANDING
                if mover.pose_override is not None:
                    pose = mover.pose_override
                state.my_pos = (px, py, pz)

                # ---- cmd 248 USE_ACTIVE_SKILL every SKILL_EVERY s (capture format:
                #      pid, skill_id, zigzag(x,y,z), 0,0,0,0) ----
                # capture: the skill is used right when the round's FIGHT phase (GRI phase 2) starts
                cur_phase = state.phase
                if cur_phase != last_skill_phase:
                    last_skill_phase = cur_phase
                    if cur_phase == 2:
                        phase2_at = now
                        next_skill_at = now + SKILL_AFTER_FIGHT_SEC
                        if SKILL_COOLDOWN_RESET_ON_ROUND:
                            state.skill_cd_until = 0.0
                if state.skill_failed_at is not None:          # server said 823 -> try the next id soon
                    state.skill_failed_at = None
                    state.skill_reported = True
                    next_skill_at = min(next_skill_at, now + SKILL_RETRY_FAIL)
                if state.skill_good_id is None and SKILL_GOOD["id"]:
                    state.skill_good_id = SKILL_GOOD["id"]     # another bot already found the working id
                # no reply to the last 248 -> report what the server DID send, and try the next id right away
                if (not state.skill_reported and not state.skill_ok
                        and now - state.last_skill_sent > SKILL_NO_REPLY_SEC):
                    state.skill_reported = True
                    udp_log_print(f"{tag} movement: no skill reply for id={state.last_skill_id}; "
                                  f"server cmds in the next 3 s: {state.skill_resp}")
                gate_ok = (now - last_force_at >= SKILL_AFTER_SYNC_SEC
                           and (cur_phase != 2 or now - phase2_at >= SKILL_AFTER_FIGHT_SEC))
                if (SKILL_ENABLED and now >= next_skill_at and now >= state.skill_cd_until
                        and state.send_reliable and cur_phase in (None, 2) and gate_ok):
                    try:
                        if not cap_printed:
                            cap_printed = True
                            for raw in CAPTURE_248_RAW:
                                cb_ = bytearray()
                                for v_ in raw:
                                    _put_varint(cb_, v_)
                                udp_log_print(f"{tag} REAL capture 248 body = {cb_.hex()}  varints={raw}")
                        own = list(state.join_skills or [])
                        known = [k for k in KNOWN_ACTIVE_SKILLS if (not own or k in own)]
                        sk_id = state.skill_good_id or (known[0] if known else ACTIVE_SKILL_ID)
                        # nearest enemy (exact position the server sent us), like the real client's target
                        en = None
                        for sid_, inf_ in state.enemies.items():
                            p_ = inf_.get("pos")
                            if p_ is None or now - inf_.get("seen", 0) > CHASE_MAX_AGE * 2 or inf_.get("physx_pose") == 8:
                                continue
                            d_ = math.hypot(p_[0] - mover.x, p_[2] - mover.z)
                            if en is None or d_ < en[0]:
                                en = (d_, sid_, p_)
                        if en is None or en[0] > SKILL_MAX_DIST:
                            next_skill_at = now + 1.0              # capture: skill is used with an enemy 34..90 m ahead
                            if now - state.last_skill_sent > 5.0:
                                state.last_skill_sent = now - 4.0   # (log throttle only)
                                udp_log_print(f"{tag} movement: skill waits - no enemy within {SKILL_MAX_DIST // 1000} m"
                                              + (f" (nearest {int(en[0] // 1000)} m)" if en else " (none known)"))
                        else:
                            next_skill_at = now + SKILL_EVERY
                            # face the enemy so that Direction == our 2001 rot (capture: identical) and he is in front
                            mover.yaw = math.degrees(math.atan2(en[2][2] - mover.z, en[2][0] - mover.x)) % 360.0
                            rot, tdir, vel, aim = mover.frame_fields()
                            vpos = (int(en[2][0]), int(en[2][1]), int(en[2][2]))
                            vdir = (int(rot[0]), int(rot[1]), int(rot[2]))
                            state.skill_resp = []
                            state.skill_reported = False
                            state.last_skill_id = sk_id
                            state.last_skill_variant = 0
                            state.last_skill_variant_label = "capture-like"
                            state.last_skill_sent = time.time()
                            sb = bytearray()
                            _put_varint(sb, int(pid))
                            _put_varint(sb, int(sk_id))
                            for v_ in vpos:
                                _put_zigvarint(sb, v_)
                            for v_ in vdir:
                                _put_zigvarint(sb, v_)
                            _put_varint(sb, 0)                         # TargetId = 0 (all captures)
                            wire = await state.send_reliable(248, bytes(sb))
                            skills_sent += 1
                            rawv = []
                            qq = 0
                            while qq < len(sb):
                                v_, qq = _rd_varint(bytes(sb), qq)
                                rawv.append(v_)
                            wl = len(wire) if wire else 0
                            udp_log_print(f"{tag} movement: USE_ACTIVE_SKILL (248) #{skills_sent} skill={sk_id} "
                                          f"enemy=0x{(state.full_id_of(en[1]) or 0):08X} dist={int(en[0])}")
                            udp_log_print(f"{tag}    248 body[{len(sb)}]={bytes(sb).hex()}  varints={rawv}")
                            udp_log_print(f"{tag}    248 wire[{wl}]={wire.hex() if wire else None}"
                                          + ("" if wl == 42 else "   !! capture is always 42 bytes (84 hex)"))
                            udp_log_print(f"{tag}    ctx: mover=({int(mover.x)},{int(mover.y)},{int(mover.z)}) "
                                          f"server=({int(x)},{int(y)},{int(z)}) since_fight={now - phase2_at:.1f}s "
                                          f"since_sync={now - last_force_at:.1f}s")
                    except Exception as e:
                        udp_log_print(f"{tag} skill send err: {e!r}")

            # ---- cmd 543 RUDP_C2S_PUSH_AUTOFLIGHT_ENEMRY: capture = right after the server's 542 (state 2) the
            #      client sends  varint bomb_id, varint enemy_full_id, zigzag drone x,y,z  -> only then the drone flies
            pd_ = state.drone_pending
            if pd_ is not None and state.send_reliable:
                state.drone_pending = None
                try:
                    t_now = time.time()
                    best = None
                    for sid_, inf_ in state.enemies.items():
                        p_ = inf_.get("pos")
                        if p_ is None or t_now - inf_.get("seen", 0) > CHASE_MAX_AGE * 2 or inf_.get("physx_pose") == 8:
                            continue
                        fid_ = state.full_id_of(sid_)
                        if not fid_:
                            continue
                        d_ = math.hypot(p_[0] - pd_[1], p_[2] - pd_[3])
                        if best is None or d_ < best[0]:
                            best = (d_, fid_)
                    if best is None or best[0] > DRONE_TARGET_MAX:
                        if t_now - pd_[4] < 2.0:
                            state.drone_pending = pd_          # no enemy yet -> try again next tick
                    else:
                        state.my_bombs.discard(pd_[0])
                        pb = bytearray()
                        _put_varint(pb, int(pd_[0]))
                        _put_varint(pb, int(best[1]))
                        for v_ in (pd_[1], pd_[2], pd_[3]):
                            _put_zigvarint(pb, int(v_))
                        await state.send_reliable(543, bytes(pb))
                        udp_log_print(f"{tag} movement: PUSH_AUTOFLIGHT_ENEMY (543) bomb={pd_[0]} "
                                      f"enemy=0x{best[1]:08X} dist={int(best[0])} body={bytes(pb).hex()}")
                except Exception as e:
                    udp_log_print(f"{tag} 543 send err: {e!r}")

            body = build_player_state_upload(
                player_id=int(pid), pos=(px, py, pz), rot=rot, tdir=tdir, vel=vel,
                aim_float=aim, server_time=elapsed_ms, physx_state=phys_state,
                physx_pose=pose, platform=0, low_grav=0, ping=int(ping_val))
            hdr = await _build_state_header(mk, 2001, body, udp_key_b, nr_layout)
            await loop.sock_sendto(sock, hdr + body, remote_addr)

            if now >= due_log:
                due_log = now + 3.0
                udp_log_print(f"{tag} movement: {mode} pos=({px},{py},{pz}) pose={pose} st={phys_state}"
                              + (f" nav={mover.mode}" if mode == "ground" and mover is not None else ""))
        except Exception as e:
            udp_log_print(f"{tag} movement error: {e!r}")
            interval = 0.2

        # drift-free schedule: capture dt = 99 ms median (sd ~2.5 ms), so no 5% random jitter
        next_tick += interval
        delay = next_tick - time.time()
        if delay < -0.5:                      # fell far behind (dead idle / lag) -> resync
            next_tick = time.time()
            delay = 0.0
        delay = max(0.0, delay + random.gauss(0.0, 0.002))
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=delay)
        except asyncio.TimeoutError:
            pass


async def movement_loop(sock, remote_addr, udp_key_b, match_code,
                        state, stop_event, tag, **kwargs):
    return await movement_loop_random(
        sock, remote_addr, udp_key_b, match_code,
        state, stop_event, tag, **kwargs
    )

def _uleb(v):
    out = bytearray()
    _put_varint(out, int(v))
    return bytes(out)


async def play_game(server_ip_port, prepare_packets, post_packet, udp_key, match_code,
                    account_id, player_region, client_version, tag="[?]",
                    account_jwt="", sleep_ms=0, squad_done=None, game_mode="CS"):
    match_start = time.time()
    ping_task = afk_task = hello_task = sock = None
    ping_stop = asyncio.Event()
    afk_stop = asyncio.Event()
    state = MovementState(account_id)
    state.tag = tag
    state.squad = squad_done
    try:
        ip, port = server_ip_port.split(":")
        port = int(port)
        resolved_ip = socket.gethostbyname(ip)
        loop = asyncio.get_event_loop()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        optimize_udp_socket(sock)
        sock.setblocking(False)
        udp_key_b = bytes.fromhex(udp_key)
        remote = (resolved_ip, port)
        gap = sleep_ms / 1000.0 if sleep_ms else 0.02
        if account_jwt:
            auth_pkt = await build_auth_datagram(account_jwt, account_id)
            await loop.sock_sendto(sock, auth_pkt, remote)
            udp_log_print(f"{tag} auth   raw AES datagram sent ({len(auth_pkt)}B)")
        hello_hex = await build_hello_packet(f"{account_id}_2585", udp_key_b, match_code)
        hello_bytes = bytes.fromhex(hello_hex)
        await loop.sock_sendto(sock, hello_bytes, remote)
        udp_log_print(f"{tag} UDP connected  remote={resolved_ip}:{port}")
        ack_state = "waiting_for_hello_reply"
        startup_sent = False
        local_closed = False
        send_lock = asyncio.Lock()
        ru_layout, nr = await layouts_from_mask(match_code)
        state.conn_start = time.time()
        rel_oid = [len(prepare_packets) + 1]   # capture 2.133.18: PREPARE=0,1  POST=2  next reliable = 3
        ping_sent = {}
        tick_base = random.randint(3_000_000, 20_000_000)

        async def send_reliable(cmd, content):
            oid = rel_oid[0]
            rel_oid[0] = (oid + 1) & 0xFFFF
            pkt = await build_packet(random.randint(0x5A, 0x63), ru_layout, 2, cmd, oid, 1,
                                     content, udp_key_b)
            await loop.sock_sendto(sock, pkt, remote)
            return pkt
        state.send_reliable = send_reliable

        async def ka_loop():
            # capture: UDP_PING (cmd 3, unencrypted) right after join POST, then every ~1.02 s.
            # payload = SendTickCount, AveragePing, PingA500, RudpResendRate (all varints)
            while not ping_stop.is_set() and ack_state != "startup_sent":
                try:
                    await asyncio.wait_for(ping_stop.wait(), timeout=0.1)
                except asyncio.TimeoutError:
                    pass
            while not ping_stop.is_set():
                now = time.time()
                tick = (tick_base + int((now - state.conn_start) * 1000)) & 0x7FFFFFFF
                ping_sent[tick] = now
                if len(ping_sent) > 64:
                    for k_ in sorted(ping_sent)[:32]:
                        ping_sent.pop(k_, None)
                avg = int(state.ping_ms) if state.ping_ms else 0
                content = _uleb(tick) + _uleb(avg) + _uleb(0) + _uleb(0)
                pkt = await build_packet(random.choice([0x6C, 0x68, 0x64, 0x6A, 0x66, 0x6D]),
                                         nr, 0, 3, None, 0, content, udp_key_b, encrypted=False)
                try:
                    await loop.sock_sendto(sock, pkt, remote)
                except Exception:
                    pass
                try:
                    await asyncio.wait_for(ping_stop.wait(), timeout=random.uniform(0.99, 1.05))
                except asyncio.TimeoutError:
                    pass

        async def hello_retry_loop():
            for _ in range(8):
                if ping_stop.is_set() or ack_state != "waiting_for_hello_reply":
                    return
                try:
                    await asyncio.wait_for(ping_stop.wait(), timeout=0.8)
                except asyncio.TimeoutError:
                    pass
                if ping_stop.is_set() or ack_state != "waiting_for_hello_reply":
                    return
                try:
                    await loop.sock_sendto(sock, hello_bytes, remote)
                    udp_log_print(f"{tag}   HELLO retry")
                except Exception:
                    pass

        ping_task = asyncio.create_task(ka_loop())
        hello_task = asyncio.create_task(hello_retry_loop())
        last_activity = time.time()

        async def send_join_match():
            nonlocal ack_state, startup_sent
            if startup_sent:
                return
            async with send_lock:
                if startup_sent:
                    return
                for p in prepare_packets:
                    await loop.sock_sendto(sock, bytes.fromhex(p), remote)
                    await capture_sent_async(p, udp_key_b, tag, cmd_hint=447,
                                             note="join_match PREPARE", match_code=match_code)
                    await asyncio.sleep(gap)
                await asyncio.sleep(gap)
                await loop.sock_sendto(sock, bytes.fromhex(post_packet), remote)
                await capture_sent_async(post_packet, udp_key_b, tag, cmd_hint=448,
                                         note="join_match POST", match_code=match_code)
                startup_sent = True
                ack_state = "startup_sent"
                udp_log_print(f"{tag} → PREPARE×{len(prepare_packets)}+POST sent "
                              f"(captured to {PACKET_CAPTURE_FILE})")

        async def delayed_loading_end():
            await asyncio.sleep(1.5)
            try:
                await send_reliable(899, b"")       # RUDP_C2S_LOADING_END (capture t+6.5s)
                try:
                    await send_reliable(1446, b"")  # RUDP_SYNC_ALL_LOADOUT_SUPPORT_SLOT_STATE (capture: once, right after join)
                    udp_log_print(f"{tag} → SYNC_ALL_LOADOUT_SUPPORT_SLOT_STATE (1446) sent")
                except Exception as e:
                    udp_log_print(f"{tag} 1446 err: {e!r}")
                udp_log_print(f"{tag} → LOADING_END (899) sent")
            except Exception:
                pass

        loading_task = None
        seen_oids = set()
        rx_next = [None]            # cumulative ACK state (capture: acks are monotonic "next expected oid")
        rx_pending = set()
        rx_stall = [0.0]
        startup_at = None
        got_130 = False
        join_retries = 0

        async def resend_join_match():
            async with send_lock:
                for p in prepare_packets:
                    await loop.sock_sendto(sock, bytes.fromhex(p), remote)
                    await asyncio.sleep(gap)
                await asyncio.sleep(gap)
                await loop.sock_sendto(sock, bytes.fromhex(post_packet), remote)

        def start_movement(reason):
            nonlocal afk_task, loading_task
            if afk_task is not None and not afk_task.done():
                return
            if loading_task is None:
                loading_task = asyncio.create_task(delayed_loading_end())
            afk_stop.clear()
            afk_task = asyncio.create_task(movement_loop_random(
                sock, remote, udp_key_b, match_code, state, afk_stop, tag,
                send_hz=MOVE_HZ, y_jitter=8, game_mode=game_mode,
                squad_done=squad_done))
            udp_log_print(f"{tag} movement: task spawned ({reason})")

            def _afk_done(t):
                try:
                    if not t.cancelled() and t.exception() is not None:
                        udp_log_print(f"{tag} movement CRASHED: {t.exception()!r} -> will restart")
                except Exception:
                    pass
            afk_task.add_done_callback(_afk_done)

        while not local_closed:
            all_dead = squad_all_dead(squad_done)
            elapsed = time.time() - match_start
            silence_limit = CS_SILENCE_TIMEOUT if game_mode in CS_MODES else UDP_SILENCE_TIMEOUT
            if time.time() - last_activity > silence_limit:
                udp_log_print(f"{tag} no UDP response for {silence_limit}s — closing UDP, next match")
                break
            if elapsed > 3600 or (elapsed > 1500 and all_dead):
                udp_log_print(f"{tag} match timeout ({int(elapsed)}s) — closing")
                break

            # whole squad dead -> leave match once (glory/XP is kept)
            if (squad_done is not None and all_dead and startup_sent and not state.quit_sent
                    and (game_mode not in CS_MODES or cs_match_over(state))):
                try:
                    await send_reliable(191, b"\x08\x01")
                    state.quit_sent = True
                    state.quit_at = time.time()
                    udp_log_print(f"{tag} 🚪 squad wiped out → RUDP_PLAYER_QUIT_REQ (191) sent")
                except Exception:
                    pass
            if state.quit_sent and state.quit_at and time.time() - state.quit_at > 12:
                udp_log_print(f"{tag} quit sent >12s ago — closing")
                break

            try:
                resp, sa = await asyncio.wait_for(loop.sock_recvfrom(sock, 65535), timeout=1.0)
                if resp:
                    last_activity = time.time()
                    frame = await decode_packet(resp, udp_key_b, match_code)
                    if frame:
                        cmd = frame.get('cmd')
                        oid = frame.get('orderId')
                        msg_key = frame.get('msgKey', 0)
                        content = frame.get('content')
                        flags = frame.get('flags') or 0

                        if _capture_enabled(cmd):
                            capture_packet("RESP", cmd, msg_key, oid, frame.get("flags"),
                                           frame.get("length"), resp, content=content,
                                           udp_key=udp_key_b, tag=tag, kind=frame.get("kind"),
                                           layout=frame.get("layout"), crc_ok=frame.get("crcOk"),
                                           match_code=match_code)

                        if cmd not in (2001, 2012, 2002, 2003, 2005, 2010, 3, 2000):
                            udp_log_print(f"{tag} ← cmd={cmd}({udp_cmd_name(cmd)}) "
                                          f"oid={oid} len={len(resp)}")

                        # ACK = CUMULATIVE "next expected oid", never goes backwards (real client: 576 acks,
                        # 0 non-monotonic, retransmits 0.1 %).  The old per-packet LE16(oid+1) went BACKWARDS
                        # whenever the server re-sent an old packet -> server kept re-sending (12 % retransmits).
                        if (flags & 1) and oid is not None and frame.get("kind") == "RUDP":
                            dup = (oid in seen_oids)
                            # monotonic: capture acks are 576/576 non-decreasing. The old per-packet oid+1 went
                            # backwards on every re-sent old packet; the cumulative version stalled on holes
                            # (873 of 900 oids re-sent in the first 30 s). Highest-seen+1 does neither.
                            if rx_next[0] is None or ((oid + 1 - rx_next[0]) & 0xFFFF) < 0x8000:
                                rx_next[0] = (oid + 1) & 0xFFFF
                            da = await build_packet(random.randint(0x64, 0x6D), nr, 0, 2, None, 1,
                                                    (rx_next[0] & 0xFFFF).to_bytes(2, "little"),
                                                    udp_key_b)
                            await loop.sock_sendto(sock, da, sa)
                            if dup:
                                continue          # duplicate resend: ack only
                            seen_oids.add(oid)
                            if len(seen_oids) > 6000:
                                seen_oids.clear()

                        if cmd == 4:
                            if udp_may_close(game_mode, state, squad_done, cmd, tag):
                                udp_log_print(f"{tag}   ★★ UDP_BYEBYE — match over, closing")
                                local_closed = True
                            else:
                                udp_log_print(f"{tag}   UDP_BYEBYE ignored (squad still alive)")
                        elif cmd == 192:
                            if state.quit_sent:
                                udp_log_print(f"{tag}   💰 QUIT_RES (192) — leaving match.")
                                local_closed = True
                                continue
                        elif cmd == 6:
                            r6 = await build_packet(0x68, ru_layout, 2, 6, None, 1,
                                                    b"\x01\x00", udp_key_b)
                            # (anti-kick echo like capture: MUDP_CONNECT_ACK content 0100)
                            await loop.sock_sendto(sock, r6, sa)
                        elif cmd == 2000 and content and len(content) >= 2:
                            # echo tick without the trailing phase byte (capture)
                            r2000 = await build_packet(0x6D, nr, 0, 2000, None, 0,
                                                       content[:-1], udp_key_b, encrypted=False)
                            await loop.sock_sendto(sock, r2000, sa)
                            dispatch_incoming(cmd, content, state, tag)
                        elif cmd == 3:
                            # server's PING reply: measure RTT, NEVER answer (would ping-pong)
                            try:
                                t_echo, _p = _rd_varint(content or b"\x00", 0)
                                t_s = ping_sent.pop(t_echo, None)
                                if t_s is not None:
                                    rtt = int((time.time() - t_s) * 1000)
                                    state.ping_ms = rtt if not state.ping_ms else int(state.ping_ms * 0.7 + rtt * 0.3)
                            except Exception:
                                pass
                        elif cmd == 1:
                            if ack_state == "waiting_for_hello_reply":
                                ack_state = "ready_to_send_startup"
                                udp_log_print(f"{tag}   HELLO reply received → ready")
                        elif cmd == 130:
                            udp_log_print(f"{tag}   JOIN_MATCH_FINISHED ✅ — in game!")
                            got_130 = True
                            start_movement("JOIN_MATCH_FINISHED")
                        elif cmd == 103:
                            if udp_may_close(game_mode, state, squad_done, cmd, tag):
                                udp_log_print(f"{tag}   MATCH_END")
                                local_closed = True
                            else:
                                udp_log_print(f"{tag}   MATCH_END ignored (squad still alive)")
                        if cmd != 2000:
                            dispatch_incoming(cmd, content, state, tag, verbose=False)
            except asyncio.TimeoutError:
                pass
            except Exception as e:
                udp_log_print(f"{tag} UDP err: {e}")
                await asyncio.sleep(0.2)
            if ack_state == "ready_to_send_startup" and not startup_sent:
                await send_join_match()
            if startup_sent and startup_at is None:
                startup_at = time.time()
            # cmd 130 (JOIN_MATCH_FINISHED) can get lost: re-send PREPARE+POST up to
            # JOIN_FINISH_RETRIES times, and if it still never comes start moving anyway.
            if startup_sent and startup_at is not None and not got_130:
                waited_j = time.time() - startup_at
                if join_retries < JOIN_FINISH_RETRIES and waited_j > JOIN_FINISH_WAIT * (join_retries + 1):
                    join_retries += 1
                    udp_log_print(f"{tag} JOIN_MATCH_FINISHED not received after {int(waited_j)}s "
                                  f"-> resend PREPARE+POST (retry {join_retries}/{JOIN_FINISH_RETRIES})")
                    try:
                        await resend_join_match()
                    except Exception as e:
                        udp_log_print(f"{tag} resend join err: {e!r}")
            # (re)start movement: normal path, fallback after the retries, or crash restart
            if (startup_sent and startup_at is not None and state.alive
                    and (afk_task is None or afk_task.done())
                    and (got_130 or (join_retries >= JOIN_FINISH_RETRIES
                                     and time.time() - startup_at > JOIN_FINISH_WAIT * (JOIN_FINISH_RETRIES + 1)))):
                start_movement("restart/fallback" if got_130 else "fallback: JOIN_MATCH_FINISHED not received")
    except Exception as e:
        udp_log_print(f"{tag} UDP err: {e}")
    finally:
        ping_stop.set()
        afk_stop.set()
        for t in (ping_task, hello_task, afk_task):
            if t:
                t.cancel()
        if sock:
            try:
                sock.close()
            except Exception:
                pass
        udp_log_print(f"{tag} UDP closed  (movement: id={state.my_id} "
                      f"pos={state.my_pos} alive={state.alive})")
        if squad_done is not None:
            squad_done["count"] = squad_done.get("count", 0) + 1
            if squad_done["count"] >= squad_done["total"]:
                squad_done["event"].set()

class _NullFile:
    def write(self, *_a):
        return 0

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


def _open_log(path, mode):
    """open() for the two big log files that honours UDP_LOG_ENABLED / PACKET_CAPTURE_ENABLED."""
    if path == UDP_LOG_FILE and not UDP_LOG_ENABLED:
        return _NullFile()
    if path == PACKET_CAPTURE_FILE and not PACKET_CAPTURE_ENABLED:
        return _NullFile()
    return open(path, mode, encoding="utf-8")


def _udp_log(line):
    if not UDP_LOG_ENABLED:
        return
    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    if "cmd=3(" in line:
        return
    try:
        with _open_log(UDP_LOG_FILE, "a") as f:
            f.write(f"[{ts}] {line}\n")
    except Exception:
        pass


_IMPORTANT_RE = None


def _is_important(line):
    global _IMPORTANT_RE
    if _IMPORTANT_RE is None:
        words = [w for w in TERMINAL_IMPORTANT if w]
        _IMPORTANT_RE = re.compile("|".join(re.escape(w) for w in words), re.IGNORECASE) if words else False
    return bool(_IMPORTANT_RE) and _IMPORTANT_RE.search(line) is not None


def udp_log_print(line):
    if "cmd=3(" in line:
        return
    if TERMINAL_PRINT or _is_important(line):
        print(line)
    _udp_log(line)


# ─────────────────────────── PACKET CAPTURE (448 / 449 / 100) ───────────────────────────

_capture_lock = threading.Lock()


def _capture_enabled(cmd):
    return PACKET_CAPTURE_ENABLED and cmd in CAPTURE_CMDS


def _try_decode_body(content, udp_key_b=None, tag="[cap]"):
    """Best-effort protobuf decode of a captured body. Never raises."""
    if content is None:
        return None
    out = {"len": len(content), "hex": content.hex()}
    try:
        fields = parse_proto(content)
        safe = {}
        for k, vals in fields.items():
            entry = []
            for kind, v in vals:
                if kind == "bytes":
                    entry.append({"kind": "bytes", "hex": v})
                else:
                    entry.append({"kind": kind, "value": v})
            safe[str(k)] = entry
        out["proto"] = safe
    except Exception:
        pass
    return out

def capture_packet(direction, cmd, msg_key, order_id, flags, length,
                   raw_bytes, content=None, udp_key=None, tag="[?]",
                   kind=None, layout=None, crc_ok=None, note=None,
                   match_code=None):
    """
    Append a packet record to PACKET_CAPTURE_FILE (JSONL).
    direction: 'REQ' (we sent) or 'RESP' (we received)
    Records the UDP key (hex) and the layout/mask (match_code) with every entry.
    """
    if not _capture_enabled(cmd):
        return

    if isinstance(udp_key, (bytes, bytearray)):
        udp_key_hex = bytes(udp_key).hex()
    elif isinstance(udp_key, str):
        udp_key_hex = udp_key
    else:
        udp_key_hex = None

    mask_list = None
    if match_code is not None:
        try:
            mask_list = [int(c) for c in str(match_code).strip()]
        except Exception:
            mask_list = None

    rec = {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
        "direction": direction,
        "cmd": cmd,
        "cmd_name": UDP_CMD.get(cmd, f"CMD_{cmd}"),
        "msg_key": msg_key,
        "order_id": order_id,
        "flags": flags,
        "length": length,
        "kind": kind,
        "layout": layout,
        "match_code": mask_list,
        "match_code_raw": str(match_code) if match_code is not None else None,
        "udp_key_hex": udp_key_hex,
        "crc_ok": crc_ok,
        "tag": tag,
        "raw_hex": raw_bytes.hex() if isinstance(raw_bytes, (bytes, bytearray)) else str(raw_bytes),
        "raw_len": len(raw_bytes) if isinstance(raw_bytes, (bytes, bytearray)) else None,
    }
    if note:
        rec["note"] = note
    if content is not None:
        rec["body"] = _try_decode_body(content, udp_key, tag)
    with _capture_lock:
        try:
            with _open_log(PACKET_CAPTURE_FILE, "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        except Exception as e:
            udp_log_print(f"{tag} capture write err: {e}")


async def capture_sent_async(pkt_hex_or_bytes, udp_key_b, tag,
                             cmd_hint=None, note=None, match_code=None):
    if not PACKET_CAPTURE_ENABLED:
        return
    try:
        data = bytes.fromhex(pkt_hex_or_bytes) if isinstance(pkt_hex_or_bytes, str) \
               else bytes(pkt_hex_or_bytes)
    except Exception:
        return
    if len(data) < 4:
        return
    frame = await decode_packet(data, udp_key_b, match_code)
    if not frame:
        if cmd_hint is not None and _capture_enabled(cmd_hint):
            capture_packet("REQ", cmd_hint, data[0], None, None, len(data),
                           data, udp_key=udp_key_b, tag=tag,
                           match_code=match_code,
                           note=(note or "") + " decode-failed")
        return
    cmd = frame.get("cmd")
    if cmd is None:
        cmd = cmd_hint
    if not _capture_enabled(cmd):
        return
    capture_packet(
        "REQ", cmd, frame.get("msgKey"), frame.get("orderId"),
        frame.get("flags"), frame.get("length"), data,
        content=frame.get("content"), udp_key=udp_key_b, tag=tag,
        kind=frame.get("kind"), layout=frame.get("layout"),
        crc_ok=frame.get("crcOk"), note=note,
        match_code=match_code,
    )



def collect_all_ints(obj, out):
    if isinstance(obj, dict):
        if "data" in obj and isinstance(obj["data"], int):
            out.add(obj["data"])
        for v in obj.values():
            collect_all_ints(v, out)
    elif isinstance(obj, list):
        for x in obj:
            collect_all_ints(x, out)
    elif isinstance(obj, int):
        out.add(obj)


def _match_info_from_frame(ptype, cmd, decoded):
    if not isinstance(decoded, dict):
        return None
    is_matchmaking = (ptype == 0x03 and cmd == 5)
    is_reconnect = (ptype == 0x11 and cmd == 3)
    if not (is_matchmaking or is_reconnect):
        return None
    r5 = decoded.get("5") or {}
    if not isinstance(r5, dict):
        return None
    ip_port = r5.get("2")
    udp_key = r5.get("3")
    token = r5.get("4")
    if isinstance(ip_port, dict):
        ip_port = ip_port.get("data")
    if isinstance(udp_key, dict):
        udp_key = udp_key.get("data")
    if isinstance(token, dict):
        token = token.get("data")
    mcode = r5.get("42")
    if isinstance(mcode, dict):
        mcode = mcode.get("data")
    if (isinstance(ip_port, str) and ":" in ip_port
            and isinstance(udp_key, str)
            and isinstance(token, str) and mcode):
        r5_clean = dict(r5)
        r5_clean["2"] = ip_port
        r5_clean["3"] = udp_key
        r5_clean["4"] = token
        r5_clean["42"] = str(mcode)
        return r5_clean
    return None


def _extract_leave_info(decoded):
    if not isinstance(decoded, dict):
        return None, "UNKNOWN"
    data = decoded.get("5", {})
    if not isinstance(data, dict):
        return None, "UNKNOWN"
    lid = data.get("1")
    if isinstance(lid, dict):
        lid = lid.get("data")
    reason = data.get("2")
    if isinstance(reason, dict):
        reason = reason.get("data")
    if isinstance(reason, int):
        rname = LEAVE_REASONS.get(reason, f"UNKNOWN_{reason}")
    else:
        rname = f"UNKNOWN_{reason}" if reason is not None else "UNKNOWN"
    return lid, rname


def _dump_leave_packet(tag, decoded, payload_bytes):
    udp_log_print(f"{tag} ── LEAVE_NTF FULL DUMP ─────────────────────────")
    try:
        pretty = json.dumps(decoded, indent=2, default=str, ensure_ascii=False)
    except Exception:
        pretty = repr(decoded)
    for line in pretty.splitlines():
        udp_log_print(f"{tag}   {line}")
    hexstr = payload_bytes.hex() if isinstance(payload_bytes, (bytes, bytearray)) else str(payload_bytes)
    for i in range(0, len(hexstr), 64):
        udp_log_print(f"{tag}   HEX {hexstr[i:i+64]}")
    udp_log_print(f"{tag} ────────────────────────────────────────────────")


def _dump_frame_response(tag, ptype, cmd, decoded, payload):
    udp_log_print(f"{tag}  ↳ {describe(ptype, cmd)}  len={len(payload)}")
    if decoded is None:
        hexstr = payload.hex()
        for i in range(0, len(hexstr), 96):
            udp_log_print(f"{tag}     RAW {hexstr[i:i+96]}")
        return
    try:
        body = json.dumps(decoded, default=str, ensure_ascii=False, indent=1)
    except Exception:
        body = repr(decoded)
    for line in body.splitlines():
        udp_log_print(f"{tag}     {line}")


def _minfo_key(m):
    return (str(m.get("42")), str(m.get("2")), str(m.get("3")))


def _is_old_match(holder, minfo, tag):
    """Parallel mode: after a TCP reconnect the server may send the RECONNECT info of a match that is already
    running in the background (its UDP is alive) -> never connect to it a second time."""
    known = holder.get("known_matches")
    if known and _minfo_key(minfo) in known:
        udp_log_print(f"{tag} ignoring OLD match info (that match is already running in the background)")
        return True
    return False


async def slave_loop(acct, holder, match_infos, stop_evt):
    tag = acct["tag"]
    region = acct.get("region", REGION)
    ip, port = acct["game_server"].split(":")
    key, iv = acct["key"], acct["iv"]
    jwt = acct["jwt"]
    ingame_id = int(acct["ingame_id"])
    ts = acct["ts"]
    auth_online = await build_auth_packet(ingame_id, jwt, ts, key, iv, region, "OnLine")
    ka_bytes = await send_keep_alive(region)
    remote_version = acct["cfg"].get("remote_version", _PLAY_VERSION)
    join_attempts = 0
    while not stop_evt.is_set():
        writer = ka_stop = ka_task = None
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            writer.write(auth_online)
            await writer.drain()
            writer.write(ka_bytes)
            await writer.drain()
            udp_log_print(f"{tag} ONLINE auth sent id={ingame_id}")
            ka_stop = asyncio.Event()
            async def ka_loop():
                while not ka_stop.is_set():
                    try:
                        await asyncio.sleep(15)
                        writer.write(ka_bytes)
                        await writer.drain()
                    except Exception:
                        return
            ka_task = asyncio.create_task(ka_loop())
            udp_log_print(f"{tag} waiting for master's team code...")
            try:
                await asyncio.wait_for(holder["team_code_ready"].wait(), 30)
            except asyncio.TimeoutError:
                udp_log_print(f"{tag} timeout waiting for team code")
                ka_stop.set()
                ka_task.cancel()
                writer.close()
                continue
            team_code = holder["team_code"]
            j = br_join_team_pkt(team_code, region, remote_version, key, iv)
            writer.write(j)
            await writer.drain()
            udp_log_print(f"{tag} JOIN via team code sent code={team_code!r}")
            joined = False
            retry_join = False
            join_sent_at = time.time()
            buf = bytearray()
            while not stop_evt.is_set():
                # no real GROUP/JOIN_NTF in time -> reconnect + join again (max JOIN_MAX_RETRIES)
                if not joined and time.time() - join_sent_at > JOIN_CONFIRM_WAIT:
                    if join_attempts < JOIN_MAX_RETRIES:
                        join_attempts += 1
                        udp_log_print(f"{tag} join NOT confirmed after {int(JOIN_CONFIRM_WAIT)}s "
                                      f"-> retry {join_attempts}/{JOIN_MAX_RETRIES} (reconnect)")
                        retry_join = True
                        break
                    joined = True
                    holder["slave_joined"].add(ingame_id)
                    udp_log_print(f"{tag} assumed joined (retries exhausted)")
                try:
                    chunk = await asyncio.wait_for(reader.read(65536), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                except Exception:
                    break
                if not chunk:
                    break
                buf.extend(chunk)
                while len(buf) >= 2:
                    # 2-byte Keepalive pulse detection (0x02 + region byte)
                    if buf[0] == 0x02 and buf[1] in (0x00, 0x14, 0x15, 0x19):
                        del buf[:2]
                        continue

                    if len(buf) < 5:
                        break

                    ptype = buf[0]
                    plen = int.from_bytes(buf[1:5], "big")

                    # Stream de-sync protection
                    if plen > 65535:
                        del buf[:1]
                        continue

                    if len(buf) < 5 + plen:
                        break

                    payload = bytes(buf[5:5 + plen])
                    del buf[:5 + plen]
                    decoded = None
                    try:
                        decoded = await DeCode_PackEt(payload.hex())
                    except Exception:
                        pass
                    cmd = decoded.get("4") if isinstance(decoded, dict) else None
                    _dump_frame_response(tag, ptype, cmd, decoded, payload)
                    if ptype == 0x03 and cmd in (11, 5):      # MATCHMAKING/START_NTF or MATCHMAKINGSUSS_NTF -> matchmaking is running
                        holder["mm_start_ntf"] = True
                    if ptype == 0x05 and not joined:
                        ok_join = False
                        if cmd == 6 or cmd == 10:
                            # real success = GROUP/JOIN_NTF (or START_NTF) that contains our id
                            seen_ids = set()
                            try:
                                collect_all_ints(decoded, seen_ids)
                            except Exception:
                                pass
                            ok_join = (cmd == 10) or (ingame_id in seen_ids) or not seen_ids
                        elif cmd is None and plen >= 200:
                            ok_join = True      # frame we could not decode: old behaviour
                        if ok_join:
                            joined = True
                            holder["slave_joined"].add(ingame_id)
                            udp_log_print(f"{tag} joined squad (confirmed, cmd={cmd})")
                    if ptype == 0x05 and isinstance(decoded, dict) and cmd == 8:
                        _dump_leave_packet(tag, decoded, payload)
                        lid, rn = _extract_leave_info(decoded)
                        who = f"id={lid}" + (" (me)" if lid == ingame_id else "")
                        udp_log_print(f"{tag} LEAVE_NTF  leaver={who}  reason={rn}")
                    if ptype == 0x05 and isinstance(decoded, dict) and cmd == 13:
                        udp_log_print(f"{tag} DISMISS_NTF — group destroyed")
                        holder.setdefault("dismissed_at", time.time())
                    if ptype == 0x05 and isinstance(decoded, dict) and cmd == 10:
                        udp_log_print(f"{tag} START_NTF")
                    minfo = _match_info_from_frame(ptype, cmd, decoded)
                    if minfo is not None and tag not in match_infos and not _is_old_match(holder, minfo, tag):
                        match_infos[tag] = minfo
                        udp_log_print(f"{tag} MATCH info ({describe(ptype, cmd)}) "
                                      f"server={minfo['2']}")
            ka_stop.set()
            ka_task.cancel()
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            if stop_evt.is_set():
                break
            if retry_join:
                await asyncio.sleep(1.0)      # let the server drop the stale session first
        except asyncio.CancelledError:        # squad closed -> close this TCP connection RIGHT NOW
            try:
                if ka_stop is not None:
                    ka_stop.set()
                if ka_task is not None:
                    ka_task.cancel()
                if writer is not None:
                    writer.close()
            except Exception:
                pass
            raise
        except Exception as e:
            udp_log_print(f"{tag} conn err: {e}")
            await asyncio.sleep(2.0)


async def master_loop(acct, slave_ids, holder, match_infos, use_duo=False, game_mode="CS"):
    tag = acct["tag"]
    region = acct.get("region", REGION)
    ip, port = acct["game_server"].split(":")
    key, iv = acct["key"], acct["iv"]
    jwt = acct["jwt"]
    ingame_id = int(acct["ingame_id"])
    ts = acct["ts"]
    slave_set = {int(x) for x in slave_ids}
    remote_version = acct["cfg"].get("remote_version", _PLAY_VERSION)
    auth_online = await build_auth_packet(ingame_id, jwt, ts, key, iv, region, "OnLine")
    ka_bytes = await send_keep_alive(region)
    reader, writer = await asyncio.open_connection(ip, int(port))
    writer.write(auth_online)
    await writer.drain()
    writer.write(ka_bytes)
    await writer.drain()
    udp_log_print(f"{tag} ONLINE auth sent id={ingame_id}")
    ka_stop = asyncio.Event()
    async def ka_loop():
        while not ka_stop.is_set():
            try:
                await asyncio.sleep(15)
                writer.write(ka_bytes)
                await writer.drain()
            except Exception:
                return
    ka_task = asyncio.create_task(ka_loop())
    await asyncio.sleep(1.0)
    if game_mode == "CS_RANKED":
        c = pkt_create_team_cs_ranked(region, remote_version, key, iv)
        udp_log_print(f"{tag} CREATE CS RANKED SQUAD sent ({len(c)}B)")
    elif game_mode == "BR_RANKED":
        c = pkt_create_team_br_ranked(region, remote_version, key, iv)
        udp_log_print(f"{tag} CREATE BR RANKED SQUAD sent ({len(c)}B)")
    elif game_mode == "BR":
        c = pkt_create_team_br(region, remote_version, key, iv)
        udp_log_print(f"{tag} CREATE BATTLE ROYALE SQUAD sent ({len(c)}B)")
    elif use_duo:
        c = lw_create_duo_pkt(region, remote_version, key, iv)
        udp_log_print(f"{tag} CREATE DUO sent ({len(c)}B)")
    else:
        c = br_create_squad_pkt(region, remote_version, key, iv)
        udp_log_print(f"{tag} CREATE CLASH SQUAD sent ({len(c)}B)")
    writer.write(c)
    await writer.drain()
    created = False
    op31_sent = False
    buf = bytearray()
    async def start_watcher():
        # Squad create response (teamcode) na aane par har 2.5s me packet retry karega
        for attempt in range(1, 7):
            try:
                await asyncio.wait_for(holder["team_code_ready"].wait(), timeout=2.5)
                break
            except asyncio.TimeoutError:
                if holder["team_code_ready"].is_set():
                    break
                try:
                    writer.write(c)
                    await writer.drain()
                    udp_log_print(f"{tag} CREATE SQUAD retry #{attempt} sent")
                except Exception:
                    return

        if not holder["team_code_ready"].is_set():
            udp_log_print(f"{tag} no team code, cannot start")
            return
        t0 = time.time()
        while time.time() - t0 < 40:
            if holder["slave_joined"] >= slave_set:
                break
            await asyncio.sleep(0.4)
        await asyncio.sleep(SETTLE_AFTER_ALL_JOIN)
        gate = holder.get("start_gate")
        if gate is not None and not await gate():      # parallel: MAX_MATCH / MATCH_TO_PLAY
            udp_log_print(f"{tag} START not sent (MAX_MATCH reached / MATCH_TO_PLAY done)")
            return
        if game_mode == "CS_RANKED":
            s = cs_ranked_start_squad_pkt(ingame_id, region, key, iv)
        elif game_mode == "BR_RANKED":
            s = br_ranked_start_squad_pkt(ingame_id, region, key, iv)
        else:
            s = br_start_squad_pkt(ingame_id, region, key, iv)
        try:
            writer.write(s)
            await writer.drain()
        except Exception as e:
            udp_log_print(f"{tag} start write err: {e}")
            return
        holder["start_sent_at"] = time.time()
        udp_log_print(f"{tag} START sent ({len(s)}B) joined={sorted(holder['slave_joined'])}")
        if (holder.get("parallel") and START_REPEAT_INTERVAL > 0
                and game_mode not in ("CS_RANKED", "BR_RANKED")):
            # parallel.py: keep sending START until the match data arrives (a lost START would stall the squad)
            while tag not in match_infos and time.time() - holder["start_sent_at"] < MATCH_FIND_TIMEOUT:
                await asyncio.sleep(START_REPEAT_INTERVAL)
                if tag in match_infos:
                    break
                try:
                    writer.write(s)
                    await writer.drain()
                except Exception:
                    break
    start_task = asyncio.create_task(start_watcher())
    async def cancel_watcher():
        evt = holder.get("cancel_mm")
        if evt is None or game_mode != "CS_RANKED":
            return
        await evt.wait()
        try:
            cp = cs_ranked_cancel_pkt(ingame_id, region, key, iv)
            writer.write(cp)
            await writer.drain()
            udp_log_print(f"{tag} CANCEL CS RANKED MATCHMAKING sent ({len(cp)}B)")
        except Exception as e:
            udp_log_print(f"{tag} cancel write err: {e}")
    cancel_task = asyncio.create_task(cancel_watcher())
    try:
        while True:
            try:
                chunk = await asyncio.wait_for(reader.read(65536), timeout=30)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                udp_log_print(f"{tag} read err: {e}")
                break
            if not chunk:
                break
            buf.extend(chunk)
            while len(buf) >= 2:
                # 2-byte Keepalive pulse detection (0x02 + region byte)
                if buf[0] == 0x02 and buf[1] in (0x00, 0x14, 0x15, 0x19):
                    del buf[:2]
                    continue

                if len(buf) < 5:
                    break

                ptype = buf[0]
                plen = int.from_bytes(buf[1:5], "big")

                # Stream de-sync protection
                if plen > 65535:
                    del buf[:1]
                    continue

                if len(buf) < 5 + plen:
                    break

                payload = bytes(buf[5:5 + plen])
                del buf[:5 + plen]
                decoded = None
                try:
                    decoded = await DeCode_PackEt(payload.hex())
                except Exception:
                    pass
                cmd = decoded.get("4") if isinstance(decoded, dict) else None
                _dump_frame_response(tag, ptype, cmd, decoded, payload)
                if ptype == 0x03 and cmd in (11, 5):      # MATCHMAKING/START_NTF or MATCHMAKINGSUSS_NTF -> matchmaking is running
                    holder["mm_start_ntf"] = True
                if ptype == 0x05 and isinstance(decoded, dict):
                    data = decoded.get("5", {})
                    if cmd == 1 and not created and plen >= 100:
                        gid = None
                        if isinstance(data, dict):
                            g = data.get("1")
                            if isinstance(g, dict):
                                g = g.get("data")
                            if isinstance(g, int):
                                gid = g
                        top_g = decoded.get("1")
                        if isinstance(top_g, dict):
                            top_g = top_g.get("data")
                        if gid is None and isinstance(top_g, int):
                            gid = top_g
                        if gid is None and holder.get("parallel"):
                            gid = int(ingame_id)               # parallel.py: group id fallback = our id
                        created = True
                        holder["group_id"] = gid
                        holder["master_id"] = int(ingame_id)
                        udp_log_print(f"{tag} CREATE_NTF group_id={gid}")
                    elif cmd == 32 and not holder["team_code"]:
                        tc_val = None
                        if isinstance(data, dict):
                            t = data.get("1")
                            if isinstance(t, dict):
                                t = t.get("data")
                            if isinstance(t, (str, int)):
                                tc_val = str(t)
                        if tc_val is None:
                            t = decoded.get("1")
                            if isinstance(t, dict):
                                t = t.get("data")
                            if isinstance(t, (str, int)):
                                tc_val = str(t)
                        if tc_val:
                            holder["team_code"] = tc_val
                            holder["team_code_ready"].set()
                            udp_log_print(f"{tag} GETGROUPCODE_NTF team_code={tc_val!r}")
                    if created and not op31_sent and holder["group_id"]:
                        op31_sent = True
                        try:
                            p31 = await send_op31(holder["group_id"], region, key, iv)
                            writer.write(p31)
                            await writer.drain()
                            udp_log_print(f"{tag} GROUP/op31 sent ({len(p31)}B)")
                        except Exception as e:
                            udp_log_print(f"{tag} op31 err: {e}")
                    if cmd == 6:
                        found = set()
                        collect_all_ints(decoded, found)
                        newj = found & slave_set
                        if newj:
                            udp_log_print(f"{tag} JOIN_NTF seen={sorted(newj)}")
                    elif cmd == 8:
                        _dump_leave_packet(tag, decoded, payload)
                        leaver_id, reason_name = _extract_leave_info(decoded)
                        who = f"id={leaver_id}"
                        if leaver_id == ingame_id:
                            who += " (master/self)"
                        elif leaver_id in slave_set:
                            who += " (slave)"
                        udp_log_print(f"{tag} LEAVE_NTF  leaver={who}  reason={reason_name}")
                    elif cmd == 10:
                        udp_log_print(f"{tag} START_NTF")
                    elif cmd == 13:
                        udp_log_print(f"{tag} DISMISS_NTF — group destroyed")
                        holder.setdefault("dismissed_at", time.time())
                    elif cmd == 56:
                        udp_log_print(f"{tag} MIGRATE_GROUP_NTF")
                elif ptype == 0x11 and cmd == 5 and not holder["team_code"] and not holder.get("parallel"):
                    data = decoded.get("5", {}) if isinstance(decoded, dict) else {}
                    tc_val = None
                    if isinstance(data, dict):
                        t = data.get("11")
                        if isinstance(t, dict):
                            t = t.get("data")
                        if isinstance(t, (str, int)) and str(t).isdigit() and len(str(t)) >= 5:
                            tc_val = str(t)
                    if tc_val:
                        holder["team_code"] = tc_val
                        holder["team_code_ready"].set()
                        udp_log_print(f"{tag} RECONNECTION/GROUPINFO team_code={tc_val!r}")
                minfo = _match_info_from_frame(ptype, cmd, decoded)
                if minfo is not None and tag not in match_infos and not _is_old_match(holder, minfo, tag):
                    match_infos[tag] = minfo
                    udp_log_print(f"{tag} MATCH info ({describe(ptype, cmd)}) "
                                  f"server={minfo['2']}")
    finally:
        start_task.cancel()
        cancel_task.cancel()
        try:
            await start_task
        except asyncio.CancelledError:
            pass
        ka_stop.set()
        ka_task.cancel()
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass

async def fetch_full_clan_info(account, clan_id):
    uid = str(account.get("uid") or "").strip()
    password = account.get("pass") or account.get("password")
    if not uid or not password:
        return None

    account_region = (account.get("region") or REGION).upper()

    try:
        open_id, access_token, platform = await get_guest_token(uid, password)
    except Exception:
        return None
    if not open_id or not access_token:
        return None

    platform = int(platform or 4)
    cfg_local = build_region_cfg(account_region)

    try:
        login = await asyncio.to_thread(
            major_login, "[claninfo]", open_id, access_token,
            cfg_local, platform, account_region
        )
    except Exception:
        return None

    jwt = login.get("jwt")
    base_url = login.get("game_url") or cfg_local["server_url"]
    payload = decode_jwt_payload(jwt) if jwt else {}
    region_from_jwt = (payload.get("lock_region") or account_region).upper()

    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": _OB_VERSION,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "X-Region": region_from_jwt,
    }

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    clan_name = None
    try:
        proto_body = await CrEaTe_ProTo({1: int(clan_id)})
        enc = await encrypted_proto(proto_body)
        url = f"{base_url.rstrip('/')}/GetClanInfoByClanID"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=enc, headers=headers, ssl=ssl_context) as r:
                if r.status == 200:
                    resp = await r.read()
                    try:
                        plain = dec_aes(resp)
                    except Exception:
                        plain = resp
                    fields = parse_proto(plain)
                    for fnum in range(1, 15):
                        nm = first_value(fields, fnum, "string")
                        if nm and not nm.isdigit() and 2 <= len(nm) < 60:
                            clan_name = nm
                            break
    except Exception:
        pass

    if clan_name:
        set_clan_name(clan_id, clan_name)

    members = {}
    try:
        body = f_vint(1, int(clan_id))
        enc = enc_aes(body)
        url = f"{base_url.rstrip('/')}/GetClanMembers"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=enc, headers=headers, ssl=ssl_context) as r:
                if r.status != 200:
                    return None
                resp = await r.read()
                try:
                    plaintext = dec_aes(resp)
                except Exception:
                    plaintext = resp

        fields = parse_proto(plaintext)
        for kind, v in fields.get(1, []):
            if kind != "bytes":
                continue
            sub = parse_proto(bytes.fromhex(v))
            info = {"account_id": 0, "name": "Unknown",
                    "weekly_glory": 0, "total_glory": 0}

            for fk, fv in sub.get(1, []):
                if fk == "bytes":
                    inner = parse_proto(bytes.fromhex(fv))
                    acc = first_value(inner, 1, "varint")
                    name = first_value(inner, 3, "string")
                    if acc:
                        info["account_id"] = acc
                    if name:
                        info["name"] = name

            wg = first_value(sub, 10, "varint")
            tg = first_value(sub, 11, "varint")
            if wg is not None:
                info["weekly_glory"] = wg
            if tg is not None:
                info["total_glory"] = tg

            if info["account_id"]:
                members[int(info["account_id"])] = {
                    "name": info["name"],
                    "weekly_glory": info["weekly_glory"],
                    "total_glory": info["total_glory"],
                }
    except Exception:
        pass

    if not members and not clan_name:
        return None

    return {
        "clan_name": clan_name or get_clan_name(clan_id),
        "clan_id": str(clan_id),
        "members": members,
    }


async def capture_glory_snapshot(account, clan_id, label="before"):
    info = await fetch_full_clan_info(account, clan_id)
    if not info:
        return None
    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "clan_id": str(clan_id),
        "clan_name": info.get("clan_name") or get_clan_name(clan_id) or "?",
        "label": label,
        "members": info.get("members", {}),
    }


def compare_glory_snapshots(before, after):
    if not before or not after:
        return None
    bm = before.get("members", {})
    am = after.get("members", {})
    changes = {}
    for acc_id in set(bm.keys()) | set(am.keys()):
        b = bm.get(acc_id, {})
        a = am.get(acc_id, {})
        bw = b.get("weekly_glory", 0) if b else 0
        aw = a.get("weekly_glory", 0) if a else 0
        bt = b.get("total_glory", 0) if b else 0
        at = a.get("total_glory", 0) if a else 0
        changes[acc_id] = {
            "name": a.get("name") or b.get("name") or "Unknown",
            "before_weekly": bw,
            "after_weekly": aw,
            "weekly_diff": aw - bw,
            "before_total": bt,
            "after_total": at,
            "total_diff": at - bt,
            "changed": (aw - bw) != 0 or (at - bt) != 0,
        }
    return changes


def print_glory_comparison(changes, clan_id, before, after):
    if not changes:
        print(f"\n  {YL}!{R} No glory data to compare")
        return

    clan_name = (after or {}).get("clan_name") or (before or {}).get("clan_name") \
                or get_clan_name(clan_id) or "?"
    b_time = before.get("timestamp") if before else "?"
    a_time = after.get("timestamp") if after else "?"

    time_taken = "?"
    if before and after:
        try:
            t0 = datetime.strptime(before["timestamp"], "%Y-%m-%d %H:%M:%S")
            t1 = datetime.strptime(after["timestamp"], "%Y-%m-%d %H:%M:%S")
            secs = (t1 - t0).total_seconds()
            time_taken = f"{int(secs // 60)}m {int(secs % 60)}s"
        except Exception:
            pass

    changed = {k: v for k, v in changes.items() if v["changed"]}
    unchanged = {k: v for k, v in changes.items() if not v["changed"]}

    print(f"\n  {B}═══════════════ GLORY TRACKER REPORT ═══════════════{R}")
    print(f"  {GR}Clan name:{R}    {WH}{clan_name}{R}")
    print(f"  {GR}Clan ID:{R}      {WH}{clan_id}{R}")
    print(f"  {GR}Match start:{R}  {WH}{b_time}{R}")
    print(f"  {GR}Match end:{R}    {WH}{a_time}{R}")
    print(f"  {GR}Time taken:{R}   {CY}{time_taken}{R}")
    print(f"  {GR}─────────────────────────────────────────────────{R}")

    if changed:
        print(f"\n  {GN}▸ Glory changes ({len(changed)}):{R}")
        for acc_id, d in sorted(changed.items(),
                                key=lambda x: x[1]["total_diff"], reverse=True):
            wd = d["weekly_diff"]
            td = d["total_diff"]
            wa = f"{GN}+{wd}{R}" if wd > 0 else (f"{RD}{wd}{R}" if wd < 0 else f"{GR}0{R}")
            ta = f"{GN}+{td}{R}" if td > 0 else (f"{RD}{td}{R}" if td < 0 else f"{GR}0{R}")
            print(f"    {CY}·{R} {WH}{d['name']:<20}{R} "
                  f"weekly {d['before_weekly']:>5}→{d['after_weekly']:>5} ({wa})  "
                  f"total {d['before_total']:>5}→{d['after_total']:>5} ({ta})")
    else:
        print(f"\n  {GR}·{R} No glory changes detected in this match")

    if unchanged:
        print(f"\n  {GR}▸ No change ({len(unchanged)}):{R}")
        for acc_id, d in unchanged.items():
            print(f"    {GR}·{R} {d['name']:<20} "
                  f"weekly {d['after_weekly']:>5}  total {d['after_total']:>5}")

    tw = sum(d["weekly_diff"] for d in changed.values())
    tt = sum(d["total_diff"] for d in changed.values())
    print(f"\n  {GR}─────────────────────────────────────────────────{R}")
    print(f"  {B}Total weekly profit:{R}   {GN}+{tw}{R}")
    print(f"  {B}Total all-time profit:{R} {GN}+{tt}{R}")
    print(f"  {B}Members changed:{R}       {WH}{len(changed)}{R}")
    print(f"  {B}═══════════════════════════════════════════════════{R}")


def save_glory_report(clan_id, before, after, changes):
    history = load_glory_history()
    if "reports" not in history:
        history["reports"] = []
    clan_name = (after or {}).get("clan_name") or (before or {}).get("clan_name") \
                or get_clan_name(clan_id) or "?"
    secs = None
    if before and after:
        try:
            t0 = datetime.strptime(before["timestamp"], "%Y-%m-%d %H:%M:%S")
            t1 = datetime.strptime(after["timestamp"], "%Y-%m-%d %H:%M:%S")
            secs = (t1 - t0).total_seconds()
        except Exception:
            pass
    report = {
        "clan_id": str(clan_id),
        "clan_name": clan_name,
        "before_time": before.get("timestamp") if before else None,
        "after_time": after.get("timestamp") if after else None,
        "time_taken_sec": secs,
        "total_weekly_profit": sum(d["weekly_diff"] for d in changes.values()),
        "total_alltime_profit": sum(d["total_diff"] for d in changes.values()),
        "changes": changes,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    history["reports"].append(report)
    if len(history["reports"]) > 200:
        history["reports"] = history["reports"][-200:]
    save_glory_history(history)
    return report


def load_glory_history():
    return _load_json_dict(GLORY_HISTORY_FILE)


def save_glory_history(history):
    with _file_lock:
        with open(GLORY_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)


async def show_clan_startup_info(clan_id, accounts):
    print(f"\n  {B}═══════════════ CLAN INFO ═══════════════{R}")
    print(f"  {GR}Clan ID:{R}     {WH}{clan_id}{R}")

    if not accounts:
        print(f"  {YL}!{R} No accounts provided")
        print(f"  {B}═════════════════════════════════════════{R}\n")
        return None

    info = None
    tried = 0
    for rec in accounts[:5]:
        tried += 1
        print(f"  {GR}·{R} trying account {rec.get('uid')} ({tried}/{min(5, len(accounts))})...")
        info = await fetch_full_clan_info(rec, clan_id)
        if info:
            break

    if not info:
        print(f"  {RD}✘{R} Could not fetch clan info after {tried} attempt(s)")
        print(f"  {B}═════════════════════════════════════════{R}\n")
        return None

    clan_name = info.get("clan_name") or get_clan_name(clan_id) or "?"
    members = info.get("members", {})
    print(f"  {GR}Clan name:{R}   {WH}{clan_name}{R}")
    print(f"  {GR}Members:{R}     {WH}{len(members)}{R}")
    if members:
        print(f"\n  {B}Initial glory (before match):{R}")
        for aid, m in sorted(members.items(),
                             key=lambda x: x[1]["total_glory"], reverse=True):
            print(f"    {CY}·{R} {WH}{m['name']:<20}{R} "
                  f"weekly {m['weekly_glory']:>5}  total {m['total_glory']:>5}")
    else:
        print(f"  {YL}!{R} No members parsed from response")
    print(f"  {B}═════════════════════════════════════════{R}\n")
    return {
        "clan_name": clan_name,
        "clan_id": str(clan_id),
        "members": members,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "label": "initial",
    }

async def run_one_squad(batch, region_hint=None, clan_id=None, use_duo=False, game_mode="CS"):
    if not batch:
        return
    if region_hint:
        cfg = build_region_cfg(region_hint)
    else:
        cfg = build_region_cfg(batch[0].get("region", REGION))

    glory_before = None
    if clan_id:
        for rec in batch:
            snap = await capture_glory_snapshot(rec, clan_id, "before")
            if snap:
                glory_before = snap
                print(f"\n  {GN}✔{R} Captured glory BEFORE match")
                break

    print(f"\n  {GR}·{R} Logging in {len(batch)} account(s)...\n")
    logged_in = []
    for i, rec in enumerate(batch):
        tag = "[M]" if i == 0 else f"[S{i}]"
        try:
            acct = await login_account(rec, cfg, tag)
            logged_in.append(acct)
            print(f"  {GN}✔{R} {tag} id={acct['ingame_id']} name={acct['name']} "
                  f"region={acct['region']}")
        except Exception as e:
            print(f"  {RD}✘{R} {tag} login failed: {e}")
        await asyncio.sleep(1.5)

    if use_duo and len(logged_in) > 2:
        logged_in = logged_in[:2]
        print(f"\n  {YL}!{R} DUO MODE: trimmed to 2 accounts (1 master + 1 slave)")

    if len(logged_in) < 2:
        print(f"\n  {RD}✘{R} Need at least 2 accounts for squad")
        return

    master = logged_in[0]
    slaves = logged_in[1:]
    slave_ids = [int(s["ingame_id"]) for s in slaves]
    print(f"\n  {GN}✔{R} Master: {master['ingame_id']}")
    for s in slaves:
        print(f"  {GN}✔{R} Slave: {s['ingame_id']}")
    holder = {
        "group_id": None,
        "team_code": None,
        "team_code_ready": asyncio.Event(),
        "slave_joined": set(),
        "master_id": None,
        "cancel_mm": asyncio.Event(),
    }
    match_infos = {}
    slave_stop = asyncio.Event()
    slave_tasks = [asyncio.create_task(slave_loop(s, holder, match_infos, slave_stop)) for s in slaves]
    await asyncio.sleep(2.0)
    master_task = asyncio.create_task(master_loop(master, slave_ids, holder, match_infos, use_duo=use_duo, game_mode=game_mode))
    expected_tags = [a["tag"] for a in logged_in]
    print(f"\n  {GR}·{R} Waiting for MATCH info...")
    deadline = time.time() + 180
    master_matched_at = None

    while time.time() < deadline:
        # Sabhi ko match info mil gaya
        if all(t in match_infos for t in expected_tags):
            break
        # Master ko match milte hi timer start karein (max 6s wait) taaki match expire na ho
        if "[M]" in match_infos:
            if master_matched_at is None:
                master_matched_at = time.time()
            elif time.time() - master_matched_at > 6.0:
                print(f"  {YL}!{R} Launching UDP with available matched players to prevent match expiry")
                break
        da = holder.get("dismissed_at")
        ss_d = holder.get("start_sent_at")
        if (RECONNECT_ON_DISMISS and da is not None and ss_d is not None and "[M]" not in match_infos
                and not holder.get("mm_start_ntf")
                and time.time() - max(da, ss_d) > DISMISS_GRACE):
            print(f"  {YL}!{R} GROUP/DISMISS_NTF -> giving up this squad (next round reconnects)")
            break
        await asyncio.sleep(0.5)

    # Sirf unhi accounts ko UDP me daalein jinko match info mila hai
    matched_accounts = [a for a in logged_in if a["tag"] in match_infos]
    if not matched_accounts or "[M]" not in match_infos:
        missing = [t for t in expected_tags if t not in match_infos]
        print(f"\n  {RD}✘{R} Master did not get match info. Missing: {missing}")
        if game_mode == "CS_RANKED":
            holder["cancel_mm"].set()
            await asyncio.sleep(1.0)       # let the master send CANCEL before its TCP is closed
        slave_stop.set()
        for t in slave_tasks + [master_task]:
            t.cancel()
        await asyncio.gather(*(slave_tasks + [master_task]), return_exceptions=True)
        return

    # Logged in list ko unhi accounts se update karein jo match me hain
    logged_in = matched_accounts
    squad_done = {
        "event": asyncio.Event(),
        "count": 0,
        "total": len(logged_in),
        "started_at": time.time(),
        "done_tags": set(),
        "dead_tags": set(),
        "all_dead_event": asyncio.Event(),
    }
    udp_tasks = []
    for a in logged_in:
        r5 = match_infos[a["tag"]]
        server_ip_port = r5["2"]
        udp_key = r5["3"]
        join_token = r5["4"]
        match_code = r5["42"]
        real_match_id = r5.get("1") or 0
        real_map_id = r5.get("6") or 1
        real_game_mode = r5.get("7") or 15
        real_match_mode = r5.get("8") or 1
        real_sleep_ms = r5.get("5") or 0
        def _u(v):
            return v.get("data") if isinstance(v, dict) else v
        real_match_id = _u(real_match_id) or 0
        real_map_id = _u(real_map_id) or 1
        real_game_mode = _u(real_game_mode) or 15
        real_match_mode = _u(real_match_mode) or 1
        real_sleep_ms = _u(real_sleep_ms) or 0
        print(f"\n  {CY}·{R} {a['tag']} MATCH server={server_ip_port} (Mode: {game_mode})")
        if game_mode == "BR_RANKED":
            prepare_packets, post_packet = await build_br_ranked_match_startup(
                join_token, udp_key, match_code,
                int(a["ingame_id"]), real_match_id,
                server_ip=server_ip_port, region=a["region"],
                client_version=a["cfg"].get("remote_version", _PLAY_VERSION),
                client_version_code="2019118527",
                access_token=a["access_token"],
            )
        elif game_mode == "BR" or real_game_mode == 1:
            prepare_packets, post_packet = await build_br_match_startup(
                join_token, udp_key, match_code,
                int(a["ingame_id"]), real_match_id,
                server_ip=server_ip_port, region=a["region"],
                client_version=a["cfg"].get("remote_version", _PLAY_VERSION),
                client_version_code="2019118527",
                access_token=a["access_token"],
            )
        else:
            prepare_packets, post_packet = await build_join_match_startup(
                join_token, udp_key, match_code,
                int(a["ingame_id"]), real_match_id,
                server_ip=server_ip_port, region=a["region"],
                client_version=a["cfg"].get("remote_version", _PLAY_VERSION),
                client_version_code=("2019118527" if game_mode == "CS_RANKED" else "2019118529"),
                access_token=a["access_token"],
                match_id=real_match_id,
                country=a["region"],
                map_id=real_map_id,
                game_mode=real_game_mode,
                match_mode=(6 if (game_mode == "CS_RANKED" and real_match_mode == 1) else real_match_mode),
            )
        udp_tasks.append(asyncio.create_task(play_game(
            server_ip_port, prepare_packets, post_packet, udp_key, match_code,
            int(a["ingame_id"]), a["region"],
            a["cfg"].get("remote_version", _PLAY_VERSION),
            tag=a["tag"],
            account_jwt=join_token,
            sleep_ms=real_sleep_ms,
            squad_done=squad_done,
            game_mode=game_mode,
        )))
    tcp_tasks = slave_tasks + [master_task]
    print(f"\n  {GR}·{R} Match started — waiting for MATCH_END or timeout...")
    try:
        wait_task = asyncio.create_task(squad_done["event"].wait())
        all_udp = asyncio.gather(*udp_tasks, return_exceptions=True)
        done_set, pending = await asyncio.wait(
            [wait_task, all_udp],
            timeout=SQUAD_TIMEOUT,
            return_when=asyncio.FIRST_COMPLETED,
        )
        if wait_task in done_set and wait_task.done() and not wait_task.cancelled():
            elapsed = time.time() - squad_done["started_at"]
            print(f"\n  {GN}✔{R} All players done — squad finished in {elapsed:.1f}s")
        elif all_udp in done_set:
            print(f"\n  {GN}✔{R} All UDP tasks finished")
        else:
            print(f"\n  {YL}!{R} Squad timeout ({SQUAD_TIMEOUT}s) — forcing close")
        if not wait_task.done():
            wait_task.cancel()
        for task in udp_tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*udp_tasks, return_exceptions=True)
    except Exception as e:
        print(f"\n  {RD}✘{R} Squad run error: {e}")
        traceback.print_exc()
    finally:
        slave_stop.set()
        for t in tcp_tasks:
            t.cancel()
        await asyncio.gather(*tcp_tasks, return_exceptions=True)
        print(f"\n  {GR}·{R} Squad cleaned up")

    if clan_id:
        print(f"\n  {GR}·{R} Waiting 5s for server to update glory...")
        await asyncio.sleep(5.0)
        glory_after = None
        for rec in batch:
            snap = await capture_glory_snapshot(rec, clan_id, "after")
            if snap:
                glory_after = snap
                break
        if glory_before and glory_after:
            changes = compare_glory_snapshots(glory_before, glory_after)
            print_glory_comparison(changes, clan_id, glory_before, glory_after)
            save_glory_report(clan_id, glory_before, glory_after, changes)
        else:
            print(f"  {YL}!{R} Could not capture after-match glory")


# ─────────────────────────────────────────────────────────────────────────
# PARALLEL MATCH SYSTEM  (PARALLELL / MATCH_TO_PLAY / MAX_MATCH)
#   login once -> [ TCP connect -> squad -> join -> START -> match data (UDP FOUND) -> UDP runs in the background
#   (movement, Homer ... exactly like a single match) -> TCP closed -> NEW_MATCH_DELAY -> TCP connect again ] loop
#   One "UDP connection" = one match (all bots of that squad).
# ─────────────────────────────────────────────────────────────────────────
class ParallelCtl:
    def __init__(self):
        self.active = 0           # matches running right now
        self.closed = 0           # matches that ended
        self.total = 0            # matches found/started so far
        self.pending = 0          # START sent (or about to be sent), match data not found yet
        self.monitors = set()

    def finding_done(self):
        return MATCH_TO_PLAY > 0 and (self.total + self.pending) >= MATCH_TO_PLAY

    def slots_full(self):
        return MAX_MATCH > 0 and (self.active + self.pending) >= MAX_MATCH

    def reserve(self):
        """True = go (slot reserved), False = wait (MAX_MATCH), None = MATCH_TO_PLAY reached, nothing more to find."""
        if self.finding_done():
            return None
        if self.slots_full():
            return False
        self.pending += 1
        return True

    def release(self):
        self.pending = max(0, self.pending - 1)

    def found(self):
        self.pending = max(0, self.pending - 1)
        self.active += 1
        self.total += 1
        self.show()
        return self.total

    def match_closed(self):
        self.active = max(0, self.active - 1)
        self.closed += 1
        self.show()

    def show(self):
        mx = f"/{MAX_MATCH}" if MAX_MATCH > 0 else ""
        tp = f"/{MATCH_TO_PLAY}" if MATCH_TO_PLAY > 0 else ""
        print(f"\n  {B}Active UDP {GN}{self.active}{R}{B}{mx}  closed {RD}{self.closed}{R}{B}  "
              f"total {CY}{self.total}{R}{B}{tp}{R}")


def _sfx_tag(tag, n):
    return tag[:-1] + f"#{n}]" if tag.endswith("]") else f"{tag}#{n}"


def _make_start_gate(ctl, holder):
    async def gate():
        while True:
            r = ctl.reserve()
            if r is None:
                holder["gate_closed"] = True
                return False
            if r:
                holder["reserved"] = True
                return True
            await asyncio.sleep(0.5)
    return gate


async def _parallel_login(batch, cfg):
    logged_in = []
    for i, rec in enumerate(batch):
        tag = "[M]" if i == 0 else f"[S{i}]"
        try:
            acct = await login_account(rec, cfg, tag)
            logged_in.append(acct)
            print(f"  {GN}✔{R} {tag} id={acct['ingame_id']} name={acct['name']} region={acct['region']}")
        except Exception as e:
            print(f"  {RD}✘{R} {tag} login failed: {e}")
        await asyncio.sleep(1.5)
    return logged_in


async def _start_udp_tasks(logged_in, match_infos, game_mode, squad_done, number):
    def _u(v):
        return v.get("data") if isinstance(v, dict) else v
    udp_tasks = []
    for a in logged_in:
        r5 = match_infos[a["tag"]]
        server_ip_port = r5["2"]
        udp_key = r5["3"]
        join_token = r5["4"]
        match_code = r5["42"]
        real_match_id = _u(r5.get("1") or 0) or 0
        real_map_id = _u(r5.get("6") or 1) or 1
        real_game_mode = _u(r5.get("7") or 15) or 15
        real_match_mode = _u(r5.get("8") or 1) or 1
        real_sleep_ms = _u(r5.get("5") or 0) or 0
        utag = _sfx_tag(a["tag"], number)
        print(f"\n  {CY}·{R} {utag} MATCH server={server_ip_port} (Mode: {game_mode})")
        ver = a["cfg"].get("remote_version", _PLAY_VERSION)
        if game_mode == "BR_RANKED":
            prepare_packets, post_packet = await build_br_ranked_match_startup(
                join_token, udp_key, match_code, int(a["ingame_id"]), real_match_id,
                server_ip=server_ip_port, region=a["region"], client_version=ver,
                client_version_code="2019118527", access_token=a["access_token"])
        elif game_mode == "BR" or real_game_mode == 1:
            prepare_packets, post_packet = await build_br_match_startup(
                join_token, udp_key, match_code, int(a["ingame_id"]), real_match_id,
                server_ip=server_ip_port, region=a["region"], client_version=ver,
                client_version_code="2019118527", access_token=a["access_token"])
        else:
            prepare_packets, post_packet = await build_join_match_startup(
                join_token, udp_key, match_code, int(a["ingame_id"]), real_match_id,
                server_ip=server_ip_port, region=a["region"], client_version=ver,
                client_version_code=("2019118527" if game_mode == "CS_RANKED" else "2019118529"),
                access_token=a["access_token"], match_id=real_match_id, country=a["region"],
                map_id=real_map_id, game_mode=real_game_mode,
                match_mode=(6 if (game_mode == "CS_RANKED" and real_match_mode == 1) else real_match_mode))
        udp_tasks.append(asyncio.create_task(play_game(
            server_ip_port, prepare_packets, post_packet, udp_key, match_code,
            int(a["ingame_id"]), a["region"], ver, tag=utag, account_jwt=join_token,
            sleep_ms=real_sleep_ms, squad_done=squad_done, game_mode=game_mode)))
    return udp_tasks


async def _watch_match(ctl, number, udp_tasks, squad_done):
    """Background: the match lives until its UDP connections end (MATCH_END / BYEBYE / timeout), then closed +1."""
    try:
        wait_task = asyncio.create_task(squad_done["event"].wait())
        all_udp = asyncio.gather(*udp_tasks, return_exceptions=True)
        done_set, _pending = await asyncio.wait([wait_task, all_udp], timeout=SQUAD_TIMEOUT,
                                                return_when=asyncio.FIRST_COMPLETED)
        if not (wait_task in done_set or all_udp in done_set):
            print(f"\n  {YL}!{R} Match #{number} timeout ({SQUAD_TIMEOUT}s) — forcing close")
        if not wait_task.done():
            wait_task.cancel()
        for t in udp_tasks:
            if not t.done():
                t.cancel()
        await asyncio.gather(*udp_tasks, return_exceptions=True)
    except asyncio.CancelledError:
        for t in udp_tasks:
            t.cancel()
        await asyncio.gather(*udp_tasks, return_exceptions=True)
    except Exception as e:
        print(f"  {RD}✘{R} Match #{number} watcher error: {e}")
    finally:
        print(f"\n  {GR}·{R} Match #{number} ended — UDP closed")
        ctl.match_closed()


async def _close_squad_tcp(slave_stop, tasks):
    slave_stop.set()
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def _parallel_find_one(logged_in, known_matches, ctl, game_mode, use_duo):
    """TCP connect -> squad -> START -> match data -> UDP in the background -> TCP closed. True = match found."""
    master = logged_in[0]
    slaves = logged_in[1:]
    slave_ids = [int(s["ingame_id"]) for s in slaves]
    holder = {
        "group_id": None, "team_code": None, "team_code_ready": asyncio.Event(),
        "slave_joined": set(), "master_id": None, "cancel_mm": asyncio.Event(),
        "known_matches": known_matches, "parallel": True,
    }
    holder["start_gate"] = _make_start_gate(ctl, holder)
    match_infos = {}
    slave_stop = asyncio.Event()
    slave_tasks = [asyncio.create_task(slave_loop(s, holder, match_infos, slave_stop)) for s in slaves]
    await asyncio.sleep(2.0)
    master_task = asyncio.create_task(master_loop(master, slave_ids, holder, match_infos,
                                                  use_duo=use_duo, game_mode=game_mode))
    tcp_tasks = slave_tasks + [master_task]
    expected_tags = [a["tag"] for a in logged_in]
    print(f"\n  {GR}·{R} Waiting for MATCH info...")
    t0 = time.time()
    master_matched_at = None
    retry_reason = None
    while True:
        if all(t in match_infos for t in expected_tags):
            break
        if "[M]" in match_infos:
            if master_matched_at is None:
                master_matched_at = time.time()
            elif time.time() - master_matched_at > 6.0:
                print(f"  {YL}!{R} Launching UDP with available matched players to prevent match expiry")
                break
        if holder.get("gate_closed"):
            break
        da = holder.get("dismissed_at")
        ss_d = holder.get("start_sent_at")
        if (RECONNECT_ON_DISMISS and da is not None and ss_d is not None and "[M]" not in match_infos
                and not holder.get("mm_start_ntf")
                and time.time() - max(da, ss_d) > DISMISS_GRACE):
            retry_reason = "GROUP/DISMISS_NTF (group dismissed)"
            break
        if not holder.get("team_code") and time.time() - t0 > TEAMCODE_TIMEOUT:
            retry_reason = f"no team code from the master in {TEAMCODE_TIMEOUT:.0f}s"
            break
        ss = holder.get("start_sent_at")
        if ss is not None and time.time() - ss > MATCH_FIND_TIMEOUT:
            retry_reason = f"START sent {MATCH_FIND_TIMEOUT:.0f}s ago but no match data"
            break
        if ss is None and time.time() - t0 > SQUAD_READY_TIMEOUT:      # squad never reached START (join problems)
            retry_reason = f"squad did not reach START in {SQUAD_READY_TIMEOUT:.0f}s"
            break
        if master_task.done() and "[M]" not in match_infos:
            retry_reason = "master TCP connection closed"
            break
        await asyncio.sleep(0.5)

    matched = [a for a in logged_in if a["tag"] in match_infos]
    if not matched or "[M]" not in match_infos:
        if holder.get("reserved"):
            ctl.release()
        if holder.get("start_sent_at") is not None and game_mode == "CS_RANKED":
            holder["cancel_mm"].set()
            await asyncio.sleep(1.0)               # let the master send CANCEL before its TCP is closed
        await _close_squad_tcp(slave_stop, tcp_tasks)
        if not holder.get("gate_closed"):
            print(f"\n  {YL}!{R} {retry_reason or 'no match found'} -> TCP closed, reconnecting "
                  f"(new squad + START) in {NEW_MATCH_DELAY:.0f}s")
        return False

    for a in matched:
        known_matches.add(_minfo_key(match_infos[a["tag"]]))
    number = ctl.found()
    squad_done = {
        "event": asyncio.Event(), "count": 0, "total": len(matched), "started_at": time.time(),
        "done_tags": set(), "dead_tags": set(), "all_dead_event": asyncio.Event(),
    }
    udp_tasks = await _start_udp_tasks(matched, match_infos, game_mode, squad_done, number)
    mon = asyncio.create_task(_watch_match(ctl, number, udp_tasks, squad_done))
    ctl.monitors.add(mon)
    mon.add_done_callback(ctl.monitors.discard)
    await _close_squad_tcp(slave_stop, tcp_tasks)           # TCP closed instantly, the UDP keeps running
    print(f"  {GR}·{R} Match #{number} UDP running in background — TCP closed")
    return True


async def parallel_squad_worker(batch, ctl, region_hint, game_mode, use_duo):
    cfg = build_region_cfg(region_hint or batch[0].get("region", REGION))
    print(f"\n  {GR}·{R} Logging in {len(batch)} account(s)...\n")
    logged_in = await _parallel_login(batch, cfg)
    login_at = time.time()
    if use_duo and len(logged_in) > 2:
        logged_in = logged_in[:2]
    if len(logged_in) < 2:
        print(f"\n  {RD}✘{R} Need at least 2 accounts for squad")
        return
    known_matches = set()
    while not ctl.finding_done():
        while ctl.slots_full() and not ctl.finding_done():      # MAX_MATCH running -> wait until one ends
            await asyncio.sleep(0.5)
        if ctl.finding_done():
            break
        if time.time() - login_at > PARALLEL_RELOGIN_SEC:
            fresh = await _parallel_login(batch, cfg)
            if len(fresh) >= 2:
                logged_in = fresh[:2] if use_duo else fresh
                login_at = time.time()
        try:
            await _parallel_find_one(logged_in, known_matches, ctl, game_mode, use_duo)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"  {RD}✘{R} squad error: {e}")
            traceback.print_exc()
        await asyncio.sleep(NEW_MATCH_DELAY)                    # TCP is closed -> wait, then connect again


async def run_parallel_game(accounts, region_hint=None, clan_id=None, use_duo=False, game_mode="CS"):
    try:
        with _open_log(UDP_LOG_FILE, "w") as f:
            f.write(f"# UDP log - run at {datetime.now().isoformat()}\n")
    except Exception:
        pass
    try:
        with _open_log(PACKET_CAPTURE_FILE, "a") as f:
            f.write(json.dumps({
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                "event": "run_start", "cmds": sorted(CAPTURE_CMDS), "chase_enemies": CHASE_ENEMIES,
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass
    if not accounts:
        print(f"\n  {RD}✘{R} No accounts provided")
        return
    if clan_id:
        await show_clan_startup_info(clan_id, accounts)
    glory_before = None
    if clan_id:
        for rec in accounts:
            snap = await capture_glory_snapshot(rec, clan_id, "before")
            if snap:
                glory_before = snap
                print(f"\n  {GN}✔{R} Captured glory BEFORE the run")
                break
    batch_size = 2 if use_duo else SQUAD_PLAYERS
    batches = [accounts[i:i + batch_size] for i in range(0, len(accounts), batch_size)]
    ctl = ParallelCtl()
    print(f"\n  {B}PARALLEL MATCH{R}  squads={len(batches)}  MATCH_TO_PLAY={MATCH_TO_PLAY or 'unlimited'}  "
          f"MAX_MATCH={MAX_MATCH or 'unlimited'}  NEW_MATCH_DELAY={NEW_MATCH_DELAY}s  mode={game_mode}")
    ctl.show()
    workers = [asyncio.create_task(parallel_squad_worker(b, ctl, region_hint, game_mode, use_duo))
               for b in batches]
    try:
        await asyncio.gather(*workers, return_exceptions=True)
        while ctl.monitors:                                    # let every running match play until it ends
            await asyncio.gather(*list(ctl.monitors), return_exceptions=True)
    except asyncio.CancelledError:
        for w in workers:
            w.cancel()
        for m in list(ctl.monitors):
            m.cancel()
        await asyncio.gather(*workers, *list(ctl.monitors), return_exceptions=True)
        raise
    print(f"\n  {GN}✔{R} Finished — {ctl.total} match(es) played, 0 active UDP left")
    ctl.show()
    if clan_id and glory_before:
        print(f"\n  {GR}·{R} Waiting 5s for server to update glory...")
        await asyncio.sleep(5.0)
        glory_after = None
        for rec in accounts:
            snap = await capture_glory_snapshot(rec, clan_id, "after")
            if snap:
                glory_after = snap
                break
        if glory_after:
            changes = compare_glory_snapshots(glory_before, glory_after)
            print_glory_comparison(changes, clan_id, glory_before, glory_after)
            save_glory_report(clan_id, glory_before, glory_after, changes)
    if PARALLEL_EXIT_WHEN_DONE and MATCH_TO_PLAY > 0 and ctl.total >= MATCH_TO_PLAY:
        sys.exit(0)


async def run_squad_game(accounts, region_hint=None, clan_id=None, use_duo=False, game_mode="CS"):
    try:
        with _open_log(UDP_LOG_FILE, "w") as f:
            f.write(f"# UDP log - run at {datetime.now().isoformat()}\n")
    except Exception:
        pass
    try:
        with _open_log(PACKET_CAPTURE_FILE, "a") as f:
            f.write(json.dumps({
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                "event": "run_start",
                "cmds": sorted(CAPTURE_CMDS),
                "chase_enemies": CHASE_ENEMIES,
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass
    if not accounts:
        print(f"\n  {RD}✘{R} No accounts provided")
        return

    if clan_id:
        await show_clan_startup_info(clan_id, accounts)

    total = len(accounts)
    batch_size = 2 if use_duo else SQUAD_PLAYERS
    mode_str = "DUO" if use_duo else "SQUAD"
    batches = [accounts[i:i + batch_size] for i in range(0, total, batch_size)]
    print(f"\n  {GR}·{R} Total accounts: {total} → {len(batches)} {mode_str}(s) of ≤{batch_size} (PARALLEL)")

    async def run_batch(idx, batch):
        print(f"\n  {B}=== {mode_str} {idx}/{len(batches)} ({len(batch)} account(s)) ==={R}")
        try:
            await run_one_squad(batch, region_hint=region_hint,
                                clan_id=clan_id, use_duo=use_duo, game_mode=game_mode)
        except Exception as e:
            print(f"  {RD}✘{R} {mode_str} {idx} error: {e}")
            traceback.print_exc()

    results = await asyncio.gather(
        *[run_batch(i, b) for i, b in enumerate(batches, 1)],
        return_exceptions=True,
    )
    for i, r in enumerate(results, 1):
        if isinstance(r, Exception):
            print(f"  {RD}✘{R} {mode_str} {i} raised: {r}")
    print(f"\n  {GN}✔{R} All {len(batches)} {mode_str}(s) completed")


async def run_squad_game_loop(accounts, region_hint=None, clan_id=None, loop_count=0, game_mode="CS"):
    if PARALLELL:                                   # MATCH_TO_PLAY / MAX_MATCH decide how long it runs
        await run_parallel_game(accounts, region_hint=region_hint, clan_id=clan_id,
                                use_duo=False, game_mode=game_mode)
        return
    round_no = 0
    while True:
        round_no += 1
        print(f"\n  {B}═══════════════ ROUND {round_no} ═══════════════{R}")
        print(f"  {CY}·{R} Mode: {MG}SQUAD{R} (1 master + 3 slaves)")
        try:
            await run_squad_game(accounts, region_hint=region_hint,
                                 clan_id=clan_id, use_duo=False, game_mode=game_mode)
        except Exception as e:
            print(f"  {RD}✘{R} Round {round_no} error: {e}")
            traceback.print_exc()
        if loop_count > 0 and round_no >= loop_count:
            break
        print(f"\n  {GR}·{R} Waiting 0s before next round...")
        await asyncio.sleep(0)

async def start_game_for_clan():
    clan_id = select_clan_menu()
    if clan_id is None:
        print(f"  {GR}·{R} Cancelled")
        return

    tracker = load_clan_tracker()
    clans = tracker.get("clans", {})
    clan_data = clans.get(str(clan_id), {})
    uids = clan_data.get("accounts", [])

    if not uids:
        print(f"  {RD}✘{R} No accounts in clan {clan_id}")
        return

    accounts = load_accounts()
    clan_accounts = [a for a in accounts if str(a.get("uid")) in [str(u) for u in uids]]

    if len(clan_accounts) < 2:
        print(f"  {YL}!{R} Need at least 2 accounts for squad (found {len(clan_accounts)})")
        return

    print(f"\n  {GR}·{R} Clan {WH}{clan_id}{R} has {len(clan_accounts)} account(s)")
    print(f"  {CY}?{R} {B}Continuous rounds?{R} "
          f"{D}(0=infinite, 1=one round){R}: ", end="")
    try:
        rounds = int(input().strip() or "1")
    except (ValueError, EOFError, KeyboardInterrupt):
        rounds = 1

    mode_chosen = ask_game_mode_menu()
    print(f"\n  {GN}✔{R} Starting {mode_chosen} game with {len(clan_accounts)} account(s)...")
    await run_squad_game_loop(clan_accounts, clan_id=clan_id, loop_count=rounds, game_mode=mode_chosen)

def delete_clan_accounts():
    clan_id = select_clan_menu()
    if clan_id is None:
        print(f"  {GR}·{R} Cancelled")
        return

    tracker = load_clan_tracker()
    clans = tracker.get("clans", {})
    clan_data = clans.get(str(clan_id), {})
    count = len(clan_data.get("accounts", []))

    print(f"\n  {YL}!{R} Delete {count} account(s) from local tracker "
          f"for clan {clan_id}? [y/N]: ", end="")
    try:
        confirm = input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        return
    if confirm not in ("y", "yes"):
        print(f"  {GR}·{R} Cancelled")
        return

    deleted = delete_accounts_for_clan(clan_id)
    print(f"\n  {GN}✔{R} Deleted {deleted} account(s) from tracker for clan {clan_id}")

def list_all_clans():
    tracker = load_clan_tracker()
    clans = tracker.get("clans", {})
    if not clans:
        print(f"\n  {GR}·{R} No clans tracked yet.")
        return
    print(f"\n  {B}All Tracked Clans:{R}")
    print(f"  {GR}─────────────────────────────────────────────────{R}")
    for clan_id, data in clans.items():
        accounts = data.get("accounts", [])
        created = data.get("created_at", "?")
        print(f"  {CY}Clan {WH}{clan_id}{R}")
        print(f"    {D}Accounts:{R} {len(accounts)}  {D}Created:{R} {created}")
        for uid in accounts[:5]:
            acc_info = tracker.get("accounts", {}).get(uid, {})
            name = acc_info.get("name", "?")
            print(f"      {GR}·{R} {uid} ({name})")
        if len(accounts) > 5:
            print(f"      {GR}... and {len(accounts) - 5} more{R}")
    print(f"  {GR}─────────────────────────────────────────────────{R}")


# ======================================================================
#  SELECT NEWBIE ROLE  (GiveAccountNewbieRoles + SelectPresetLoadout)
# ======================================================================
NEWBIE_ROLE_ID = 102000007
NEWBIE_CONCURRENCY = 5
_VER_REGION_KEYS = {"region", "lang", "country_code", "server_url", "client_url"}


def _newbie_headers(jwt, region, release_version):
    return {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-Ga-Sv": str(int(time.time())),
        "Authorization": f"Bearer {jwt}",
        "X-Ga": "v1 1",
        "ReleaseVersion": release_version,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Connection": "Keep-Alive",
        "X-Region": region,
    }


async def _newbie_post(base_url, endpoint, jwt, region, release_version, fields):
    proto = await CrEaTe_ProTo(fields)
    payload = await encrypted_proto(proto)
    url = f"{base_url.rstrip('/')}/{endpoint}"
    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(
            url, data=payload,
            headers=_newbie_headers(jwt, region, release_version),
            ssl=False,
        ) as resp:
            raw = await resp.read()
            if resp.status != 200:
                body = raw.decode("utf-8", "replace").strip().replace("\n", " ")[:300]
                print(f"    {endpoint} HTTP {resp.status}: {body or '(empty body)'}")
            return resp.status


def _newbie_preset_fields():
    return {
        2: {
            1: NEWBIE_ROLE_ID,
            2: bytes.fromhex("00010203"),
            3: bytes.fromhex("c205822bc6258a20"),
            4: bytes.fromhex("00000000"),
        },
        6: {
            1: {
                1: 1,
                2: NEWBIE_ROLE_ID,
                3: [
                    {2: 706},
                    {1: 1, 2: 5506},
                    {1: 2, 2: 4806},
                    {1: 3, 2: 4106},
                ],
                6: "PRESET 1",
            }
        },
        11: 1,
    }


async def apply_newbie_role_for_account(account, ver_cfg, index, total):
    """Login once for this account and apply the newbie role.
    ver_cfg = OB/version config fetched ONE time for the whole batch."""
    uid = str(account.get("uid") or "").strip()
    password = account.get("pass") or account.get("password")
    tag = f"{index}/{total}"
    short = uid[-4:] if len(uid) >= 4 else uid
    if not uid or not password:
        return False, "missing uid/password"

    region = (account.get("region") or REGION).upper()

    try:
        open_id, access_token, platform = await GeNeRaTeAccEss(uid, password)
    except Exception as e:
        return False, f"token grant failed: {e}"
    if not open_id or not access_token:
        return False, "failed to get token"

    cfg = build_region_cfg(region)
    cfg.update(ver_cfg)   # reuse OB version fetched once

    try:
        login = await asyncio.to_thread(
            major_login, f"[newbie:{short}]", open_id, access_token,
            cfg, int(platform or 4), region
        )
    except Exception as e:
        return False, f"MajorLogin failed: {e}"

    jwt = login.get("jwt")
    base_url = login.get("game_url") or cfg["server_url"]
    payload = decode_jwt_payload(jwt) if jwt else {}
    region_use = (payload.get("lock_region") or region).upper()
    rel = cfg.get("latest_release_version", _OB_VERSION)

    try:
        give_status = await _newbie_post(
            base_url, "GiveAccountNewbieRoles", jwt, region_use, rel, {1: 3}
        )
        await asyncio.sleep(0.5)
        sel_status = await _newbie_post(
            base_url, "SelectPresetLoadout", jwt, region_use, rel, _newbie_preset_fields()
        )
    except Exception as e:
        return False, f"role request failed: {e}"

    give_ok = give_status == 200
    sel_ok = sel_status == 200
    if give_ok and sel_ok:
        return True, "newbie role assigned"
    if give_ok or sel_ok:
        return True, f"partial (give={give_status} select={sel_status})"
    return False, f"give={give_status} select={sel_status}"


async def select_newbie_role_interactive():
    accounts = load_accounts()
    total_acc = len(accounts)
    if total_acc == 0:
        print(f"\n  {RD}✘{R} No accounts found. Generate accounts first.")
        return

    print(f"\n  {CY}?{R} {B}How many accounts to select newbie role for?{R} "
          f"{D}(0 = all, total {total_acc}){R}: ", end="")
    try:
        raw = input().strip()
        count = int(raw) if raw else 0
    except (ValueError, EOFError, KeyboardInterrupt):
        print(f"  {RD}✘{R} Invalid number")
        return
    if count < 0:
        print(f"  {RD}✘{R} Invalid number")
        return
    if count == 0 or count > total_acc:
        count = total_acc
    selected = accounts[:count]

    # ---- OB version: fetched ONE time for the whole batch ----
    fetch_region = (selected[0].get("region") or REGION).upper()
    print(f"\n  {GR}·{R} Fetching OB config once ({fetch_region})...")
    ver_cfg = {
        k: v for k, v in HARDCODED_CONFIG.items()
        if k not in _VER_REGION_KEYS and v
    }
    try:
        pv = await asyncio.to_thread(get_play_store_version)
        fresh = await asyncio.to_thread(
            fetch_ver_config, pv, fetch_region, REGION_LANG.get(fetch_region, "en")
        )
        for k, v in fresh.items():
            if v and k not in _VER_REGION_KEYS:
                ver_cfg[k] = v
        print(f"  {GN}✔{R} OB={CY}{ver_cfg.get('latest_release_version')}{R} "
              f"remote={CY}{ver_cfg.get('remote_version')}{R}")
    except Exception as e:
        warn("main", f"Using hardcoded OB config: {e}")

    print(f"\n  {GN}✔{R} Selecting newbie role for {WH}{len(selected)}{R} account(s)...\n")

    sem = asyncio.Semaphore(NEWBIE_CONCURRENCY)
    total = len(selected)

    async def _worker(i, acc):
        async with sem:
            try:
                success, msg = await apply_newbie_role_for_account(acc, ver_cfg, i, total)
            except Exception as e:
                success, msg = False, str(e)
            mark = f"{GN}✔{R}" if success else f"{RD}✘{R}"
            name = acc.get("name") or acc.get("uid")
            print(f"  {mark} [{i}/{total}] {WH}{name}{R} {GR}·{R} {msg}", flush=True)
            return success

    results = await asyncio.gather(*[_worker(i, a) for i, a in enumerate(selected, 1)])
    done = sum(1 for r in results if r)
    print(f"\n  {GN}✔{R} Done: {done}/{total} succeeded, {total - done} failed")


def banner():
    print()
    print(f"{RD}{B}╔══════════════════════════════════════════════════════════╗{R}")
    print(f"{RD}{B}║{R}  {WH}{B} SQUAD + CLAN MANAGER{R}                          {RD}{B}║{R}")
    print(f"{RD}{B}╚══════════════════════════════════════════════════════════╝{R}")
    print()


def main_menu():
    while True:
        banner()
        accounts = load_accounts()
        tracker = load_clan_tracker()
        clans = tracker.get("clans", {})
        total_accounts = len(accounts)
        accounts_in_clans = len(tracker.get("accounts", {}))
        available = total_accounts - accounts_in_clans
        print(f"  {GR}─────────────────────────────────────────────────────────{R}")
        print(f"  {D}Total accounts:{R}     {WH}{total_accounts}{R}")
        print(f"  {D}In clans:{R}           {WH}{accounts_in_clans}{R}")
        print(f"  {D}Available:{R}          {WH}{available}{R}")
        print(f"  {D}Tracked clans:{R}      {WH}{len(clans)}{R}")
        print(f"  {D}Chase enemies:{R}      "
              f"{GN+'ON' if CHASE_ENEMIES else RD+'OFF'}{R}  "
              f"{GR}(stop_dist={CHASE_STOP_DIST} max_age={CHASE_MAX_AGE}s){R}")
        print(f"  {GR}─────────────────────────────────────────────────────────{R}")
        print(f"  {GN}1.{R} Generate new accounts")
        print(f"  {GN}8.{R} Select Newbie Role")
        print(f"  {GN}2.{R} Join accounts to a clan")
        print(f"  {GN}3.{R} Start game for a clan")
        print(f"  {GN}4.{R} List all clans")
        print(f"  {GN}5.{R} Delete accounts from a clan (local)")
        print(f"  {GN}6.{R} Start game (all accounts, no clan)")
        print(f"  {GN}7.{R} Quit accounts from a clan (in-game)")
        print(f"  {GN}0.{R} Exit")
        print()
        try:
            choice = input(f"  {CY}›{R} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if choice == "0":
            break
        elif choice == "1":
            try:
                generate_accounts_interactive()
            except Exception as e:
                print(f"  {RD}✘{R} Generation error: {e}")
                traceback.print_exc()
        elif choice == "2":
            try:
                asyncio.run(join_clan_interactive())
            except Exception as e:
                print(f"  {RD}✘{R} Join clan error: {e}")
                traceback.print_exc()
        elif choice == "3":
            try:
                asyncio.run(start_game_for_clan())
            except Exception as e:
                print(f"  {RD}✘{R} Start game error: {e}")
                traceback.print_exc()
        elif choice == "4":
            list_all_clans()
        elif choice == "5":
            delete_clan_accounts()
        elif choice == "6":
            accounts = load_accounts()
            if len(accounts) < 2:
                print(f"\n  {RD}✘{R} Need at least 2 accounts")
            else:
                mode_chosen = ask_game_mode_menu()
                print(f"\n  {CY}?{R} {B}Continuous rounds?{R} "
                      f"{D}(0=infinite, 1=one round){R}: ", end="")
                try:
                    rounds = int(input().strip() or "1")
                except (ValueError, EOFError, KeyboardInterrupt):
                    rounds = 1
                try:
                    asyncio.run(run_squad_game_loop(accounts, loop_count=rounds, game_mode=mode_chosen))
                except Exception as e:
                    print(f"  {RD}✘{R} Game error: {e}")
                    traceback.print_exc()
        elif choice == "7":
            try:
                asyncio.run(leave_clan_interactive())
            except Exception as e:
                print(f"  {RD}✘{R} Quit clan error: {e}")
                traceback.print_exc()
        elif choice == "8":
            try:
                asyncio.run(select_newbie_role_interactive())
            except Exception as e:
                print(f"  {RD}✘{R} Newbie role error: {e}")
                traceback.print_exc()
        else:
            print(f"  {YL}!{R} Invalid choice")
        print()
        try:
            input(f"  {GR}Press Enter to continue...{R}")
        except (EOFError, KeyboardInterrupt):
            break

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print(f"\n  {YL}interrupted{R}")