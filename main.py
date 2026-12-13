# main.py — Single-file Free Fire Guest Account Generator (Owner: Alone)
# Deploy: uvicorn main:app --host 0.0.0.0 --port $PORT
# Railway: add Volume mounted at /data, set DATA_DIR=/data

import asyncio, aiohttp, hashlib, hmac, json, time, random, string, os, re, uuid
import urllib.parse, urllib.request, logging
from datetime import datetime
from typing import Optional

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from pydantic import BaseModel
import aiosqlite

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("ffgen")

# ============================================================
# CONFIG
# ============================================================
OWNER        = "Alone"
CREDIT       = f"{OWNER}   TG:@Alone"
ALONE_PREFIX = "Alone"
BIO_TEXT     = f"[B][C]{OWNER} | TG: @Alone"

DATA_DIR      = os.getenv("DATA_DIR", "./data")
DB_PATH       = os.path.join(DATA_DIR, "app.db")
ACCOUNTS_FILE = os.path.join(DATA_DIR, "accounts.json")
os.makedirs(DATA_DIR, exist_ok=True)

# Optional proxy: "http://user:pass@ip:port" or None
PROXY_URL = None

# ============================================================
# KAWSAR CORE (from bot.py)
# ============================================================
APP_ID        = 100067
CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
PASSWORD_BASE = "ALONE"
PASSWORD_SUFFIX_LEN = 5

def random_password() -> str:
    suffix = ''.join(random.choices(string.ascii_uppercase, k=PASSWORD_SUFFIX_LEN))
    return f"{PASSWORD_BASE}_{suffix}"

REGISTER_URL = "https://ffmconnect.ppmainecoonghj.com/api/v2/oauth/guest:register"
TOKEN_URL    = "https://ffmconnect.ppmainecoonghj.com/api/v2/oauth/guest/token:grant"

UNITY_VERSION = "2018.4.12f1"
UA_UNITY      = f"UnityPlayer/{UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"

LOGIN_HOST = RELEASE_VERSION = GAME_VERSION = REMOTE_VERSION = None
FIELD_106_VALUE = FIELD_107_VALUE = None

AES_KEY = bytes([89,103,38,116,99,37,68,69,117,104,54,37,90,99,94,56])
AES_IV  = bytes([54,111,121,90,68,114,50,50,69,51,121,99,104,106,77,37])
XK = [0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,
      0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30]

GGRE_BLOB = bytes.fromhex(
    "47475245010101007702000081541dbe3507be3bc3b46ea928afa299cc1843e2a481a9c6"
    "943bf72c9be9539711b951e2df92db8f9b04625f716e31680a01369d41ede9b4b35bae9fadef08e1f15f02d9140f5d5bfedfd62321ff68d6822b8b58c44891e33319ce87a197636ef0ccb5a1e1b9170d0c4e7313ca8135aab0bf390437bad20b6e98fbe07498aac638efb5e74cf1212f1fdc6ecedca1cb0043b0e46d16a60c5ef0a8a47df52a3055ff3bf1c8a4dcc397aad15193ab4e63b77d3d8d25ed81088c727bc1f45dc3e9e2ba3b34d61f6390f2b75b466b8396343f6f1bb24f0c9df6da203d7d2aa5c0dd28bbfdd59abc4916e5c78945ac5046c0d6869aa2f9f38f357ab2650f74e02cfdc467a443e8916a7b735f54a1637fdddb2ea7dcca5715e6d64dd31fdef8eaa0ecabbfc35222e33f7a26dc81a45017f6d25ef9b0cfcbc379489ee5b7b466187475316acd04877bab937739521ea1c313ed995a89d7b671854ea0865559d8dd8a96d4135c6e11317cff73dbd2e4d01a519f716adb7fb2a62263e857ce0c0a568afdae3fcd4784d3c7c5a305250a42bdca309510b185ef2c84ff27049d88554f8e59e99143ea4116aba07293e3d7606c81e302685697ce85e82ff3006f472b0ebdb262c1c3a6b792246845e1a0f0108025b52be73cc9a76365fa7b0ac1d6e573ecf26093b745733caa4b54711f3e66faeecfc237c66abd66dd56d22b71d8beef0c80895c121ff0ab03e3896a0462fbf8064bfb13c09edd0d2fa2f318881c67ecb80ae8d8a53516433a837aa49818917ff5a09c4da001b938392f71cd565b8963dc35d43e57c640fd42345c52ee36b19d38065dd3f684b9840f8cafe6ceb1ac26fa39d9a891d19c2342eb3c356aa03154bc82fb8607f684d6214da13ad342165dce5c9e80ca752d9b0f530b1d9316b532d66400a2432f0d848606d7d7f876b2f86fa7"
)

VERSION_API = "https://version.ggwhitehawk.com/live/ver.php"
VERSION_API_HEADERS = {
    "User-Agent": UA_UNITY, "Accept": "*/*",
    "Content-Type": "application/x-www-form-urlencoded",
    "X-Unity-Version": UNITY_VERSION,
}

def KaWsaR_live_fetch(region, lang):
    params = {
        "version":"1.132.11","lang":lang,"device":"android","channel":"android",
        "appstore":"googleplay","region":region,"release_version":"OB55",
        "whitelist_version":"1.8.0","whitelist_sp_version":"1.0.0",
        "device_name":"realme RMX3630","device_CPU":"ARM64 FP ASIMD AES",
        "device_GPU":"Adreno (TM) 610","device_mem":"7723",
    }
    url = VERSION_API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=VERSION_API_HEADERS, method="GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        if resp.status != 200: raise RuntimeError(f"version API HTTP {resp.status}")
        cfg = json.loads(resp.read().decode("utf-8", "replace"))
    for k in ("server_url","latest_release_version","remote_version","vercfg_sign",
              "abhotupdate_cdn_url","backup_cdn_url"):
        if not cfg.get(k): raise RuntimeError(f"version API missing: {k}")
    md5  = "ac2c27398b1d5d95a4b6b6e04fa94066"
    host = cfg["server_url"].rstrip("/").split("://",1)[-1].split("/",1)[0]
    return {
        "LOGIN_HOST": host,
        "RELEASE_VERSION": cfg["latest_release_version"],
        "GAME_VERSION": cfg["remote_version"],
        "REMOTE_VERSION": cfg["remote_version"],
        "FIELD_106_VALUE": f"{cfg['backup_cdn_url']}|{cfg['abhotupdate_cdn_url']}|{md5}",
        "FIELD_107_VALUE": cfg["vercfg_sign"],
    }

def KaWsaR_apply_live_config(region, lang):
    global LOGIN_HOST, RELEASE_VERSION, GAME_VERSION, REMOTE_VERSION
    global FIELD_106_VALUE, FIELD_107_VALUE
    live = KaWsaR_live_fetch(region, lang)
    LOGIN_HOST      = live["LOGIN_HOST"]
    RELEASE_VERSION = live["RELEASE_VERSION"]
    GAME_VERSION    = live["GAME_VERSION"]
    REMOTE_VERSION  = live["REMOTE_VERSION"]
    FIELD_106_VALUE = live["FIELD_106_VALUE"]
    FIELD_107_VALUE = live["FIELD_107_VALUE"]

DATADOME_CID = "FWTNdJThVpQebS2UwFDDVuTDUrooDRONkwc3RotkozZEl36Ud9amFYFASlPQMF~5P0rgDg1HOU~kVRzCxF6SzKLxq~n1woK49aR5JKDK6WeO1sPcQ1W41MJLWf0MurjT"
DATADOME_DDK = "AE3F04AD3F0D3A462481A337485081"
DATADOME_URL = "https://api-sdk.datadome.co/sdk/"

DATADOME_UA_POOL = [
    "GarenaMSDK/4.0.44(25028RN03A ;Android 15;ar;EG;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.42(RMX3710 ;Android 15;en;BD;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(SM-A546E ;Android 14;en;ID;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(23028RNCAG ;Android 14;en;ID;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(CPH2449 ;Android 14;en;ID;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(Pixel 6 ;Android 13;en;US;app 2.132.1 2019118525;)",
]
DATADOME_SCREENS = [("1640","720","320"),("1920","1080","480"),
                    ("2400","1080","440"),("1600","720","320"),("2340","1080","420")]

USER_AGENTS = [
    "GarenaMSDK/4.0.44(RMX3710 ;Android 15;en;BD;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.44(RMX3085 ;Android 13;en;ID;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.44(RMX3761 ;Android 14;en;PH;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.44(RMX3630 ;Android 14;en;MY;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.44(SM-A546E ;Android 14;en;ID;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.44(SM-A235F ;Android 13;en;BD;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.44(CPH2449 ;Android 14;en;ID;app 1.132.1 2019121229;)",
    "GarenaMSDK/4.0.42(RMX3710 ;Android 15;en;BD;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(SM-A546E ;Android 14;en;ID;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(SM-A235F ;Android 13;en;BD;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(Pixel 6 ;Android 13;en;US;app 2.132.1 2019118525;)",
]

SUP = {'0':'⁰','1':'¹','2':'²','3':'³','4':'⁴','5':'⁵','6':'⁶','7':'⁷','8':'⁸','9':'⁹'}
DESIGN_SYMBOLS = [
    "メ","彡","么","々","ツ","乂","〘","〙","『","』","〖","〗","【","】",
    "♛","☾","★","✦","⚡","꧁","꧂","༺","༻","亗","〆","☬","⸸","𓆩𓆪","『亗』","〘乂〙","『〆』","『✦』",
]
NICK_MAX = 12

REGION_LANG = {
    "IND":"hi","BR":"pt","US":"en","ID":"id","TH":"th",
    "VN":"vi","ME":"ar","SG":"ms","PK":"ur","BD":"bn",
    "EUROPE":"fr","RU":"ru","NA":"na","SAC":"es","TW":"zh",
    "MENA":"ar","EU":"en"
}

_IP_SUBNETS_BD = [
    (103,1,0,0,103,1,255,255),(103,4,112,0,103,4,127,255),
    (103,49,8,0,103,49,15,255),(103,252,84,0,103,252,87,255),
    (182,160,0,0,182,160,15,255),(103,87,40,0,103,87,47,255),
]
_IP_SUBNETS_OTHER = [
    (103,77,226,0,103,77,227,255),(103,134,160,0,103,134,167,255),
    (116,206,0,0,116,206,31,255),(27,145,0,0,27,145,127,255),
]

def KaWsaR_random_ip(region="BD"):
    region = region.upper()
    lst = _IP_SUBNETS_BD if region in ("IND","BD","ME") else _IP_SUBNETS_OTHER
    a1,b1,c1,d1,a2,b2,c2,d2 = random.choice(lst)
    a = random.randint(a1,a2)
    b = random.randint(b1,b2) if b1 != b2 else b1
    c = random.randint(c1,c2) if c1 != c2 else c1
    d = random.randint(d1,d2) if d1 != d2 else d1
    return f"{a}.{b}.{c}.{d}"

BATCH_SIZE = 5
CYCLE_SLEEP = 2.0
DD_CONCURRENCY = 5
REG_CONCURRENCY = 5
MR_CONCURRENCY = 10
CNC_CONCURRENCY = 10
ML_CONCURRENCY = 10
GD_CONCURRENCY = 10
MAX_ATTEMPTS = 2
REQUEST_TIMEOUT = 25.0
DD_TIMEOUT = 12.0

def KaWsaR_gen_device_id():
    return "02-" + str(uuid.uuid4())

def KaWsaR_v(n):
    o=[]
    while True:
        b=n&0x7F; n>>=7
        if n: b|=0x80
        o.append(b)
        if not n: break
    return bytes(o)

def KaWsaR_f(fn, v):
    if isinstance(v, bool):  return KaWsaR_v((fn<<3)|0)+KaWsaR_v(int(v))
    if isinstance(v, int):   return KaWsaR_v((fn<<3)|0)+KaWsaR_v(v)
    if isinstance(v, bytes): return KaWsaR_v((fn<<3)|2)+KaWsaR_v(len(v))+v
    if isinstance(v, str):
        b=v.encode(); return KaWsaR_v((fn<<3)|2)+KaWsaR_v(len(b))+b
    if isinstance(v, dict):
        n=KaWsaR_assemble(v); return KaWsaR_v((fn<<3)|2)+KaWsaR_v(len(n))+n
    raise TypeError(type(v))

def KaWsaR_assemble(fields):
    return b''.join(KaWsaR_f(int(k), v) for k, v in fields.items())

def KaWsaR_aes_enc(p):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(p, 16))

def KaWsaR_field14(oid):
    return bytes([ord(oid[i]) ^ XK[i] for i in range(32)])

def KaWsaR_rd(data, p):
    r=0;s=0
    while p<len(data):
        b=data[p]; p+=1; r|=(b&0x7F)<<s
        if not (b&0x80): break
        s+=7
    return r, p

def KaWsaR_try(raw):
    if not raw: return None
    out={};p=0;seen=0
    try:
        while p<len(raw):
            tag,p=KaWsaR_rd(raw,p)
            if tag==0: return None
            fn,wt=tag>>3, tag&7
            if fn==0 or fn>536870911: return None
            if wt==0:
                v,p=KaWsaR_rd(raw,p); out[fn]=v
            elif wt==2:
                ln,p=KaWsaR_rd(raw,p)
                if p+ln>len(raw): return None
                val=raw[p:p+ln]; p+=ln
                n=KaWsaR_try(val)
                if n and len(n)>=1: out[fn]=n
                else:
                    try: out[fn]=val.decode('utf-8')
                    except: out[fn]=val.hex()
            elif wt==1:
                if p+8>len(raw): return None
                out[fn]=raw[p:p+8].hex(); p+=8
            elif wt==5:
                if p+4>len(raw): return None
                out[fn]=raw[p:p+4].hex(); p+=4
            else: return None
            seen+=1
        return out if seen else None
    except Exception:
        return None

def KaWsaR_decode_response(resp, min_fields=1):
    if not resp: return {}, "empty"
    d=KaWsaR_try(resp)
    if d and len(d)>=min_fields: return d,"plaintext"
    if len(resp)>64:
        d=KaWsaR_try(resp[64:])
        if d and len(d)>=min_fields: return d,"plaintext_skip64"
    if len(resp)>=16 and len(resp)%16==0:
        try:
            dec=AES.new(AES_KEY,AES.MODE_CBC,AES_IV).decrypt(resp)
            pl=dec[-1]
            if 1<=pl<=16 and all(b==pl for b in dec[-pl:]): dec=dec[:-pl]
            d=KaWsaR_try(dec)
            if d and len(d)>=min_fields: return d,"aes"
            if len(dec)>64:
                d=KaWsaR_try(dec[64:])
                if d and len(d)>=min_fields: return d,"aes_skip64"
        except Exception: pass
    return {}, "unknown"

def KaWsaR_rand_nick():
    """All names start with 'Alone' prefix guaranteed."""
    n_sym = random.randint(0, 2)
    max_sup = NICK_MAX - len(ALONE_PREFIX) - n_sym
    n_sup = random.randint(2, max(2, min(5, max_sup)))
    syms = ''.join(random.choice(DESIGN_SYMBOLS) for _ in range(n_sym))
    sups = ''.join(SUP[random.choice('0123456789')] for _ in range(n_sup))
    nick = f"{ALONE_PREFIX}{syms}{sups}"
    if not nick.startswith(ALONE_PREFIX):
        nick = ALONE_PREFIX + nick
    return nick[:NICK_MAX]

async def KaWsaR_gen_datadome_cookie(session, idx, sem):
    async with sem:
        ua=random.choice(DATADOME_UA_POOL); sx,sy,sd=random.choice(DATADOME_SCREENS)
        ts_ms=str(int(time.time()*1000))
        payload={'cid':DATADOME_CID,'ddv':"1.13.9",'ddvc':"4.0.42",'ddk':DATADOME_DDK,
            'request':"https://100067.connect.garena.com/api/v2/oauth/guest:register",
            'os':"Android",'osr':"15",'osn':"VANILLA_ICE_CREAM",'osv':"35",
            'ua':ua,'screen_x':sx,'screen_y':sy,'screen_d':sd,
            'events':f'[{{"id":1,"message":"response validation","source":"sdk","date":{ts_ms}}}]',
            'camera':'{"auth":"false","info":"{}"}','mdl':"25028RN03A",'prd':"serenity_global",
            'mnf':"Xiaomi",'dev':"serenity",'hrd':"serenity",
            'fgp':"Redmi/serenity_global/serenity:15/AP3A.240905.015.A2/A15.0.26.0.VGWMIXM:user/release-keys",
            'tgs':"release-keys",'inte':"android-java-okhttp"}
        hdrs={'User-Agent':"okhttp/4.12.0",'Accept-Encoding':"gzip"}
        for attempt in range(1, MAX_ATTEMPTS+1):
            try:
                async with session.post(DATADOME_URL,data=payload,headers=hdrs,
                    timeout=aiohttp.ClientTimeout(total=DD_TIMEOUT,connect=5.0),
                    proxy=PROXY_URL,ssl=False) as resp:
                    try:
                        js=await resp.json(content_type=None)
                        m=re.search(r'datadome=([^;]+)', js.get("cookie",""))
                        if m: return m.group(1)
                    except Exception: pass
                    m=re.search(r'datadome=([^;]+)', resp.headers.get("Set-Cookie",""))
                    if m: return m.group(1)
                    jc=resp.cookies.get("datadome")
                    if jc: return jc.value
            except Exception: pass
            await asyncio.sleep(0.4*attempt)
        chars=string.ascii_letters+string.digits+"_-"
        return f"{''.join(random.choices(chars,k=64))}~{''.join(random.choices(chars,k=86))}"

async def KaWsaR_guest_register_one(session, idx, total, sem, dd_cookie, account_ip):
    async with sem:
        password=random_password()
        for attempt in range(1, MAX_ATTEMPTS+1):
            ua=random.choice(USER_AGENTS)
            payload={"app_id":APP_ID,"client_type":2,"password":password,"source":2}
            body=json.dumps(payload,separators=(",",":"))
            sig=hmac.new(CLIENT_SECRET.encode(),body.encode(),hashlib.sha256).hexdigest()
            hdrs={"User-Agent":ua,"Authorization":f"Signature {sig}",
                "Cookie":f"datadome={dd_cookie}","Accept":"application/json",
                "Content-Type":"application/json; charset=utf-8",
                "Connection":"Keep-Alive","Accept-Encoding":"gzip",
                "X-Forwarded-For":account_ip,"X-Real-IP":account_ip}
            try:
                async with session.post(REGISTER_URL,headers=hdrs,data=body,
                    timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0),
                    proxy=PROXY_URL,compress=False) as resp:
                    raw=await resp.read()
            except Exception:
                if attempt==MAX_ATTEMPTS: return None
                await asyncio.sleep(0.3*attempt); continue
            if not raw:
                await asyncio.sleep(0.4*attempt); continue
            try: data=json.loads(raw)
            except json.JSONDecodeError:
                await asyncio.sleep(0.4*attempt); continue
            if data.get("code")==0 and data.get("data",{}).get("uid"):
                return {"uid":str(data["data"]["uid"]),"password":password}
            await asyncio.sleep(0.3*attempt)
        return None

async def KaWsaR_token_grant_one(session, acct, idx, total, sem, dd_cookie, account_ip):
    async with sem:
        for attempt in range(1, MAX_ATTEMPTS+1):
            ua=random.choice(USER_AGENTS); dev=KaWsaR_gen_device_id()
            acct["device_id"]=dev
            body=json.dumps({"client_id":APP_ID,"client_secret":CLIENT_SECRET,
                "client_type":2,"device_id":dev,"password":acct["password"],
                "response_type":"token","uid":int(acct["uid"])},separators=(",",":"))
            hdrs={"User-Agent":ua,"Accept":"application/json",
                "Content-Type":"application/json; charset=utf-8",
                "Connection":"Keep-Alive","Accept-Encoding":"gzip",
                "Cookie":f"datadome={dd_cookie}",
                "X-Forwarded-For":account_ip,"X-Real-IP":account_ip}
            try:
                async with session.post(TOKEN_URL,headers=hdrs,data=body,
                    timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0),
                    proxy=PROXY_URL,compress=False) as resp:
                    raw=await resp.read()
            except Exception:
                await asyncio.sleep(0.3*attempt); continue
            if not raw:
                await asyncio.sleep(0.4*attempt); continue
            try: data=json.loads(raw)
            except json.JSONDecodeError:
                await asyncio.sleep(0.4*attempt); continue
            if data.get("code")==0:
                d=data.get("data",{})
                acct["access_token"]=d.get("access_token","")
                acct["open_id"]=d.get("open_id","")
                acct["refresh_token"]=d.get("refresh_token","")
                acct["expiry_time"]=d.get("expiry_time",0)
                acct["expires_in"]=d.get("expires_in",0)
                return True
            await asyncio.sleep(0.3*attempt)
        return False

async def KaWsaR_major_register_one(session, acct, idx, total, sem, region="BD", lang="en"):
    async with sem:
        for attempt in range(1, MAX_ATTEMPTS+1):
            nick=KaWsaR_rand_nick()
            fields={1:nick,2:acct["access_token"],3:acct["open_id"],
                5:102000007,6:4,7:1,13:1,14:KaWsaR_field14(acct["open_id"]),
                15:"en",16:1,20:GAME_VERSION,21:1,22:GGRE_BLOB}
            enc=KaWsaR_aes_enc(KaWsaR_assemble(fields))
            hdrs={"User-Agent":UA_UNITY,"Accept":"*/*","Accept-Encoding":"deflate, gzip",
                "Authorization":"Bearer ","X-Ga":"v1 1","X-Ga-Sv":str(int(time.time())),
                "Releaseversion":RELEASE_VERSION,
                "Content-Type":"application/x-www-form-urlencoded",
                "X-Unity-Version":UNITY_VERSION,"Connection":"Keep-Alive","Host":LOGIN_HOST}
            try:
                async with session.post(f"https://{LOGIN_HOST}/MajorRegister",headers=hdrs,
                    data=enc,proxy=PROXY_URL,
                    timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0)) as resp:
                    raw=await resp.read(); status=resp.status
            except Exception:
                await asyncio.sleep(0.3*attempt); continue
            if status!=200 or not raw:
                await asyncio.sleep(0.5*attempt); continue
            dec=KaWsaR_try(raw) or (KaWsaR_try(raw[64:]) if len(raw)>64 else None)
            if not dec:
                await asyncio.sleep(0.3*attempt); continue
            if 3 in dec and isinstance(dec[3],int):
                acct["account_uid"]=str(dec[3]); acct["account_name"]=nick
                return True
            await asyncio.sleep(0.25)
        return False

async def KaWsaR_choose_newbie_one(session, acct, idx, total, sem, region="BD"):
    async with sem:
        if not acct.get("account_uid"):
            acct["choosenewbiechoise"]="skipped"; return False
        fields={1:int(acct["account_uid"]),2:1,3:3}
        enc=KaWsaR_aes_enc(KaWsaR_assemble(fields))
        hdrs={"User-Agent":UA_UNITY,"Accept":"*/*","Accept-Encoding":"deflate, gzip",
            "Authorization":"Bearer ","X-Ga":"v1 1","X-Ga-Sv":str(int(time.time())),
            "Releaseversion":RELEASE_VERSION,
            "Content-Type":"application/x-www-form-urlencoded",
            "X-Unity-Version":UNITY_VERSION,"Connection":"Keep-Alive","Host":LOGIN_HOST}
        try:
            async with session.post(f"https://{LOGIN_HOST}/ChooseNewbieChoice",headers=hdrs,
                data=enc,proxy=PROXY_URL,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0)) as resp:
                raw=await resp.read()
        except Exception:
            acct["choosenewbiechoise"]="error"; return False
        dec=KaWsaR_try(raw) or (KaWsaR_try(raw[64:]) if len(raw)>64 else None)
        ok=bool(dec and 4 in dec)
        acct["choosenewbiechoise"]="success" if ok else "not success"
        return ok

def KaWsaR_build_major_login_body(acct, region="BD", lang="en"):
    fields={
        3:datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        4:"free fire",5:1,7:REMOTE_VERSION,
        8:"Android OS 15 / API-35 (AP3A.240617.008/T.R4T2.24e2a71-650ec)",
        9:"Handheld",10:"airtel now cirkle",11:"WIFI",
        12:1666,13:750,14:"360",
        15:"ARM64 FP ASIMD AES | 2000 | 8",16:7723,
        17:"Mali-G52 MC2",
        18:"OpenGL ES 3.2 v1.r49p1-03bet0.19498e0ae1d5dac223383c39a2e58f04",
        19:"Google|3744f365-78fe-424a-871e-f77a0a095356",
        20:acct.get("account_ip","0.0.0.0"),21:lang,22:acct["open_id"],23:"8",24:"Handheld",
        25:f"realme RMX{random.randint(3520,3899)}",26:region,29:acct["access_token"],30:1,
        41:"airtel now cirkle",42:"WIFI",57:"7428b253defc164018c604a1ebbfebdf",
        60:225554,61:155321,62:733,64:155845,65:225554,66:155845,67:225554,73:2,
        74:"/data/app/~~ln8dFa29BUuPBtG4A-WwXQ==/com.dts.freefireth-tXx7bnxvKbykwJzwnEHs2Q==/lib/arm64",
        76:1,77:"b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~ln8dFa29BUuPBtG4A-WwXQ==/com.dts.freefireth-tXx7bnxvKbykwJzwnEHs2Q==/base.apk",
        78:3,79:2,81:"64",83:"2019121229",85:3,86:"OpenGLES2",87:8191,88:8,92:9754,
        93:"android",
        94:"KqsHT+PFj/2sTPjf+unI9C5rnnStUzOFVqOADw9TI8tgL2bTnmzrBM/dEzyqy4BtAVua+w9mgLRIMrjXa67/qXm0pz5uQWsxC6sd8Um7OmMNHRmy",
        95:111207,96:'{"cur_rate":[60,45,90],"support_etc2":false}',
        97:1,99:"4",100:"4",102:"4455414f055f5f0336",
        104:52972,105:1,
        106:FIELD_106_VALUE,107:FIELD_107_VALUE,
    }
    return KaWsaR_assemble(fields)

async def KaWsaR_major_login_one(session, acct, idx, total, sem, region="BD", lang="en"):
    async with sem:
        hdrs={"User-Agent":UA_UNITY,"Accept":"*/*","Accept-Encoding":"deflate, gzip",
            "Authorization":"Bearer ","X-Ga":"v1 1","X-Ga-Sv":str(int(time.time())),
            "Releaseversion":RELEASE_VERSION,
            "Content-Type":"application/x-www-form-urlencoded",
            "X-Unity-Version":UNITY_VERSION}
        enc_body=KaWsaR_aes_enc(KaWsaR_build_major_login_body(acct,region,lang))
        for attempt in range(1, MAX_ATTEMPTS+1):
            try:
                async with session.post(f"https://{LOGIN_HOST}/MajorLogin",headers=hdrs,
                    data=enc_body,proxy=PROXY_URL,
                    timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0)) as resp:
                    raw=await resp.read(); status=resp.status
            except Exception:
                await asyncio.sleep(0.3*attempt); continue
            if status!=200 or len(raw)<64:
                await asyncio.sleep(0.3*attempt); continue
            dec,mode=KaWsaR_decode_response(raw)
            if not dec:
                await asyncio.sleep(0.3*attempt); continue
            acct["jwt_token"]=dec.get(8,"")
            acct["region"]=dec.get(2,"")
            acct["_ml_url"]=dec.get(10,"")
            acct["_ml_enc_body"]=enc_body
            return True
        return False

async def KaWsaR_get_login_data_one(session, acct, idx, total, sem, cycle):
    async with sem:
        if not acct.get("jwt_token") or not acct.get("_ml_url"):
            acct["online_ip"]=""; acct["chat_ip"]=""; return False
        base=acct["_ml_url"]
        if base.endswith("/MajorLogin"): base=base[:-len("/MajorLogin")]
        url=f"{base}/GetLoginData"
        hdrs={"Authorization":f"Bearer {acct['jwt_token']}",
            "User-Agent":UA_UNITY,"Accept":"*/*","Accept-Encoding":"deflate, gzip",
            "X-Unity-Version":UNITY_VERSION,"X-GA":"v1 1",
            "ReleaseVersion":RELEASE_VERSION,
            "Content-Type":"application/x-www-form-urlencoded","Connection":"Keep-Alive"}
        for attempt in range(1, MAX_ATTEMPTS+1):
            try:
                async with session.post(url,headers=hdrs,data=acct["_ml_enc_body"],
                    timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0),
                    proxy=PROXY_URL) as resp:
                    raw=await resp.read(); status=resp.status
            except Exception:
                await asyncio.sleep(0.3*attempt); continue
            if status!=200 or not raw:
                await asyncio.sleep(0.3*attempt); continue
            dec,mode=KaWsaR_decode_response(raw)
            if not dec:
                await asyncio.sleep(0.3*attempt); continue
            acct["online_ip"]=str(dec.get(14,""))
            acct["chat_ip"]=str(dec.get(32,""))
            return True
        acct["online_ip"]=""; acct["chat_ip"]=""
        return False

async def KaWsaR_change_bio(session, acct, idx, total):
    jwt=acct.get("jwt_token","")
    if not jwt: acct["bio"]=""; return False
    base=acct.get("_ml_url","")
    if not base: acct["bio"]=""; return False
    for s in ("/MajorLogin","/GetLoginData"):
        if base.endswith(s): base=base[:-len(s)]; break
    url=f"{base}/UpdateSocialBasicInfo"
    body=KaWsaR_aes_enc(KaWsaR_assemble({5:"",6:"",8:str(BIO_TEXT),9:1,11:"",12:"",16:""}))
    hdrs={"Accept":"*/*","Authorization":f"Bearer {jwt}",
        "Content-Type":"application/x-www-form-urlencoded",
        "ReleaseVersion":RELEASE_VERSION,"User-Agent":UA_UNITY,
        "X-GA":"v1 1","X-GA-SV":str(int(time.time())),
        "X-Unity-Version":UNITY_VERSION}
    try:
        async with session.post(url,headers=hdrs,data=body,proxy=PROXY_URL,
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0)) as resp:
            raw=await resp.read(); status=resp.status
    except Exception:
        acct["bio"]=""; return False
    if status==200:
        acct["bio"]=BIO_TEXT; return True
    acct["bio"]=""; return False

async def KaWsaR_post_endpoint(session, acct, endpoint, fields, idx, total, step_name):
    jwt=acct.get("jwt_token","")
    if not jwt: return None
    base=acct.get("_ml_url","")
    if not base: return None
    if "://" in base:
        p=urllib.parse.urlparse(base); base=f"{p.scheme}://{p.netloc}"
    else:
        base=f"https://{base.split('/')[0]}"
    url=f"{base}{endpoint}"
    body=KaWsaR_aes_enc(KaWsaR_assemble(fields))
    hdrs={"Accept":"*/*","Authorization":f"Bearer {jwt}",
        "Content-Type":"application/x-www-form-urlencoded",
        "ReleaseVersion":RELEASE_VERSION,"User-Agent":UA_UNITY,
        "X-GA":"v1 1","X-GA-SV":str(int(time.time())),
        "X-Unity-Version":UNITY_VERSION}
    try:
        async with session.post(url,headers=hdrs,data=body,proxy=PROXY_URL,
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT,connect=8.0)) as resp:
            raw=await resp.read(); status=resp.status
    except Exception: return None
    if status!=200: return None
    dec,_=KaWsaR_decode_response(raw,min_fields=1)
    return dec

async def KaWsaR_choose_emote(session, acct, idx, total):
    acct["emote_equipped"]="909000001"
    await KaWsaR_post_endpoint(session,acct,"/ChooseEmote",{"6":{"1":1,"2":909000001}},idx,total,"S8.1")

async def KaWsaR_give_newbie_roles(session, acct, idx, total):
    await KaWsaR_post_endpoint(session,acct,"/GiveAccountNewbieRoles",{1:3},idx,total,"S8.2")

async def KaWsaR_claim_avatar_award(session, acct, idx, total):
    await KaWsaR_post_endpoint(session,acct,"/ClaimAvatarProficiencyAward",{1:102000007,2:1},idx,total,"S8.3")

async def KaWsaR_choose_head_pic(session, acct, idx, total):
    acct["avatar_id"]="902000030"
    await KaWsaR_post_endpoint(session,acct,"/ChooseHeadPic",{1:902000030},idx,total,"S8.4")

async def KaWsaR_select_loadout(session, acct, idx, total):
    acct["character_equipped"]="102000037"
    fields={"1":{"1":102000037},
        "2":{"1":102000037,"2":{"0":""},"3":{"88":"c6258a20"},"4":{"0":0}},
        "6":{"1":{"1":1,"2":101000011,"3":{"1":3,"2":4106},"6":"PRESET 1"}},
        "11":1}
    await KaWsaR_post_endpoint(session,acct,"/SelectPresetLoadout",fields,idx,total,"S8.5")

async def KaWsaR_claim_signin(session, acct, idx, total):
    dec=await KaWsaR_post_endpoint(session,acct,"/ClaimFreshSigninRewards",{1:1},idx,total,"S8.6")
    if dec:
        try:
            bag_id=str(dec[1][1][1]); acct["bag_id"]=bag_id; return bag_id
        except Exception: pass
    return None

async def KaWsaR_choose_bag(session, acct, idx, total, bag_id):
    if not bag_id: return
    await KaWsaR_post_endpoint(session,acct,"/ChooseGameBagShow",{1:bag_id},idx,total,"S8.7")

async def KaWsaR_run_post_bio(session, acct, idx, total):
    await KaWsaR_choose_emote(session,acct,idx,total)
    await KaWsaR_give_newbie_roles(session,acct,idx,total)
    await KaWsaR_claim_avatar_award(session,acct,idx,total)
    await KaWsaR_choose_head_pic(session,acct,idx,total)
    await KaWsaR_select_loadout(session,acct,idx,total)
    bag_id=await KaWsaR_claim_signin(session,acct,idx,total)
    await KaWsaR_choose_bag(session,acct,idx,total,bag_id)

async def KaWsaR_choose_region_one(session, acct, idx, total, sem, region="BD"):
    async with sem:
        if not acct.get("jwt_token"): return False
        url=f"https://{LOGIN_HOST}/ChooseRegion"
        enc=KaWsaR_aes_enc(KaWsaR_assemble({1:region}))
        hdrs={"User-Agent":UA_UNITY,"Accept":"*/*","Accept-Encoding":"deflate, gzip",
            "Authorization":f"Bearer {acct['jwt_token']}",
            "X-Ga":"v1 1","X-Ga-Sv":str(int(time.time())),
            "Releaseversion":RELEASE_VERSION,
            "Content-Type":"application/x-www-form-urlencoded",
            "X-Unity-Version":UNITY_VERSION,"Connection":"Keep-Alive","Host":LOGIN_HOST}
        try:
            async with session.post(url,headers=hdrs,data=enc,proxy=PROXY_URL,
                timeout=aiohttp.ClientTimeout(total=15)) as resp:
                return resp.status==200
        except Exception:
            return False

def KaWsaR_record_from(acct):
    return {
        "Account_name": acct.get("account_name",""),
        "Account_uid": acct.get("account_uid",""),
        "uid": acct.get("uid",""),
        "Password": acct.get("password",""),
        "Access_token": acct.get("access_token",""),
        "Refresh_token": acct.get("refresh_token",""),
        "Expiry_time": acct.get("expiry_time",0),
        "Expires_in": acct.get("expires_in",0),
        "Open_id": acct.get("open_id",""),
        "Jwt_token": acct.get("jwt_token",""),
        "Device_id": acct.get("device_id",""),
        "Region": acct.get("region",""),
        "Choosenewbiechoise": acct.get("choosenewbiechoise",""),
        "Online_ip": acct.get("online_ip",""),
        "Chat_ip": acct.get("chat_ip",""),
        "Datadome": acct.get("datadome_cookie",""),
        "Account_ip": acct.get("account_ip",""),
        "Bio": acct.get("bio",""),
        "Bag_id": acct.get("bag_id",""),
        "Avatar_id": acct.get("avatar_id",""),
        "Emote_equipped": acct.get("emote_equipped",""),
        "Character_equipped": acct.get("character_equipped",""),
        "_credit": CREDIT,
    }

async def KaWsaR_process_one_account(session, idx, total, dd_sem, s1_sem, s2_sem,
        s3_sem, s4_sem, s5_sem, s6_sem, cycle, region="BD", lang="en"):
    dd_cookie=await KaWsaR_gen_datadome_cookie(session,idx,dd_sem)
    if not dd_cookie: return None
    account_ip=KaWsaR_random_ip(region)
    reg=await KaWsaR_guest_register_one(session,idx,total,s1_sem,dd_cookie,account_ip)
    if not reg: return None
    acct={**reg,"datadome_cookie":dd_cookie,"account_ip":account_ip}
    ok=await KaWsaR_token_grant_one(session,acct,idx,total,s2_sem,dd_cookie,account_ip)
    if not ok: return None
    ok=await KaWsaR_major_register_one(session,acct,idx,total,s3_sem,region,lang)
    if not ok: return None
    await KaWsaR_choose_newbie_one(session,acct,idx,total,s4_sem,region)
    login_ok=await KaWsaR_major_login_one(session,acct,idx,total,s5_sem,region,lang)
    if login_ok:
        await KaWsaR_choose_region_one(session,acct,idx,total,s5_sem,region)
        if not acct.get("_ml_url"):
            await asyncio.sleep(1.5)
            await KaWsaR_major_login_one(session,acct,idx,total,s5_sem,region,lang)
    await KaWsaR_get_login_data_one(session,acct,idx,total,s6_sem,cycle)
    await KaWsaR_change_bio(session,acct,idx,total)
    await KaWsaR_run_post_bio(session,acct,idx,total)
    return acct

async def KaWsaR_run_one_batch(session, cycle, batch_size, region, lang):
    dd_sem=asyncio.Semaphore(DD_CONCURRENCY)
    s1=asyncio.Semaphore(REG_CONCURRENCY)
    s2=asyncio.Semaphore(REG_CONCURRENCY)
    s3=asyncio.Semaphore(MR_CONCURRENCY)
    s4=asyncio.Semaphore(CNC_CONCURRENCY)
    s5=asyncio.Semaphore(ML_CONCURRENCY)
    s6=asyncio.Semaphore(GD_CONCURRENCY)
    tasks=[KaWsaR_process_one_account(session,i+1,batch_size,
            dd_sem,s1,s2,s3,s4,s5,s6,cycle,region,lang) for i in range(batch_size)]
    results=await asyncio.gather(*tasks)
    return [r for r in results if r]

# ============================================================
# FASTAPI — DB, AUTH, JOBS
# ============================================================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)
sessions: dict = {}

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                status TEXT DEFAULT 'pending',
                credits INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                user_id INTEGER,
                region TEXT,
                target_count INTEGER,
                done_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'queued',
                accounts_json TEXT DEFAULT '[]',
                error TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                finished_at TIMESTAMP
            );
        """)
        await db.commit()
        async with db.execute("SELECT 1 FROM users WHERE role='admin'") as c:
            if not await c.fetchone():
                await db.execute(
                    "INSERT INTO users (username,password_hash,role,status,credits) VALUES (?,?,?,?,?)",
                    ("admin", pwd_context.hash("ChangeMe123!"), "admin", "approved", 999999))
                await db.commit()

app = FastAPI()

@app.on_event("startup")
async def startup():
    await init_db()

async def current_user(creds: HTTPAuthorizationCredentials = Depends(security)):
    if not creds: raise HTTPException(401, "Not authenticated")
    uid = sessions.get(creds.credentials)
    if not uid: raise HTTPException(401, "Invalid session")
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id,username,role,status,credits FROM users WHERE id=?", (uid,)) as c:
            row = await c.fetchone()
    if not row: raise HTTPException(401, "User not found")
    return {"id":row[0],"username":row[1],"role":row[2],"status":row[3],"credits":row[4]}

class LoginReq(BaseModel):
    username: str
    password: str

class SignupReq(BaseModel):
    username: str
    password: str

class GenReq(BaseModel):
    count: int
    region: str = "BD"

@app.post("/api/auth/login")
async def login(req: LoginReq):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id,password_hash,role,status,credits,username FROM users WHERE username=?", (req.username,)) as c:
            row = await c.fetchone()
    if not row or not pwd_context.verify(req.password, row[1]):
        raise HTTPException(401, "Invalid credentials")
    if row[3] == "pending": raise HTTPException(403, "Account pending admin approval")
    if row[3] == "banned": raise HTTPException(403, "Account banned")
    token = str(uuid.uuid4())
    sessions[token] = row[0]
    return {"token": token, "user": {"id":row[0],"username":row[5],"role":row[2],"credits":row[4]}}

@app.post("/api/auth/signup")
async def signup(req: SignupReq):
    if len(req.password) < 6: raise HTTPException(400, "Password min 6 chars")
    if len(req.username) < 3: raise HTTPException(400, "Username min 3 chars")
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute("INSERT INTO users (username,password_hash,status,credits) VALUES (?,?,'pending',0)",
                (req.username, pwd_context.hash(req.password)))
            await db.commit()
        except aiosqlite.IntegrityError:
            raise HTTPException(400, "Username already exists")
    return {"message": "Signup successful. Wait for admin approval."}

@app.post("/api/auth/logout")
async def logout(creds: HTTPAuthorizationCredentials = Depends(security)):
    if creds: sessions.pop(creds.credentials, None)
    return {"message": "Logged out"}

@app.get("/api/auth/me")
async def me(user=Depends(current_user)):
    return {"user": user}

async def admin_only(user=Depends(current_user)):
    if user["role"] != "admin": raise HTTPException(403, "Admin only")
    return user

@app.get("/api/admin/users")
async def admin_users(user=Depends(admin_only)):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id,username,role,status,credits,created_at FROM users ORDER BY id") as c:
            rows = await c.fetchall()
    return [{"id":r[0],"username":r[1],"role":r[2],"status":r[3],"credits":r[4],"created_at":r[5]} for r in rows]

@app.post("/api/admin/approve/{uid}")
async def admin_approve(uid: int, user=Depends(admin_only)):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET status='approved' WHERE id=?", (uid,)); await db.commit()
    return {"message":"Approved"}

@app.post("/api/admin/ban/{uid}")
async def admin_ban(uid: int, user=Depends(admin_only)):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET status='banned' WHERE id=?", (uid,)); await db.commit()
    return {"message":"Banned"}

@app.post("/api/admin/credits/{uid}")
async def admin_credits(uid: int, amount: int, user=Depends(admin_only)):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET credits = credits + ? WHERE id=?", (amount, uid)); await db.commit()
    return {"message": f"Added {amount} credits"}

@app.get("/api/admin/jobs")
async def admin_jobs(user=Depends(admin_only)):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT j.id,j.user_id,u.username,j.region,j.target_count,j.done_count,j.status,j.created_at "
            "FROM jobs j LEFT JOIN users u ON j.user_id=u.id ORDER BY j.created_at DESC LIMIT 200") as c:
            rows = await c.fetchall()
    return [{"id":r[0],"user_id":r[1],"username":r[2] or "?","region":r[3],
             "target":r[4],"done":r[5],"status":r[6],"created":r[7]} for r in rows]

async def run_job(job_id, user_id, count, region):
    lang = REGION_LANG.get(region, "en")
    collected = []
    fail_streak = 0
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE jobs SET status='running' WHERE id=?", (job_id,)); await db.commit()
    try:
        KaWsaR_apply_live_config(region, lang)
    except Exception as e:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE jobs SET status='failed',error=? WHERE id=?", (f"config: {e}", job_id)); await db.commit()
        return
    connector = aiohttp.TCPConnector(limit=64, limit_per_host=32, ssl=False,
        ttl_dns_cache=300, use_dns_cache=True, enable_cleanup_closed=True)
    async with aiohttp.ClientSession(connector=connector) as session:
        remaining = count; round_no = 0
        while remaining > 0:
            round_no += 1
            batch = min(remaining, BATCH_SIZE)
            try:
                accounts = await KaWsaR_run_one_batch(session, round_no, batch, region, lang)
            except Exception as e:
                log.exception("batch error: %s", e); accounts = []
            if accounts:
                fail_streak = 0
                for acc in accounts:
                    collected.append(KaWsaR_record_from(acc))
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute("UPDATE jobs SET done_count=?, accounts_json=? WHERE id=?",
                        (len(collected), json.dumps(collected, ensure_ascii=False), job_id)); await db.commit()
                remaining = count - len(collected)
            else:
                fail_streak += 1
            if remaining <= 0: break
            if fail_streak >= 3: break
            await asyncio.sleep(CYCLE_SLEEP)
    try:
        existing = []
        if os.path.exists(ACCOUNTS_FILE):
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f: existing = json.load(f)
        existing.extend(collected)
        with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
    except Exception: pass
    final_status = "done" if collected else "failed"
    err = None if collected else "No accounts generated (rate limit or API change)"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE jobs SET status=?, error=?, finished_at=? WHERE id=?",
            (final_status, err, datetime.now(), job_id)); await db.commit()

@app.post("/api/generate")
async def start_gen(req: GenReq, bg: BackgroundTasks, user=Depends(current_user)):
    if user["status"] != "approved": raise HTTPException(403, "Account not approved")
    if req.count < 1 or req.count > 500: raise HTTPException(400, "Count must be 1-500")
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT credits FROM users WHERE id=?", (user["id"],)) as c:
            credits = (await c.fetchone())[0]
        if credits < req.count: raise HTTPException(400, f"Insufficient credits ({credits} available)")
        await db.execute("UPDATE users SET credits = credits - ? WHERE id=?", (req.count, user["id"])); await db.commit()
    job_id = str(uuid.uuid4())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO jobs (id,user_id,region,target_count,status) VALUES (?,?,?,?,'queued')",
            (job_id, user["id"], req.region, req.count)); await db.commit()
    bg.add_task(run_job, job_id, user["id"], req.count, req.region)
    return {"job_id": job_id, "message": "Generation started"}

@app.get("/api/jobs")
async def list_jobs(user=Depends(current_user)):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id,region,target_count,done_count,status,created_at,error "
            "FROM jobs WHERE user_id=? ORDER BY created_at DESC LIMIT 100", (user["id"],)) as c:
            rows = await c.fetchall()
    return [{"id":r[0],"region":r[1],"target":r[2],"done":r[3],"status":r[4],"created":r[5],"error":r[6]} for r in rows]

@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str, user=Depends(current_user)):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT * FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"])) as c:
            row = await c.fetchone()
    if not row: raise HTTPException(404, "Job not found")
    return {"id":row[0],"region":row[2],"target":row[3],"done":row[4],
            "status":row[5],"accounts":json.loads(row[6]),"error":row[7]}

@app.get("/api/jobs/{job_id}/export")
async def export_job(job_id: str, user=Depends(current_user)):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT accounts_json,status FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"])) as c:
            row = await c.fetchone()
    if not row: raise HTTPException(404, "Job not found")
    accounts = json.loads(row[0])
    if not accounts: raise HTTPException(400, "No accounts yet")
    payload = {"_credit":CREDIT,"_owner":OWNER,"_count":len(accounts),
        "_exported":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"accounts":accounts}
    return JSONResponse(content=payload,
        headers={"Content-Disposition": f"attachment; filename=accounts_{job_id[:8]}.json"})

# ============================================================
# FRONTEND (embedded)
# ============================================================
INDEX_HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>FF Gen — Alone</title>
<style>
:root{--bg:#0b0f17;--card:#141a24;--line:#222b3a;--txt:#e6edf3;--muted:#8b98a9;
--accent:#4f8cff;--ok:#3fb950;--warn:#d29922;--err:#f85149}
*{box-sizing:border-box;font-family:system-ui,sans-serif}
body{margin:0;background:var(--bg);color:var(--txt);min-height:100vh}
.center{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;width:100%;max-width:460px}
.card.wide{max-width:none}
h1{font-size:20px;margin:0 0 6px}h2{font-size:16px;margin:0 0 14px}
.muted{color:var(--muted);font-size:13px}
label{display:block;font-size:13px;margin:12px 0 6px;color:var(--muted)}
input,select{width:100%;padding:10px 12px;border:1px solid var(--line);border-radius:8px;
background:#0f141d;color:var(--txt);font-size:14px}
button{padding:11px 14px;border:0;border-radius:8px;background:var(--accent);color:#fff;
font-weight:600;font-size:14px;cursor:pointer}
button:disabled{opacity:.5;cursor:not-allowed}
button.sec{background:#333}button.danger{background:var(--err)}button.ok{background:var(--ok)}
.link{color:var(--accent);cursor:pointer}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700}
.b-pending{background:#3a2a00;color:var(--warn)}
.b-approved{background:#0c2a14;color:var(--ok)}
.b-banned,.b-failed{background:#3a0d0d;color:var(--err)}
.b-running{background:#0b2340;color:var(--accent)}
.b-done{background:#0c2a14;color:var(--ok)}
.b-queued{background:#222b3a;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600}
.wrap{max-width:1100px;margin:0 auto;padding:22px}
.topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;gap:12px;flex-wrap:wrap}
.grid{display:grid;grid-template-columns:1fr;gap:16px}
@media(min-width:900px){.grid{grid-template-columns:380px 1fr}}
.acc{background:#0f141d;border:1px solid var(--line);border-radius:8px;padding:10px;
margin-bottom:8px;font-size:12px;font-family:ui-monospace,monospace;white-space:pre-wrap;word-break:break-all}
.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:#222b3a;
padding:10px 16px;border-radius:8px;font-size:13px;opacity:0;transition:.2s;pointer-events:none;z-index:99}
.toast.show{opacity:1}
.hide{display:none!important}
.progress{height:6px;background:#222b3a;border-radius:3px;overflow:hidden;margin-top:6px}
.progress>div{height:100%;background:var(--accent);transition:width .3s}
.jobcard{border:1px solid var(--line);border-radius:8px;padding:12px;margin-bottom:10px;
background:#0f141d;cursor:pointer}
.jobcard:hover{border-color:var(--accent)}
</style></head><body>

<div id="view-login" class="center"><div class="card">
<h1>🔐 Sign in — Alone</h1><p class="muted">Free Fire Guest Account Generator</p>
<label>Username</label><input id="li-user"/>
<label>Password</label><input id="li-pass" type="password"/>
<button style="width:100%;margin-top:14px" onclick="doLogin()">Login</button>
<p class="muted" style="margin-top:12px;text-align:center">
New? <span class="link" onclick="show('signup')">Create account</span></p>
</div></div>

<div id="view-signup" class="center hide"><div class="card">
<h1>📝 Sign up</h1><p class="muted">Admin approval required.</p>
<label>Username (min 3)</label><input id="su-user"/>
<label>Password (min 6)</label><input id="su-pass" type="password"/>
<button style="width:100%;margin-top:14px" onclick="doSignup()">Request account</button>
<p class="muted" style="margin-top:12px;text-align:center">
Have account? <span class="link" onclick="show('login')">Sign in</span></p>
</div></div>

<div id="view-pending" class="center hide"><div class="card">
<h1>⏳ Awaiting approval</h1>
<p class="muted">Your account is pending admin approval.</p>
<button style="width:100%;margin-top:14px" class="sec" onclick="logout()">Logout</button>
</div></div>

<div id="view-dash" class="wrap hide">
<div class="topbar">
<div><b id="dash-name"></b> <span id="dash-role" class="badge b-approved"></span>
<span class="muted" style="margin-left:10px">Credits: <b id="dash-credits">0</b></span></div>
<div class="row">
<button class="sec" onclick="loadDash()">↻ Refresh</button>
<button id="btn-admin" class="hide" onclick="showAdmin()">🔐 Admin</button>
<button class="sec" onclick="logout()">Logout</button>
</div></div>
<div class="grid">
<div class="card"><h2>🎮 New generation</h2>
<label>Count (1 credit each)</label>
<input id="gen-count" type="number" min="1" max="500" value="1"/>
<label>Region</label>
<select id="gen-region">
<option value="BD">BD (default)</option><option value="IND">IND</option>
<option value="ID">ID</option><option value="SG">SG</option>
<option value="TH">TH</option><option value="BR">BR</option>
<option value="US">US</option><option value="PK">PK</option>
</select>
<button id="gen-btn" style="width:100%;margin-top:14px" onclick="startGen()">Start generation</button>
</div>
<div class="card"><h2>📋 Your jobs</h2><div id="jobs"><p class="muted">No jobs yet.</p></div></div>
</div></div>

<div id="view-job" class="wrap hide">
<div class="topbar">
<b>Job #<span id="job-id"></span></b>
<div class="row">
<button class="sec" onclick="backDash()">← Back</button>
<button id="job-dl" class="hide" onclick="downloadJob()">⬇ Download JSON</button>
</div></div>
<div class="card wide">
<div id="job-meta" class="muted" style="margin-bottom:10px"></div>
<div class="progress"><div id="job-bar" style="width:0%"></div></div>
<div id="job-accounts" style="margin-top:14px"></div>
</div></div>

<div id="view-admin" class="wrap hide">
<div class="topbar"><b>🔐 Admin panel</b>
<button class="sec" onclick="backDash()">← Back</button></div>
<div class="card wide"><h2>Users</h2>
<table><thead><tr><th>ID</th><th>User</th><th>Status</th><th>Credits</th><th>Actions</th></tr></thead>
<tbody id="admin-users"></tbody></table></div>
<div class="card wide" style="margin-top:16px"><h2>All jobs</h2>
<table><thead><tr><th>ID</th><th>User</th><th>Region</th><th>Progress</th><th>Status</th></tr></thead>
<tbody id="admin-jobs"></tbody></table></div>
</div>

<div id="toast" class="toast"></div>

<script>
const API="/api";
let TOKEN=localStorage.getItem("ffgen_token")||null;
let ME=null, POLL_TIMER=null, CURRENT_JOB=null;

async function req(path,opts={}){
  const headers={"Content-Type":"application/json",...(opts.headers||{})};
  if(TOKEN) headers["Authorization"]="Bearer "+TOKEN;
  const r=await fetch(API+path,{...opts,headers});
  let j=null; try{j=await r.json();}catch(e){}
  if(!r.ok) throw new Error((j&&j.detail)||("HTTP "+r.status));
  return j;
}
function show(v){
  ["login","signup","pending","dash","job","admin"].forEach(k=>
    document.getElementById("view-"+k).classList.add("hide"));
  document.getElementById("view-"+v).classList.remove("hide");
  if(v==="dash") loadDash();
  if(v==="admin") loadAdmin();
  if(v!=="job" && POLL_TIMER){clearInterval(POLL_TIMER);POLL_TIMER=null;}
}
function toast(m){const t=document.getElementById("toast");t.textContent=m;
  t.classList.add("show");setTimeout(()=>t.classList.remove("show"),2400);}

async function doLogin(){
  try{
    const u=document.getElementById("li-user").value.trim();
    const p=document.getElementById("li-pass").value;
    const j=await req("/auth/login",{method:"POST",body:JSON.stringify({username:u,password:p})});
    TOKEN=j.token;localStorage.setItem("ffgen_token",TOKEN);
    ME=j.user;enterApp();
  }catch(e){toast(e.message);}
}
async function doSignup(){
  try{
    const u=document.getElementById("su-user").value.trim();
    const p=document.getElementById("su-pass").value;
    await req("/auth/signup",{method:"POST",body:JSON.stringify({username:u,password:p})});
    toast("Request sent. Wait for admin approval.");show("login");
  }catch(e){toast(e.message);}
}
async function logout(){
  try{await req("/auth/logout",{method:"POST"});}catch(e){}
  TOKEN=null;ME=null;localStorage.removeItem("ffgen_token");
  if(POLL_TIMER){clearInterval(POLL_TIMER);POLL_TIMER=null;}
  show("login");
}
async function boot(){
  if(!TOKEN) return show("login");
  try{const j=await req("/auth/me");ME=j.user;enterApp();}
  catch(e){TOKEN=null;localStorage.removeItem("ffgen_token");show("login");}
}
function enterApp(){
  if(!ME) return show("login");
  if(ME.status==="pending"||ME.status==="banned") return show("pending");
  document.getElementById("dash-name").textContent=ME.username;
  document.getElementById("dash-role").textContent=ME.role;
  document.getElementById("dash-role").className="badge b-approved";
  document.getElementById("dash-credits").textContent=ME.credits;
  if(ME.role==="admin") document.getElementById("btn-admin").classList.remove("hide");
  show("dash");
}
async function loadDash(){
  try{const j=await req("/auth/me");ME=j.user;
    document.getElementById("dash-credits").textContent=ME.credits;}catch(e){}
  try{
    const jobs=await req("/jobs");
    const box=document.getElementById("jobs");
    if(!jobs.length){box.innerHTML='<p class="muted">No jobs yet.</p>';return;}
    box.innerHTML=jobs.map(j=>`
      <div class="jobcard" onclick="openJob('${j.id}')">
        <div class="row" style="justify-content:space-between">
          <b>#${j.id.slice(0,8)}</b>
          <span class="badge b-${j.status}">${j.status}</span>
        </div>
        <div class="muted" style="margin-top:4px">
          ${j.region} · ${j.done}/${j.target} accounts
          ${j.error?`<br><span style="color:var(--err)">${j.error}</span>`:""}
        </div>
        <div class="progress"><div style="width:${j.target?Math.min(100,(j.done/j.target)*100):0}%"></div></div>
      </div>`).join("");
  }catch(e){toast(e.message);}
}
async function startGen(){
  const count=parseInt(document.getElementById("gen-count").value);
  const region=document.getElementById("gen-region").value;
  if(!count||count<1) return toast("Enter valid count");
  const btn=document.getElementById("gen-btn");btn.disabled=true;btn.textContent="Starting...";
  try{
    const j=await req("/generate",{method:"POST",body:JSON.stringify({count,region})});
    toast("Job started");await loadDash();openJob(j.job_id);
  }catch(e){toast(e.message);}
  finally{btn.disabled=false;btn.textContent="Start generation";}
}
async function openJob(id){
  CURRENT_JOB=id;show("job");
  document.getElementById("job-id").textContent=id.slice(0,8);
  await refreshJob();
  if(POLL_TIMER) clearInterval(POLL_TIMER);
  POLL_TIMER=setInterval(refreshJob,3000);
}
async function refreshJob(){
  if(!CURRENT_JOB) return;
  try{
    const j=await req("/jobs/"+CURRENT_JOB);
    const pct=j.target?Math.min(100,(j.done/j.target)*100):0;
    document.getElementById("job-bar").style.width=pct+"%";
    document.getElementById("job-meta").innerHTML=
      `<span class="badge b-${j.status}">${j.status}</span>
       &nbsp; Region: <b>${j.region}</b>
       &nbsp; Progress: <b>${j.done}/${j.target}</b>
       ${j.error?`<br><span style="color:var(--err)">${j.error}</span>`:""}`;
    const box=document.getElementById("job-accounts");
    box.innerHTML=(j.accounts||[]).map(a=>`
      <div class="acc"><b>Name:</b> ${a.Account_name||"-"}
<b>UID:</b> ${a.Account_uid||"-"}
<b>Pass:</b> ${a.Password||"-"}</div>`).join("")||'<p class="muted">Waiting for first account...</p>';
    document.getElementById("job-dl").classList.toggle("hide",j.done===0);
    if(j.status==="done"||j.status==="failed"){
      if(POLL_TIMER){clearInterval(POLL_TIMER);POLL_TIMER=null;}
      loadDash();
    }
  }catch(e){toast(e.message);}
}
async function downloadJob(){
  if(!CURRENT_JOB) return;
  try{
    const r=await fetch(API+"/jobs/"+CURRENT_JOB+"/export",{headers:{"Authorization":"Bearer "+TOKEN}});
    if(!r.ok) throw new Error("Download failed");
    const blob=await r.blob();const url=URL.createObjectURL(blob);
    const a=document.createElement("a");a.href=url;
    a.download=`accounts_${CURRENT_JOB.slice(0,8)}.json`;a.click();URL.revokeObjectURL(url);
  }catch(e){toast(e.message);}
}
function backDash(){CURRENT_JOB=null;show("dash");}
async function showAdmin(){show("admin");}
async function loadAdmin(){
  try{
    const users=await req("/admin/users");
    document.getElementById("admin-users").innerHTML=users.map(u=>`
      <tr>
        <td>${u.id}</td>
        <td>${u.username} <span class="badge b-${u.role==='admin'?'approved':'queued'}">${u.role}</span></td>
        <td><span class="badge b-${u.status}">${u.status}</span></td>
        <td>${u.credits}</td>
        <td class="row">
          ${u.status==="pending"?`<button class="ok" style="padding:5px 10px;font-size:12px" onclick="approve(${u.id})">✓</button>`:""}
          <button style="padding:5px 10px;font-size:12px" onclick="addCredits(${u.id})">+Credits</button>
          ${u.status!=="banned"&&u.role!=="admin"?`<button class="danger" style="padding:5px 10px;font-size:12px" onclick="ban(${u.id})">Ban</button>`:""}
        </td>
      </tr>`).join("");
  }catch(e){toast(e.message);}
  try{
    const jobs=await req("/admin/jobs");
    document.getElementById("admin-jobs").innerHTML=jobs.map(j=>`
      <tr><td>${j.id.slice(0,8)}</td><td>${j.username}</td><td>${j.region}</td>
      <td>${j.done}/${j.target}</td><td><span class="badge b-${j.status}">${j.status}</span></td></tr>`).join("");
  }catch(e){toast(e.message);}
}
async function approve(id){try{await req("/admin/approve/"+id,{method:"POST"});toast("Approved");loadAdmin();}catch(e){toast(e.message);}}
async function ban(id){try{await req("/admin/ban/"+id,{method:"POST"});toast("Banned");loadAdmin();}catch(e){toast(e.message);}}
async function addCredits(id){
  const n=parseInt(prompt("How many credits to add?","10"));
  if(!n||isNaN(n)) return;
  try{await req(`/admin/credits/${id}?amount=${n}`,{method:"POST"});toast("Credits added");loadAdmin();}
  catch(e){toast(e.message);}
}
boot();
</script></body></html>"""

@app.get("/", response_class=HTMLResponse)
async def root():
    return INDEX_HTML

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
