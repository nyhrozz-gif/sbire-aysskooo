import os, threading
from http.server import HTTPServer, BaseHTTPRequestHandler

class RenderHealth(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot Online")
    def log_message(self, *args):
        pass

def start_web():
    port = int(os.environ.get("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), RenderHealth)
    server.serve_forever()

threading.Thread(target=start_web, daemon=True).start()

import time, random, asyncio, datetime, requests, discord
from discord import app_commands
from discord.ext import commands, tasks
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = int(os.getenv("DISCORD_GUILD_ID", "0"))
TWITCH_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_SECRET = os.getenv("TWITCH_CLIENT_SECRET")
STREAMER = os.getenv("STREAMER_NAME", "aysskooo_")

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)
msg_history = {}
temp_vcs = set()
warnings_history = {}

RULES_CATEGORIES = {
    "insultes": {
        "words": ("fdp", "ntm", "salope", "pute", "connard", "enculé", "batard", "tg", "ferme ta gueule"),
        "article": "Article 1 — Respect et bienveillance (insultes ou manque de respect)"
    },
    "pub": {
        "words": ("discord.gg/", "https://discord.com", "bit.ly/", "tinyurl.", "twitch.tv/", "https://youtube.com@"),
        "article": "Article 3 — Pas de pub ni d'autopromotion sans accord"
    },
    "nsfw": {
        "words": ("porno", "porn", "nude", "nudes", "sexe", "sexuel", "branl", "suce", "bite", "chatte", "onlyfans", "mym", "xvideos", "xnxx"),
        "article": "Article 4 — Contenu approprié SFW (contenu sexuel ou +18 interdit)"
    }
}

async def handle_infraction(message, article_text):
    try:
        await message.delete()
    except Exception:
        pass
    now = time.time()
    uid = message.author.id
    valid_warns = [t for t in warnings_history.get(uid, []) if now - t < 86400]
    valid_warns.append(now)
    warnings_history[uid] = valid_warns
    count = len(valid_warns)

    rules_ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "règlement" in c.name, message.guild.channels)
    rules_mention = rules_ch.mention if rules_ch else "#règlement"
    log_ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "logs" in c.name, message.guild.channels)

    if count >= 3:
        try:
            await message.author.send(f"🔨 Tu as été **banni définitivement** de **{message.guild.name}** après **3 infractions en moins de 24h** (**{article_text}**).")
        except Exception:
            pass
        try:
            await message.guild.ban(message.author, reason=f"3 infractions en 24h ({article_text})", delete_message_seconds=86400)
            if log_ch:
                await log_ch.send(f"🔨 **BAN AUTO (3/3 en 24h)** : {message.author.mention} (`{uid}`) — **{article_text}**.")
        except Exception:
            pass
    else:
        try:
            await message.author.send(f"⚠️ **Avertissement ({count}/3)** sur **{message.guild.name}** — Consulte {rules_mention} : **{article_text}** *(expire dans 24h)*.")
        except Exception:
            pass
        if log_ch:
            await log_ch.send(f"🛡️ **Avertissement ({count}/3 — 24h)** pour {message.author.mention} dans {message.channel.mention} : **{article_text}**")

class AcceptRulesView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="✅ J'accepte le règlement", style=discord.ButtonStyle.success, custom_id="accept_rules")
    async def accept_rules(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = discord.utils.find(lambda r: "Communauté" in r.name, interaction.guild.roles)
        if not role:
            return await interaction.response.send_message("⚠️ Rôle introuvable.", ephemeral=True)
        if role in interaction.user.roles:
            return await interaction.response.send_message("✅ Tu as déjà validé le règlement !", ephemeral=True)
        await interaction.user.add_roles(role)
        await interaction.response.send_message("🎉 Règlement accepté ! Tu as maintenant accès à tout le serveur **Empire de Aysskooo_** 💜", ephemeral=True)


import io, json
from PIL import Image, ImageDraw, ImageFont

POINTS_FILE = "points_data.json"
active_bet = {"open": False, "question": "", "bets": {}}

def get_points(uid: int) -> int:
    if os.path.exists(POINTS_FILE):
        with open(POINTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get(str(uid), 500)
    return 500

def set_points(uid: int, amount: int):
    data = json.load(open(POINTS_FILE, "r", encoding="utf-8")) if os.path.exists(POINTS_FILE) else {}
    data[str(uid)] = max(0, amount)
    json.dump(data, open(POINTS_FILE, "w", encoding="utf-8"), indent=2)

def make_welcome_card(member: discord.Member, avatar_bytes: bytes) -> io.BytesIO:
    W, H = 800, 260
    img = Image.new("RGB", (W, H), (18, 18, 24))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 8], fill=(139, 92, 246))
    draw.rectangle([0, H - 8, W, H], fill=(139, 92, 246))
    draw.ellipse([36, 36, 224, 224], fill=(139, 92, 246))
    av = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((176, 176))
    mask = Image.new("L", (176, 176), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 176, 176), fill=255)
    img.paste(av, (42, 42), mask)
    try:
        f_big = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
        f_med = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 24)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    except Exception:
        f_big = f_med = f_sub = ImageFont.load_default()
    draw.text((255, 55), "BIENVENUE DANS L'EMPIRE", fill=(196, 181, 253), font=f_med)
    draw.text((255, 102), member.display_name[:22], fill=(255, 255, 255), font=f_big)
    draw.text((255, 162), f"Membre #{member.guild.member_count}  •  Toutes les notifs activées !", fill=(161, 161, 170), font=f_sub)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

class RoleMenuView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    async def toggle_notif(self, interaction: discord.Interaction, keyword: str):
        role = discord.utils.find(lambda r: keyword in r.name, interaction.guild.roles)
        if not role:
            return await interaction.response.send_message("⚠️ Rôle introuvable.", ephemeral=True)
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"🔕 Notification **{role.name}** désactivée. (Reclique pour la réactiver)", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"🔔 Notification **{role.name}** réactivée !", ephemeral=True)

    @discord.ui.button(label="🔕 Désactiver / Activer Notif Live", style=discord.ButtonStyle.danger, custom_id="role_live")
    async def btn_live(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_notif(interaction, "Notif Live")

    @discord.ui.button(label="🔕 Désactiver / Activer Notif TikTok", style=discord.ButtonStyle.primary, custom_id="role_tiktok")
    async def btn_tiktok(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_notif(interaction, "Notif TikTok")

    @discord.ui.button(label="🔕 Désactiver / Activer Notif YouTube", style=discord.ButtonStyle.secondary, custom_id="role_youtube")
    async def btn_youtube(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_notif(interaction, "Notif YouTube")

class PersonalizeSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Je viens de Twitch", value="Team Twitch", emoji="🟣", description="Badge Team Twitch sur ton profil"),
            discord.SelectOption(label="Je viens de TikTok", value="Team TikTok", emoji="🎵", description="Badge Team TikTok sur ton profil"),
            discord.SelectOption(label="Je viens de YouTube", value="Team YouTube", emoji="▶️", description="Badge Team YouTube sur ton profil")
        ]
        super().__init__(placeholder="✨ Choisis d'où tu connais Aysskooo_ (multi-choix)...", min_values=1, max_values=3, options=options, custom_id="perso_select")

    async def callback(self, interaction: discord.Interaction):
        added = []
        for val in self.values:
            r = discord.utils.find(lambda x: val in x.name, interaction.guild.roles)
            if r and r not in interaction.user.roles:
                await interaction.user.add_roles(r)
                added.append(r.name)
        await interaction.response.send_message(f"✨ Profil personnalisé ! Badge(s) ajouté(s) : **{', '.join(added) if added else 'Déjà équipés'}**", ephemeral=True)

class PersonalizeView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(PersonalizeSelect())
class EventJoinView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🎟️ Participer au Live Communautaire", style=discord.ButtonStyle.success, custom_id="join_event")
    async def join_event(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = discord.utils.find(lambda r: "Participant Live" in r.name, interaction.guild.roles)
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message("❌ Désinscrit.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message("✅ Inscrit !", ephemeral=True)

class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🔒 Fermer le ticket", style=discord.ButtonStyle.danger, custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Fermeture...", ephemeral=True)
        await asyncio.sleep(3)
        await interaction.channel.delete()

class OpenTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🎫 Ouvrir un ticket", style=discord.ButtonStyle.primary, custom_id="open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        g = interaction.guild
        mod = discord.utils.find(lambda r: "Modérateur" in r.name or "Administrateur" in r.name, g.roles)
        ow = {g.default_role: discord.PermissionOverwrite(read_messages=False), interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True), g.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)}
        if mod: ow[mod] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
        ch = await g.create_text_channel(name=f"ticket-{interaction.user.name[:15]}", category=interaction.channel.category, overwrites=ow)
        await interaction.response.send_message(f"✅ Ticket créé : {ch.mention}", ephemeral=True)
        await ch.send(embed=discord.Embed(title="🎫 Support — Aysskooo_", description=f"Bonjour {interaction.user.mention}, explique ta demande ici.", color=0x8B5CF6), view=CloseTicketView())

@bot.tree.command(name="annonce_live", description="[MODO] Publier une annonce de live (Twitch / TikTok / YT)")
@app_commands.default_permissions(manage_messages=True)
async def slash_annonce_live(interaction: discord.Interaction, titre: str, jeu: str):
    ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "notifications-live" in c.name, interaction.guild.channels)
    role = discord.utils.find(lambda r: "Notif Live" in r.name, interaction.guild.roles)
    if ch:
        e = discord.Embed(title=f"🔴 {STREAMER.upper()} EST EN LIVE !", description=f"**{titre}**\n🎮 Catégorie : **{jeu}**\n👉 https://twitch.tv{STREAMER}", color=0x9146FF)
        await ch.send(content=role.mention if role else "@everyone", embed=e)
    await interaction.response.send_message("✅ Annonce live envoyée !", ephemeral=True)

@bot.tree.command(name="annonce_tiktok", description="[MODO] Publier un nouveau TikTok")
@app_commands.default_permissions(manage_messages=True)
async def slash_annonce_tiktok(interaction: discord.Interaction, titre: str, lien: str):
    ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "annonces-tiktok" in c.name, interaction.guild.channels)
    role = discord.utils.find(lambda r: "Notif TikTok" in r.name, interaction.guild.roles)
    if ch:
        e = discord.Embed(title="🎵 Nouveau TikTok en ligne !", description=f"**{titre}**\n👉 {lien}", color=0x00F2FE)
        await ch.send(content=role.mention if role else "", embed=e)
    await interaction.response.send_message("✅ TikTok envoyé !", ephemeral=True)

@bot.tree.command(name="annonce_youtube", description="[MODO] Publier une nouvelle vidéo YouTube")
@app_commands.default_permissions(manage_messages=True)
async def slash_annonce_youtube(interaction: discord.Interaction, titre: str, lien: str):
    ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "annonces-youtube" in c.name, interaction.guild.channels)
    role = discord.utils.find(lambda r: "Notif YouTube" in r.name, interaction.guild.roles)
    if ch:
        e = discord.Embed(title="▶️ Nouvelle vidéo YouTube !", description=f"**{titre}**\n👉 {lien}", color=0xFF0000)
        await ch.send(content=role.mention if role else "", embed=e)
    await interaction.response.send_message("✅ Vidéo YouTube envoyée !", ephemeral=True)

@bot.tree.command(name="clear", description="[MODO] Supprimer des messages")
@app_commands.default_permissions(manage_messages=True)
async def slash_clear(interaction: discord.Interaction, nombre: int = 5):
    await interaction.response.defer(ephemeral=True)
    d = await interaction.channel.purge(limit=nombre)
    await interaction.followup.send(f"🧹 {len(d)} messages supprimés.", ephemeral=True)

@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.CustomActivity(name="👑 Sert loyalement L'Empereur Aysskooo_"))
    for v in (AcceptRulesView(), RoleMenuView(), PersonalizeView(), EventJoinView(), OpenTicketView(), CloseTicketView()):
        bot.add_view(v)
    go = discord.Object(id=GUILD_ID)
    bot.tree.copy_global_to(guild=go)
    await bot.tree.sync(guild=go)

    g = bot.get_guild(GUILD_ID)
    if g:
        # Met à jour le panneau des rôles pour indiquer que les notifs sont activées par défaut
        rch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "rôles" in c.name, g.channels)
        if rch:
            async for m in rch.history(limit=5):
                if m.author == bot.user and m.components:
                    await m.delete()
            e = discord.Embed(title="🔔 Gestion de tes Notifications — Aysskooo_", description="Tes alertes **Live (Twitch/TikTok/YT)**, **TikTok** et **YouTube** sont **activées automatiquement** à ton arrivée !\n\nClique sur un bouton ci-dessous si tu souhaites **désactiver** (ou réactiver) une notification :", color=0x8B5CF6)
            await rch.send(embed=e, view=RoleMenuView())

        # Poste le panneau de personnalisation d'expérience
        pch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "personnalisation" in c.name, g.channels)
        if pch:
            pmsgs = [m async for m in pch.history(limit=5)]
            if not any(m.author == bot.user for m in pmsgs):
                e = discord.Embed(title="✨ Personnalise ton expérience — Empire de Aysskooo_", description="Dis-nous sur quelles plateformes tu suis **Aysskooo_** pour obtenir tes badges exclusifs sur ton profil :", color=0x8B5CF6)
                await pch.send(embed=e, view=PersonalizeView())

@bot.event
async def on_member_join(member):
    # Attribue automatiquement toutes les notifications dès l'arrivée !
    for kw in ("Notif Live", "Notif TikTok", "Notif YouTube"):
        r = discord.utils.find(lambda x: kw in x.name, member.guild.roles)
        if r:
            try: await member.add_roles(r)
            except Exception: pass

    gen_ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "général" in c.name, member.guild.channels)
    if gen_ch:
        try:
            av = await member.display_avatar.read()
            card = make_welcome_card(member, av)
            await gen_ch.send(content=f"👋 Bienvenue {member.mention} ! Tes notifications **Live, TikTok et YouTube** ont été activées automatiquement 💜", file=discord.File(card, filename="bienvenue.png"))
        except Exception:
            await gen_ch.send(f"👋 Bienvenue {member.mention} sur l'**Empire de Aysskooo_** 💜")

@bot.event
async def on_voice_state_update(member, before, after):
    if after.channel and "créer ton vocal" in after.channel.name.lower():
        vc = await member.guild.create_voice_channel(name=f"🔊・Vocal de {member.display_name[:15]}", category=after.channel.category)
        temp_vcs.add(vc.id); await member.move_to(vc)
    if before.channel and ("Vocal de " in before.channel.name or before.channel.id in temp_vcs) and len(before.channel.members) == 0:
        temp_vcs.discard(before.channel.id); await before.channel.delete()

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild: return
    if not message.author.guild_permissions.manage_messages:
        for cat in RULES_CATEGORIES.values():
            if any(w in message.content.lower() for w in cat["words"]): return await handle_infraction(message, cat["article"])
        now, uid = time.time(), message.author.id
        hist = [t for t in msg_history.get(uid, []) if now - t < 5.0] + [now]
        msg_history[uid] = hist
        if len(hist) >= 5: return await handle_infraction(message, "Article 2 — Pas de spam")


# --- 1. SURVEILLANCE LIVE TWITCH AUTO + RECAP FIN DE LIVE ---
live_state = {"is_live": False, "start_time": None, "peak_viewers": 0, "title": "", "game": ""}

@tasks.loop(minutes=5)
async def update_stats():
    guild = bot.get_guild(GUILD_ID)
    if not guild: return
    m_vc = discord.utils.find(lambda c: isinstance(c, discord.VoiceChannel) and "Membres :" in c.name, guild.channels)
    if m_vc and m_vc.name != f"👥・Membres : {guild.member_count}":
        try: await m_vc.edit(name=f"👥・Membres : {guild.member_count}")
        except Exception: pass

@tasks.loop(minutes=2)
async def auto_twitch_tracker():
    guild = bot.get_guild(GUILD_ID)
    if not guild or not TWITCH_ID or not TWITCH_SECRET:
        return
    try:
        r = requests.post("https://" + "id.twitch.tv/oauth2/token", params={
            "client_id": TWITCH_ID, "client_secret": TWITCH_SECRET, "grant_type": "client_credentials"
        }, timeout=10).json()
        token = r.get("access_token")
        if not token:
            return
        s = requests.get("https://" + "api.twitch.tv/helix/streams", params={"user_login": STREAMER}, headers={
            "Client-ID": TWITCH_ID, "Authorization": f"Bearer {token}"
        }, timeout=10).json()
        data = s.get("data", [])

        if data:
            stream = data[0]
            viewers = stream.get("viewer_count", 0)
            title = stream.get("title", "Live Twitch")
            game = stream.get("game_name", "Just Chatting")

            if not live_state["is_live"]:
                live_state["is_live"] = True
                live_state["start_time"] = time.time()
                live_state["peak_viewers"] = viewers
                live_state["title"] = title
                live_state["game"] = game

                notif_ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "notifications-live" in c.name, guild.channels)
                role = discord.utils.find(lambda r: "Notif Live" in r.name, guild.roles)
                if notif_ch:
                    thumb = stream.get("thumbnail_url", "").replace("{width}", "1280").replace("{height}", "720") + f"?t={int(time.time())}"
                    embed = discord.Embed(
                        title=f"🔴 {STREAMER.upper()} VIENT DE LANCER SON LIVE !",
                        description=f"**{title}**\n🎮 Catégorie : **{game}**\n👉 https://twitch.tv{STREAMER}",
                        color=0x9146FF
                    )
                    if thumb.startswith("http"):
                        embed.set_image(url=thumb)
                    await notif_ch.send(content=role.mention if role else "@everyone", embed=embed)
            else:
                if viewers > live_state["peak_viewers"]:
                    live_state["peak_viewers"] = viewers
                live_state["title"] = title
                live_state["game"] = game
        else:
            if live_state["is_live"]:
                duration_s = int(time.time() - (live_state["start_time"] or time.time()))
                hrs, rem = divmod(duration_s, 3600)
                mins, _ = divmod(rem, 60)
                rep_ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "rapports-quotidiens" in c.name, guild.channels)
                if rep_ch:
                    embed = discord.Embed(title="📊 Récapitulatif de Fin de Live", color=0x8B5CF6, timestamp=datetime.datetime.now(datetime.timezone.utc))
                    embed.add_field(name="Titre", value=live_state["title"], inline=False)
                    embed.add_field(name="Catégorie", value=live_state["game"], inline=True)
                    embed.add_field(name="Durée", value=f"{hrs}h {mins:02d}m", inline=True)
                    embed.add_field(name="Pic de Viewers", value=f"👀 {live_state['peak_viewers']}", inline=True)
                    await rep_ch.send(embed=embed)
                live_state["is_live"] = False
    except Exception:
        pass

# --- 2. MINI-JEU /DUEL PIERRE-FEUILLE-CISEAUX ---
class DuelView(discord.ui.View):
    def __init__(self, p1: discord.Member, p2: discord.Member, mise: int):
        super().__init__(timeout=60)
        self.p1 = p1
        self.p2 = p2
        self.mise = mise
        self.choices = {}

    async def pick(self, interaction: discord.Interaction, move: str):
        uid = interaction.user.id
        if uid not in (self.p1.id, self.p2.id):
            return await interaction.response.send_message("❌ Ce duel ne te concerne pas !", ephemeral=True)
        if uid in self.choices:
            return await interaction.response.send_message(f"⚠️ Tu as déjà choisi **{self.choices[uid]}** !", ephemeral=True)

        self.choices[uid] = move
        if len(self.choices) < 2:
            return await interaction.response.send_message(f"✅ Choix verrouillé (**{move}**). En attente de l'adversaire...", ephemeral=True)

        m1, m2 = self.choices[self.p1.id], self.choices[self.p2.id]
        wins = {("Pierre", "Ciseaux"), ("Feuille", "Pierre"), ("Ciseaux", "Feuille")}
        if m1 == m2:
            res_txt = f"🤝 **Égalité !** Les deux ont joué **{m1}**. Personne ne perd ses **{self.mise} pts**."
        elif (m1, m2) in wins:
            set_points(self.p1.id, get_points(self.p1.id) + self.mise)
            set_points(self.p2.id, get_points(self.p2.id) - self.mise)
            res_txt = f"🏆 **{self.p1.display_name}** ({m1}) bat **{self.p2.display_name}** ({m2}) et remporte **{self.mise} points** !"
        else:
            set_points(self.p2.id, get_points(self.p2.id) + self.mise)
            set_points(self.p1.id, get_points(self.p1.id) - self.mise)
            res_txt = f"🏆 **{self.p2.display_name}** ({m2}) bat **{self.p1.display_name}** ({m1}) et remporte **{self.mise} points** !"

        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content=res_txt, view=self)

    @discord.ui.button(label="🪨 Pierre", style=discord.ButtonStyle.secondary)
    async def btn_pierre(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.pick(interaction, "Pierre")

    @discord.ui.button(label="📄 Feuille", style=discord.ButtonStyle.secondary)
    async def btn_feuille(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.pick(interaction, "Feuille")

    @discord.ui.button(label="✂️ Ciseaux", style=discord.ButtonStyle.secondary)
    async def btn_ciseaux(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.pick(interaction, "Ciseaux")

@bot.tree.command(name="duel", description="Défier un membre au Pierre-Feuille-Ciseaux pour des points !")
async def slash_duel(interaction: discord.Interaction, adversaire: discord.Member, mise: int = 100):
    if adversaire.bot or adversaire.id == interaction.user.id:
        return await interaction.response.send_message("⚠️ Choisis un autre membre valide.", ephemeral=True)
    if mise < 10:
        return await interaction.response.send_message("⚠️ La mise minimale est de 10 points.", ephemeral=True)
    if get_points(interaction.user.id) < mise or get_points(adversaire.id) < mise:
        return await interaction.response.send_message("❌ L'un des deux joueurs n'a pas assez de points pour cette mise !", ephemeral=True)

    await interaction.response.send_message(
        f"⚔️ **DUEL IMPÉRIAL !** {interaction.user.mention} défie {adversaire.mention} pour **{mise} points** !\nChoisissez votre coup en secret ci-dessous :",
        view=DuelView(interaction.user, adversaire, mise)
    )

@bot.event
async def setup_hook():
    if not auto_twitch_tracker.is_running():
        auto_twitch_tracker.start()
    if not update_stats.is_running(): update_stats.start()


# --- 3. ECONOMIE AVANCEE : /DAILY, /TOP ET /BOUTIQUE ---
daily_claims = {}

@bot.tree.command(name="daily", description="Réclame ta récompense quotidienne de +150 points !")
async def slash_daily(interaction: discord.Interaction):
    uid = interaction.user.id
    now = time.time()
    last = daily_claims.get(uid, 0)
    if now - last < 86400:
        rem = int(86400 - (now - last))
        hrs, r = divmod(rem, 3600)
        mins, _ = divmod(r, 60)
        return await interaction.response.send_message(f"⏳ Tu as déjà récupéré ton bonus aujourd'hui ! Reviens dans **{hrs}h {mins:02d}m**.", ephemeral=True)

    daily_claims[uid] = now
    new_bal = get_points(uid) + 150
    set_points(uid, new_bal)
    await interaction.response.send_message(f"🎁 **Bonus quotidien récupéré (+150 pts) !** Ton nouveau solde est de **{new_bal} points** 🪙", ephemeral=True)

@bot.tree.command(name="top", description="Affiche le classement des 10 membres les plus riches du serveur")
async def slash_top(interaction: discord.Interaction):
    if not os.path.exists(POINTS_FILE):
        return await interaction.response.send_message("📊 Aucun classement disponible pour le moment.", ephemeral=True)
    with open(POINTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    sorted_users = sorted(data.items(), key=lambda x: x[1], reverse=True)[:10]
    medals = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
    lines = []
    for i, (uid, pts) in enumerate(sorted_users):
        m = interaction.guild.get_member(int(uid))
        name = m.display_name if m else f"Membre ({uid[:6]})"
        lines.append(f"{medals[i]} **{name}** — `{pts} pts`")
    embed = discord.Embed(title="🏆 Classement Impérial des Points", description="\n".join(lines) if lines else "Vide", color=0xF59E0B)
    await interaction.response.send_message(embed=embed)

class ShopView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)

    @discord.ui.button(label="💎 Grade VIP (1 500 pts)", style=discord.ButtonStyle.primary)
    async def buy_vip(self, interaction: discord.Interaction, button: discord.ui.Button):
        bal = get_points(interaction.user.id)
        if bal < 1500:
            return await interaction.response.send_message(f"❌ Il te manque **{1500 - bal} points** pour acheter le grade VIP !", ephemeral=True)
        role = discord.utils.find(lambda r: "VIP" in r.name, interaction.guild.roles)
        if not role:
            return await interaction.response.send_message("⚠️ Rôle VIP introuvable.", ephemeral=True)
        if role in interaction.user.roles:
            return await interaction.response.send_message("💎 Tu possèdes déjà le grade VIP !", ephemeral=True)
        set_points(interaction.user.id, bal - 1500)
        await interaction.user.add_roles(role)
        await interaction.response.send_message(f"🎉 Félicitations ! Tu as débloqué le grade **{role.name}** affiché en haut du serveur !", ephemeral=True)

    @discord.ui.button(label="🎟️ Pass Prioritaire Concept (1 000 pts)", style=discord.ButtonStyle.success)
    async def buy_game(self, interaction: discord.Interaction, button: discord.ui.Button):
        bal = get_points(interaction.user.id)
        if bal < 1000:
            return await interaction.response.send_message(f"❌ Il te manque **{1000 - bal} points** !", ephemeral=True)
        set_points(interaction.user.id, bal - 1000)
        val_vc = discord.utils.find(lambda c: isinstance(c, discord.VoiceChannel) and "Validés" in c.name, interaction.guild.channels)
        if val_vc and interaction.user.voice:
            try: await interaction.user.move_to(val_vc)
            except Exception: pass
        log_ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "logs" in c.name, interaction.guild.channels)
        if log_ch:
            await log_ch.send(f"🎟️ **ACHAT BOUTIQUE :** {interaction.user.mention} a dépensé **1 000 pts** pour **passer PRIORITAIRE dans un concept en live** !")
        await interaction.response.send_message("✅ Ticket validé ! **Aysskooo_** a été notifié de ton bonus *Pass Prioritaire Concept* 🎮", ephemeral=True)

@bot.tree.command(name="boutique", description="Échange tes points contre des récompenses exclusives !")
async def slash_boutique(interaction: discord.Interaction):
    bal = get_points(interaction.user.id)
    embed = discord.Embed(
        title="🛒 Boutique de l'Empire — Aysskooo_",
        description=f"Ton solde actuel : **{bal} points** 🪙\n\nClique sur une récompense ci-dessous pour l'obtenir immédiatement :",
        color=0x8B5CF6
    )
    embed.add_field(name="💎 Grade VIP (1 500 pts)", value="Débloque instantanément le rôle **💎・VIP** affiché tout en haut de la liste des membres.", inline=False)
    embed.add_field(name="🎟️ Pass Prioritaire Concept (1 000 pts)", value="Passe devant la file d'attente pour participer directement aux concepts en live !", inline=False)
    await interaction.response.send_message(embed=embed, view=ShopView(), ephemeral=True)


@bot.tree.command(name="warn", description="[MODO] Envoyer un avertissement officiel à un membre")
@app_commands.default_permissions(manage_messages=True)
async def slash_warn(interaction: discord.Interaction, membre: discord.Member, raison: str):
    if membre.bot or membre.guild_permissions.manage_messages:
        return await interaction.response.send_message("⚠️ Impossible d'avertir un membre du staff ou un bot.", ephemeral=True)

    now = time.time()
    uid = membre.id
    valid_warns = [t for t in warnings_history.get(uid, []) if now - t < 86400]
    valid_warns.append(now)
    warnings_history[uid] = valid_warns
    count = len(valid_warns)

    log_ch = discord.utils.find(lambda c: isinstance(c, discord.TextChannel) and "logs" in c.name, interaction.guild.channels)

    if count >= 3:
        try:
            await membre.send(f"🔨 Tu as été **banni définitivement** du serveur **{interaction.guild.name}** après **3 avertissements en 24h**.\nDernier motif : **{raison}**.")
        except Exception:
            pass
        await interaction.guild.ban(membre, reason=f"3 avertissements en 24h ({raison})")
        if log_ch:
            await log_ch.send(f"🔨 **BAN AUTO (3/3)** : {membre.mention} banni suite à un `/warn` de {interaction.user.mention} (**{raison}**).")
        await interaction.response.send_message(f"🔨 **{membre.display_name}** a atteint **3/3 avertissements** et a été banni automatiquement.", ephemeral=True)
    else:
        try:
            await membre.send(
                f"⚠️ **Avertissement officiel ({count}/3)** sur le serveur **{interaction.guild.name}** :\n"
                f"📌 **Motif :** {raison}\n\n"
                f"Merci de respecter le règlement. Au **3ᵉ avertissement sous 24h**, tu seras banni automatiquement."
            )
        except Exception:
            pass
        if log_ch:
            await log_ch.send(f"🛡️ **Warn manuel ({count}/3)** attribué à {membre.mention} par {interaction.user.mention} : **{raison}**")
        await interaction.response.send_message(f"✅ Avertissement officiel (**{count}/3**) envoyé en privé à {membre.mention}.", ephemeral=True)



# --- SYNCHRONISATION INSTANTANEE DU COMPTEUR MEMBRES ---
async def refresh_member_counter(guild: discord.Guild):
    if not guild:
        return
    m_vc = discord.utils.find(lambda c: isinstance(c, discord.VoiceChannel) and "Membres :" in c.name, guild.channels)
    if m_vc:
        humans = sum(1 for m in guild.members if not m.bot)
        target = f"👥・Membres : {humans}"
        if m_vc.name != target:
            try:
                await m_vc.edit(name=target)
            except Exception:
                pass

@tasks.loop(minutes=5)
async def periodic_member_sync():
    guild = bot.get_guild(GUILD_ID)
    if guild:
        await refresh_member_counter(guild)

@bot.event
async def on_member_remove(member):
    await refresh_member_counter(member.guild)

@bot.event
async def setup_hook():
    if not auto_twitch_tracker.is_running():
        auto_twitch_tracker.start()
    if not periodic_member_sync.is_running():
        periodic_member_sync.start()

bot.run(TOKEN)



