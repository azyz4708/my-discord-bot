import ssl
# تجاوز مشاكل SSL
ssl._create_default_https_context = ssl._create_unverified_context

import discord
import asyncio
import threading
from flask import Flask, jsonify, request
from flask_cors import CORS

# ==========================================
# ⚙️ الإعدادات
# ==========================================
TOKEN = "MTQ2Nzg3MjAxNjA2ODc3MTk0Ng.GW9OSz.NNzHMk0bR-pXqhFlatY7LM1MRoqxCGusHCNg20"
GUILD_ID = 1258337314388705291

# قنوات البحث الصوتية
TARGET_CHANNELS = [
    1327889598977675346, 1353428730210549930, 
    1327890557602762843, 1333805419935830046
]

# 💎 قاعدة البيانات (Rank Priority Database)
# Order: كلما قل الرقم، زادت الأهمية.
# 1-3: قيادة عليا
# 4-11: ضباط
# 12+: أفراد (رئيس رقباء وما دون)
RANK_DB = {
    # === القيادة العليا (الأولوية القصوى) ===
    1327408641414004906: {"name": "مستشار وزاري", "type": "HIGH", "order": 1},
    1280836273954619453: {"name": "قائد كتيبة القوات الخاصة", "type": "HIGH", "order": 2},
    1280836182854598687: {"name": "نائب قائد الكتيبة", "type": "HIGH", "order": 3},

    # === الضباط ===
    1271540720041197672: {"name": "لواء", "type": "OFFICER", "order": 4},
    1271540720880058411: {"name": "عميد", "type": "OFFICER", "order": 5},
    1271540722528551054: {"name": "عقيد", "type": "OFFICER", "order": 6},
    1263721082351910934: {"name": "مقدم", "type": "OFFICER", "order": 7},
    1263721083723452492: {"name": "رائد", "type": "OFFICER", "order": 8},
    1271540726978576454: {"name": "نقيب", "type": "OFFICER", "order": 9},
    1263721086026121368: {"name": "ملازم أول", "type": "OFFICER", "order": 10},
    1263721087334617089: {"name": "ملازم", "type": "OFFICER", "order": 11},

    # === الأفراد (يبدأ من رئيس رقباء) ===
    1263721088395907093: {"name": "رئيس رقباء", "type": "INDIVIDUAL", "order": 12},
    1263721089029378104: {"name": "رقيب أول", "type": "INDIVIDUAL", "order": 13},
    1263721090560032778: {"name": "رقيب", "type": "INDIVIDUAL", "order": 14},
    1263721091441098783: {"name": "وكيل رقيب", "type": "INDIVIDUAL", "order": 15},
    1271540737288179874: {"name": "عريف", "type": "INDIVIDUAL", "order": 16},
    1263721093433131100: {"name": "جندي أول", "type": "INDIVIDUAL", "order": 17},
    1263721094867714098: {"name": "جندي", "type": "INDIVIDUAL", "order": 18}
}

# ==========================================
# 🤖 Discord Logic
# ==========================================
intents = discord.Intents.default()
intents.members = True  # لتتمكن من قراءة قائمة الأعضاء في الرومات
client = discord.Client(intents=intents)
bot_ready = False

@client.event
async def on_ready():
    global bot_ready
    bot_ready = True
    print(f"✅ Bot Connected: {client.user}")

def get_best_rank(member):
    member_roles = [r.id for r in member.roles]
    # رتبة افتراضية
    best_rank = {"name": "مدني / غير مسجل", "id": "0", "type": "CIVILIAN", "order": 99}
    
    # نلف على قاعدة البيانات ونشوف وش الرتب اللي معه
    # ونختار فقط الرتبة ذات الرقم الأقل (الأقوى)
    for r_id, r_data in RANK_DB.items():
        if r_id in member_roles:
            if r_data["order"] < best_rank["order"]:
                best_rank = {
                    "name": r_data["name"],
                    "id": str(r_id),
                    "type": r_data["type"],
                    "order": r_data["order"]
                }
    return best_rank

async def scan_discord(query):
    if not bot_ready: return {"error": "البوت غير متصل"}
    
    guild = client.get_guild(GUILD_ID)
    if not guild: guild = await client.fetch_guild(GUILD_ID)
    
    results = []
    clean_query = query.replace("-", "").strip()

    for channel_id in TARGET_CHANNELS:
        channel = guild.get_channel(channel_id)
        if not channel: 
            try: channel = await client.fetch_channel(channel_id)
            except: continue
        
        if not hasattr(channel, 'members'): continue

        for member in channel.members:
            nick = str(member.nick).lower() if member.nick else ""
            name = str(member.name).lower()
            
            # البحث الجزئي
            if query in nick or query in name or (clean_query and clean_query in nick):
                rank_info = get_best_rank(member)
                results.append({
                    "nickname": member.nick if member.nick else member.display_name,
                    "discord_id": str(member.id),
                    "rank_name": rank_info["name"],
                    "rank_id": rank_info["id"],
                    "rank_type": rank_info["type"],
                    "rank_order": rank_info["order"],
                    "channel": channel.name
                })
    
    # ترتيب النتائج حسب الرتبة
    results.sort(key=lambda x: x["rank_order"])
    return {"results": results}

# ==========================================
# 🌐 Flask API
# ==========================================
app = Flask(__name__)
CORS(app)

@app.route('/search')
def search():
    query = request.args.get('q', '').strip().lower()
    if not query: return jsonify({"results": []})
    
    future = asyncio.run_coroutine_threadsafe(scan_discord(query), client.loop)
    try:
        result = future.result(timeout=10)
        return jsonify(result)
    except:
        return jsonify({"error": "Timeout"})

@app.route('/status')
def status():
    return jsonify({"bot_ready": bot_ready})

# 👇👇👇 ضعه هنا بالضبط (انسخ هذا الجزء) 👇👇👇
@app.route('/')
def home():
    return open("index.html", "r", encoding="utf-8").read()
# 👆👆👆 ----------------------------- 👆👆👆

def run_flask():
    # جعلناه 0.0.0.0 ليعمل على السيرفرات السحابية
    app.run(host='0.0.0.0', port=5000, use_reloader=False)

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    client.run(TOKEN)
