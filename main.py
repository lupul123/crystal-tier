import discord
from discord import app_commands
from discord.ext import commands
import psycopg2
import threading
import os
from flask import Flask, render_template_string

# Preluăm link-ul bazei de date securizat din Render
DATABASE_URL = os.environ.get("DATABASE_URL")

# ==========================================
# 1. CONFIGURARE BOT DISCORD
# ==========================================
intents = discord.Intents.default()
intents.message_content = True  # OBLIGATORIU pentru a citi comanda de !sync
bot = commands.Bot(command_prefix="!", intents=intents)

def initializare_baza_date():
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jucatori (
            id SERIAL PRIMARY KEY,
            nume TEXT,
            gamemode TEXT,
            tier TEXT
        )
    ''')
    conn.commit()
    conn.close()

@bot.event
async def on_ready():
    initializare_baza_date()
    print(f'🤖 Botul {bot.user} este online!')

# ⚡ COMANDA SECRETĂ DE SINCRONIZARE INSTANTĂ
@bot.command(name="sync")
async def sync(ctx):
    try:
        # Copiază comanda globală /tier special pentru serverul curent
        bot.tree.copy_global_to(guild=ctx.guild)
        synced = await bot.tree.sync(guild=ctx.guild)
        await ctx.send(f"⚡ Sincronizat instant {len(synced)} comenzi pe acest server! Apasă CTRL+R la Discord dacă nu apar.")
    except Exception as e:
        await ctx.send(f"❌ Eroare la sincronizare: {e}")

@bot.tree.command(name="tier", description="Adaugă un jucător pe site")
async def tier(interaction: discord.Interaction, nume: str, gamemode: str, tier: str):
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO jucatori (nume, gamemode, tier) VALUES (%s, %s, %s)", (nume, gamemode, tier))
    conn.commit()
    conn.close()

    embed = discord.Embed(title="🏆 Jucător Adăugat!", color=discord.Color.green())
    embed.add_field(name="👤 Jucător", value=nume, inline=True)
    embed.add_field(name="🎮 Gamemode", value=gamemode.capitalize(), inline=True)
    embed.add_field(name="🥇 Tier", value=tier, inline=True)
    await interaction.response.send_message(embed=embed)

# ==========================================
# 2. CONFIGURARE SITE WEB (FLASK)
# ==========================================
app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MCPvP.club - Tiers</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background-color: #1a1a2e; color: #ffffff; font-family: sans-serif; }
        .card { background-color: #161623; border: 1px solid #252538; }
        .table { color: #ffffff; }
        th { color: #00adb5 !important; }
    </style>
</head>
<body>
    <div class="container mt-5">
        <div class="text-center mb-5">
            <h1 class="display-5 fw-bold text-info">🏆 Clasament Oficial</h1>
            <p class="text-muted">Actualizat live prin Discord 24/7 (Permanent)</p>
        </div>
        <div class="card shadow p-4">
            <table class="table table-hover align-middle">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Nume Jucător</th>
                        <th>Mod de Joc</th>
                        <th>Tier</th>
                    </tr>
                </thead>
                <tbody>
                    {% for j in lista_jucatori %}
                    <tr>
                        <td><strong>{{ loop.index }}</strong></td>
                        <td>{{ j[0] }}</td>
                        <td>
                            <span class="badge bg-secondary p-2">
                                {% if j[1].lower() == 'mace' %}
                                    🔨 Mace
                                {% elif j[1].lower() == 'cart' %}
                                    🛒 Cart
                                {% elif j[1].lower() == 'axe' %}
                                    🪓 Axe
                                {% elif j[1].lower() == 'sword' %}
                                    ⚔️ Sword
                                {% elif j[1].lower() == 'smp' %}
                                    🏡 SMP
                                {% elif j[1].lower() == 'uhc' %}
                                    🍏 UHC
                                {% elif j[1].lower() == 'vanilla' %}
                                    🪵 Vanilla
                                {% elif j[1].lower() == 'nethpot' or j[1].lower() == 'netherpot' %}
                                    🌋🧪 NethPot
                                {% elif j[1].lower() == 'diapot' or j[1].lower() == 'diampot' %}
                                    💎🧪 DiaPot
                                {% else %}
                                    🎮 {{ j[1] }}
                                {% endif %}
                            </span>
                        </td>
                        <td><span class="badge bg-warning text-dark fw-bold px-3 py-2">{{ j[2] }}</span></td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="4" class="text-center text-muted">Niciun jucător înregistrat. Folosește /tier pe Discord!</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""

@app.route('/')
def home():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        cursor.execute("SELECT nume, gamemode, tier FROM jucatori ORDER BY id DESC")
        jucatori = cursor.fetchall()
        conn.close()
    except Exception as e:
        print(f"Eroare citire DB: {e}")
        jucatori = []
    return render_template_string(HTML_TEMPLATE, lista_jucatori=jucatori)

def porneste_site():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)

# ==========================================
# 3. PORNIREA PARALELĂ (SITE + BOT)
# ==========================================
if __name__ == '__main__':
    threading.Thread(target=porneste_site, daemon=True).start()
    
    TOKEN_SECRET = os.environ.get("DISCORD_TOKEN")
    bot.run(TOKEN_SECRET)
    
