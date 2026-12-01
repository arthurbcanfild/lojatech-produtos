"""Módulos do plano Pro: voz temporária, níveis, verificação, moderação automática, logs detalhados,
recrutamento, bate-ponto, sugestões e aviso de vídeo novo no YouTube.

Entra no bot como um Cog (bot.add_cog(Pro(...))). As regras ficam em funções puras no topo, para testar sem Discord.
Tudo é guardado no mesmo dados.json do bot, por servidor. O XP é salvo em lote a cada minuto.
"""
import random
import re
import time
import xml.etree.ElementTree as ET
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks

COR = 0x5865F2
ADMIN = discord.Permissions(administrator=True)
DIA = 86400
SO_PRO = "Este recurso é do plano Pro do bot. Um administrador ativa com `/ativar` e um código Pro."


# ===================== regras (funções puras) =====================

def xp_para_subir(nivel: int) -> int:
    """XP necessário para sair do nível `nivel` e chegar no próximo."""
    return 5 * nivel * nivel + 50 * nivel + 100


def nivel_de(xp: int):
    """Devolve (nível, xp dentro do nível, xp que o nível pede)."""
    nivel = 0
    while xp >= xp_para_subir(nivel):
        xp -= xp_para_subir(nivel)
        nivel += 1
    return nivel, xp, xp_para_subir(nivel)


def ganhar_xp(registro: dict, agora: float, ganho: int, espera: int = 60):
    """Soma XP respeitando 1 ganho por minuto. Devolve None (em espera), 0 (ganhou) ou o nível novo (subiu)."""
    if agora - registro.get("ult", 0) < espera:
        return None
    antes = nivel_de(registro.get("xp", 0))[0]
    registro["xp"] = registro.get("xp", 0) + ganho
    registro["ult"] = agora
    depois = nivel_de(registro["xp"])[0]
    return depois if depois > antes else 0


RE_CONVITE = re.compile(r"(discord\.gg|discord(?:app)?\.com/invite|dsc\.gg)/\S+", re.I)
RE_LINK = re.compile(r"https?://\S+|\bwww\.\S+\.\S+", re.I)


def maiusculas_demais(texto: str, minimo: int = 12, proporcao: float = 0.7) -> bool:
    letras = [c for c in texto if c.isalpha()]
    return len(letras) >= minimo and sum(c.isupper() for c in letras) / len(letras) >= proporcao


def motivo_automod(texto: str, conf: dict):
    """Diz por que a mensagem deve ser apagada (ou None). conf: convites, links, maiusculas (bool)."""
    if conf.get("convites") and RE_CONVITE.search(texto):
        return "convite de outro servidor"
    if conf.get("links") and RE_LINK.search(texto):
        return "link"
    if conf.get("maiusculas") and maiusculas_demais(texto):
        return "excesso de maiúsculas"
    return None


class Janela:
    """Conta mensagens por pessoa numa janela curta, para detectar spam."""

    def __init__(self, limite=5, segundos=6):
        self.limite, self.segundos, self.reg = limite, segundos, {}

    def registrar(self, chave, agora: float) -> bool:
        recentes = [t for t in self.reg.get(chave, []) if agora - t < self.segundos]
        recentes.append(agora)
        self.reg[chave] = recentes
        return len(recentes) > self.limite


RE_CANAL_YT = re.compile(r"^UC[\w-]{22}$")
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def ler_feed(xml_texto: str):
    """Lê o feed público do YouTube e devolve os vídeos, do mais novo para o mais antigo."""
    raiz = ET.fromstring(xml_texto)
    videos = []
    for e in raiz.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", default="", namespaces=NS)
        titulo = e.findtext("a:title", default="", namespaces=NS)
        link = e.find("a:link", NS)
        if vid:
            videos.append({"id": vid, "titulo": titulo,
                           "link": link.get("href") if link is not None else f"https://youtu.be/{vid}"})
    return videos


def videos_novos(videos, ultimo_id):
    """Vídeos mais novos que o último avisado, do mais antigo para o mais novo. Sem histórico, não avisa nada."""
    if not ultimo_id or not videos:
        return []
    novos = []
    for v in videos:
        if v["id"] == ultimo_id:
            break
        novos.append(v)
    else:
        return videos[:1]  # o último avisado saiu do feed: avisa só o mais novo, sem inundar o canal
    return list(reversed(novos))


def segundos_no_periodo(sessoes, aberto, inicio: float, agora: float) -> float:
    """Soma o tempo em serviço dentro de [inicio, agora]. aberto = início de um turno ainda não fechado."""
    total = 0.0
    for ini, fim in sessoes:
        total += max(0.0, min(fim, agora) - max(ini, inicio))
    if aberto:
        total += max(0.0, agora - max(aberto, inicio))
    return total


def ler_perguntas(texto: str):
    """'Nome no jogo; Idade; Por que quer entrar' -> até 5 perguntas de até 45 letras (limite do Discord)."""
    perguntas = [p.strip()[:45] for p in (texto or "").split(";") if p.strip()]
    if not perguntas:
        raise ValueError("Escreva pelo menos uma pergunta. Separe as perguntas com ponto e vírgula (;).")
    return perguntas[:5]


def horas_texto(segundos: float) -> str:
    h, m = divmod(int(segundos // 60), 60)
    return f"{h}h{m:02d}"


# ===================== botões que sobrevivem a reinício =====================

PRO = None  # a instância do Cog; os botões usam para ler os dados


async def bloquear_sem_pro(interaction) -> bool:
    if PRO and PRO.pro_ativo(interaction.guild_id):
        return False
    await interaction.response.send_message(SO_PRO, ephemeral=True)
    return True


class BotaoVerificar(discord.ui.DynamicItem[discord.ui.Button], template=r"verif:(?P<cargo>\d+)"):
    def __init__(self, cargo_id: int):
        super().__init__(discord.ui.Button(label="Verificar", emoji="✅", style=discord.ButtonStyle.success,
                                           custom_id=f"verif:{cargo_id}"))
        self.cargo_id = cargo_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["cargo"]))

    async def callback(self, interaction: discord.Interaction):
        if await bloquear_sem_pro(interaction):
            return
        cargo = interaction.guild.get_role(self.cargo_id)
        if cargo is None:
            return await interaction.response.send_message("O cargo de verificado não existe mais.", ephemeral=True)
        if cargo in interaction.user.roles:
            return await interaction.response.send_message("Você já está verificado.", ephemeral=True)
        try:
            await interaction.user.add_roles(cargo, reason="Verificação")
        except discord.Forbidden:
            return await interaction.response.send_message(
                "Não consegui dar o cargo: o cargo do bot precisa ficar acima dele.", ephemeral=True)
        await interaction.response.send_message("Verificado. Bem-vindo(a)!", ephemeral=True)


class FormCandidatura(discord.ui.Modal):
    def __init__(self, form_id: str, form: dict):
        super().__init__(title=(form.get("titulo") or "Candidatura")[:45], timeout=600)
        self.form_id, self.form = form_id, form
        self.campos = []
        for i, p in enumerate(form["perguntas"]):
            campo = discord.ui.TextInput(label=p, style=discord.TextStyle.paragraph if i else discord.TextStyle.short,
                                         max_length=400 if i else 100, required=True)
            self.add_item(campo)
            self.campos.append(campo)

    async def on_submit(self, interaction: discord.Interaction):
        canal = interaction.guild.get_channel(self.form["avaliacao"])
        if canal is None:
            return await interaction.response.send_message("O canal de avaliação não existe mais. Avise a staff.",
                                                           ephemeral=True)
        embed = discord.Embed(title=f"Candidatura: {interaction.user.display_name}", color=COR,
                              description=f"{interaction.user.mention} (conta criada <t:{int(interaction.user.created_at.timestamp())}:R>)")
        for p, c in zip(self.form["perguntas"], self.campos):
            embed.add_field(name=p, value=c.value[:1024] or "-", inline=False)
        view = discord.ui.View(timeout=None)
        view.add_item(BotaoAvaliar("ok", self.form_id, interaction.user.id))
        view.add_item(BotaoAvaliar("no", self.form_id, interaction.user.id))
        await canal.send(embed=embed, view=view)
        await interaction.response.send_message("Candidatura enviada. A equipe vai avaliar.", ephemeral=True)


class BotaoCandidatar(discord.ui.DynamicItem[discord.ui.Button], template=r"recr:(?P<form>\d+)"):
    def __init__(self, form_id: int):
        super().__init__(discord.ui.Button(label="Candidatar-se", emoji="📝", style=discord.ButtonStyle.primary,
                                           custom_id=f"recr:{form_id}"))
        self.form_id = form_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["form"]))

    async def callback(self, interaction: discord.Interaction):
        if await bloquear_sem_pro(interaction):
            return
        form = PRO.dados["formularios"].get(str(self.form_id)) if PRO else None
        if not form:
            return await interaction.response.send_message("Esse formulário foi removido.", ephemeral=True)
        await interaction.response.send_modal(FormCandidatura(str(self.form_id), form))


class BotaoAvaliar(discord.ui.DynamicItem[discord.ui.Button],
                   template=r"recr(?P<acao>ok|no):(?P<form>\d+):(?P<user>\d+)"):
    def __init__(self, acao: str, form_id, user_id: int):
        aprovar = acao == "ok"
        super().__init__(discord.ui.Button(label="Aprovar" if aprovar else "Recusar",
                                           style=discord.ButtonStyle.success if aprovar else discord.ButtonStyle.danger,
                                           custom_id=f"recr{acao}:{form_id}:{user_id}"))
        self.acao, self.form_id, self.user_id = acao, str(form_id), int(user_id)

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(match["acao"], match["form"], int(match["user"]))

    async def callback(self, interaction: discord.Interaction):
        if await bloquear_sem_pro(interaction):
            return
        if not interaction.user.guild_permissions.manage_roles:
            return await interaction.response.send_message("Só quem pode gerenciar cargos avalia candidaturas.",
                                                           ephemeral=True)
        form = PRO.dados["formularios"].get(self.form_id, {})
        membro = interaction.guild.get_member(self.user_id)
        resultado = "aprovada" if self.acao == "ok" else "recusada"
        if self.acao == "ok" and membro:
            cargo = interaction.guild.get_role(form.get("cargo", 0))
            try:
                if cargo:
                    await membro.add_roles(cargo, reason=f"Candidatura aprovada por {interaction.user}")
            except discord.Forbidden:
                return await interaction.response.send_message(
                    "Não consegui dar o cargo: o cargo do bot precisa ficar acima dele.", ephemeral=True)
        embed = interaction.message.embeds[0] if interaction.message and interaction.message.embeds else discord.Embed()
        embed.color = 0x57F287 if self.acao == "ok" else 0xED4245
        embed.set_footer(text=f"Candidatura {resultado} por {interaction.user.display_name}")
        await interaction.response.edit_message(embed=embed, view=None)
        if membro:
            try:
                await membro.send(f"Sua candidatura em **{interaction.guild.name}** foi {resultado}.")
            except discord.HTTPException:
                pass


class BotaoPonto(discord.ui.DynamicItem[discord.ui.Button], template=r"ponto:(?P<acao>in|out)"):
    def __init__(self, acao: str):
        entrar = acao == "in"
        super().__init__(discord.ui.Button(label="Entrar em serviço" if entrar else "Sair de serviço",
                                           emoji="🟢" if entrar else "🔴",
                                           style=discord.ButtonStyle.success if entrar else discord.ButtonStyle.secondary,
                                           custom_id=f"ponto:{acao}"))
        self.acao = acao

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(match["acao"])

    async def callback(self, interaction: discord.Interaction):
        if await bloquear_sem_pro(interaction):
            return
        msg = PRO.bater_ponto(interaction.guild_id, interaction.user.id, self.acao == "in", time.time())
        await interaction.response.send_message(msg, ephemeral=True)
        await PRO.registrar_log(interaction.guild, f"🕒 {interaction.user.mention}: {msg}")


DINAMICOS = (BotaoVerificar, BotaoCandidatar, BotaoAvaliar, BotaoPonto)


# ===================== o Cog =====================

class Pro(commands.Cog):
    def __init__(self, bot, dados, salvar, cfg, pro_ativo, registrar_log, rng=None):
        global PRO
        self.bot, self.dados, self.salvar, self.cfg = bot, dados, salvar, cfg
        self.pro_ativo, self.registrar_log = pro_ativo, registrar_log
        self.rng = rng or random.Random()
        self.spam = Janela()
        self.sujo = False
        self.sessao_http = None
        for chave in ("xp", "ponto", "formularios", "youtube_ultimo"):
            dados.setdefault(chave, {})
        dados.setdefault("voz_temp", [])
        PRO = self

    def conf(self, guild_id) -> dict:
        return self.cfg(guild_id).setdefault("pro", {})

    async def cog_load(self):
        self.salvar_em_lote.start()
        self.verificar_youtube.start()

    async def cog_unload(self):
        self.salvar_em_lote.cancel()
        self.verificar_youtube.cancel()
        if self.sessao_http:
            await self.sessao_http.close()

    # ---------- tarefas ----------
    @tasks.loop(seconds=60)
    async def salvar_em_lote(self):
        for cid in list(self.dados["voz_temp"]):  # sala temporária que ficou vazia (ex.: depois de reiniciar)
            canal = self.bot.get_channel(int(cid))
            if canal is None:
                self.dados["voz_temp"].remove(cid)
                self.sujo = True
            elif not canal.members:
                await self.apagar_sala(canal)
        if self.sujo:
            self.sujo = False
            self.salvar()

    @tasks.loop(minutes=15)
    async def verificar_youtube(self):
        import aiohttp
        if self.sessao_http is None:
            self.sessao_http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
        for gid, conf in list(self.dados.get("servidores", {}).items()):
            for item in conf.get("pro", {}).get("youtube", []):
                if not self.pro_ativo(gid):
                    continue
                url = f"https://www.youtube.com/feeds/videos.xml?channel_id={item['canal_yt']}"
                try:
                    async with self.sessao_http.get(url) as r:
                        if r.status != 200:
                            continue
                        videos = ler_feed(await r.text())
                except Exception as erro:  # rede ou XML: tenta de novo na próxima volta
                    print(f"YouTube {item['canal_yt']}: {erro}")
                    continue
                chave = f"{gid}:{item['canal_yt']}"
                ultimo = self.dados["youtube_ultimo"].get(chave)
                canal = self.bot.get_channel(item["canal"])
                for v in videos_novos(videos, ultimo):
                    if canal:
                        try:
                            await canal.send(f"📺 Vídeo novo: **{v['titulo']}**\n{v['link']}")
                        except discord.HTTPException:
                            pass
                if videos and videos[0]["id"] != ultimo:
                    self.dados["youtube_ultimo"][chave] = videos[0]["id"]
                    self.sujo = True

    @salvar_em_lote.before_loop
    @verificar_youtube.before_loop
    async def esperar(self):
        await self.bot.wait_until_ready()

    # ---------- regras com dados ----------
    def bater_ponto(self, guild_id, user_id, entrar: bool, agora: float) -> str:
        reg = self.dados["ponto"].setdefault(str(guild_id), {}).setdefault(str(user_id), {"aberto": None, "sessoes": []})
        if entrar:
            if reg["aberto"]:
                return f"Você já está em serviço desde <t:{int(reg['aberto'])}:t>."
            reg["aberto"] = agora
            texto = "entrou em serviço."
        else:
            if not reg["aberto"]:
                return "Você não está em serviço."
            reg["sessoes"].append([reg["aberto"], agora])
            texto = f"saiu de serviço depois de {horas_texto(agora - reg['aberto'])}."
            reg["aberto"] = None
        reg["sessoes"] = [s for s in reg["sessoes"] if s[1] > agora - 60 * DIA]  # guarda 60 dias
        self.salvar()
        return texto

    async def apagar_sala(self, canal):
        try:
            await canal.delete(reason="Sala temporária vazia")
        except discord.HTTPException:
            pass
        if str(canal.id) in self.dados["voz_temp"]:
            self.dados["voz_temp"].remove(str(canal.id))
            self.sujo = True

    # ---------- eventos ----------
    @commands.Cog.listener()
    async def on_message(self, msg: discord.Message):
        if msg.guild is None or msg.author.bot or not self.pro_ativo(msg.guild.id):
            return
        conf = self.conf(msg.guild.id)
        auto = conf.get("automod", {})
        if auto and not msg.author.guild_permissions.manage_messages:
            motivo = motivo_automod(msg.content or "", auto)
            spam = auto.get("spam") and self.spam.registrar((msg.guild.id, msg.author.id), time.time())
            if motivo or spam:
                motivo = motivo or "spam (muitas mensagens seguidas)"
                try:
                    await msg.delete()
                except discord.HTTPException:
                    pass
                try:
                    await msg.channel.send(f"{msg.author.mention}, mensagem removida: {motivo}.", delete_after=6)
                except discord.HTTPException:
                    pass
                minutos = auto.get("castigo", 0)
                if spam and minutos:
                    try:
                        await msg.author.timeout(discord.utils.utcnow() + timedelta(minutes=minutos), reason="Spam")
                    except discord.HTTPException:
                        pass
                await self.registrar_log(msg.guild, f"🛡️ Moderação automática: mensagem de {msg.author.mention} "
                                                    f"em {msg.channel.mention} removida ({motivo}).")
                return
        niveis = conf.get("niveis", {})
        if niveis.get("ativo"):
            reg = self.dados["xp"].setdefault(str(msg.guild.id), {}).setdefault(str(msg.author.id), {})
            subiu = ganhar_xp(reg, time.time(), self.rng.randint(15, 25))
            if subiu is not None:
                self.sujo = True
            if subiu:
                await self.subiu_de_nivel(msg, subiu, niveis)

    async def subiu_de_nivel(self, msg, nivel, niveis):
        canal = msg.guild.get_channel(niveis.get("canal") or 0) or msg.channel
        try:
            await canal.send(f"🎉 {msg.author.mention} subiu para o nível **{nivel}**!")
        except discord.HTTPException:
            pass
        ganhos = [msg.guild.get_role(cid) for n, cid in niveis.get("cargos", {}).items() if int(n) <= nivel]
        ganhos = [c for c in ganhos if c and c not in msg.author.roles]
        if ganhos:
            try:
                await msg.author.add_roles(*ganhos, reason=f"Nível {nivel}")
            except discord.Forbidden:
                pass

    @commands.Cog.listener()
    async def on_voice_state_update(self, membro, antes, depois):
        guild = membro.guild
        if not self.pro_ativo(guild.id):
            return
        gatilho = self.conf(guild.id).get("voz_gatilho")
        if depois.channel and gatilho and depois.channel.id == gatilho:
            perms = dict(depois.channel.overwrites)
            perms[membro] = discord.PermissionOverwrite(manage_channels=True, move_members=True, connect=True)
            try:
                sala = await guild.create_voice_channel(f"🔊 Sala de {membro.display_name}"[:100],
                                                        category=depois.channel.category, overwrites=perms,
                                                        reason="Sala temporária")
                self.dados["voz_temp"].append(str(sala.id))
                self.sujo = True
                await membro.move_to(sala, reason="Sala temporária")
            except discord.HTTPException as erro:
                print(f"Sala temporária em {guild.name}: {erro}")
        if antes.channel and str(antes.channel.id) in self.dados["voz_temp"] and not antes.channel.members:
            await self.apagar_sala(antes.channel)

    def logs_detalhados(self, guild) -> bool:
        return bool(guild and self.pro_ativo(guild.id) and self.conf(guild.id).get("logs_detalhados"))

    @commands.Cog.listener()
    async def on_message_delete(self, msg):
        if msg.author.bot or not self.logs_detalhados(msg.guild):
            return
        texto = (msg.content or "(sem texto)")[:1000]
        await self.registrar_log(msg.guild, f"🗑️ Mensagem de {msg.author.mention} apagada em {msg.channel.mention}:\n{texto}")

    @commands.Cog.listener()
    async def on_message_edit(self, antes, depois):
        if antes.author.bot or antes.content == depois.content or not self.logs_detalhados(antes.guild):
            return
        await self.registrar_log(antes.guild, f"✏️ {antes.author.mention} editou em {antes.channel.mention}:\n"
                                              f"**Antes:** {antes.content[:500]}\n**Depois:** {depois.content[:500]}")

    @commands.Cog.listener()
    async def on_member_join(self, membro):
        if self.logs_detalhados(membro.guild):
            await self.registrar_log(membro.guild, f"📥 {membro.mention} entrou (conta criada "
                                                   f"<t:{int(membro.created_at.timestamp())}:R>).")

    @commands.Cog.listener()
    async def on_member_remove(self, membro):
        if self.logs_detalhados(membro.guild):
            await self.registrar_log(membro.guild, f"📤 {membro} saiu do servidor.")

    # ---------- comandos de todos ----------
    @app_commands.command(name="rank", description="Mostra o nível e o XP de alguém")
    @app_commands.guild_only()
    async def rank(self, interaction: discord.Interaction, membro: discord.Member | None = None):
        membro = membro or interaction.user
        tabela = self.dados["xp"].get(str(interaction.guild_id), {})
        xp = tabela.get(str(membro.id), {}).get("xp", 0)
        nivel, dentro, precisa = nivel_de(xp)
        ordem = sorted(tabela.items(), key=lambda kv: kv[1].get("xp", 0), reverse=True)
        pos = next((i + 1 for i, (uid, _) in enumerate(ordem) if uid == str(membro.id)), None)
        texto = f"**Nível {nivel}** · {dentro}/{precisa} XP para o próximo · {xp} XP no total"
        if pos:
            texto += f" · {pos}º no ranking"
        await interaction.response.send_message(embed=discord.Embed(title=membro.display_name, description=texto,
                                                                    color=COR), ephemeral=True)

    @app_commands.command(name="ranking", description="Os 10 membros com mais XP")
    @app_commands.guild_only()
    async def ranking(self, interaction: discord.Interaction):
        tabela = self.dados["xp"].get(str(interaction.guild_id), {})
        ordem = sorted(tabela.items(), key=lambda kv: kv[1].get("xp", 0), reverse=True)[:10]
        linhas = [f"**{i + 1}.** <@{uid}> · nível {nivel_de(r.get('xp', 0))[0]} ({r.get('xp', 0)} XP)"
                  for i, (uid, r) in enumerate(ordem)]
        await interaction.response.send_message(embed=discord.Embed(
            title="Ranking", description="\n".join(linhas) or "Ninguém tem XP ainda.", color=COR))

    @app_commands.command(name="sugerir", description="Envia uma sugestão para votação")
    @app_commands.guild_only()
    async def sugerir(self, interaction: discord.Interaction, sugestao: app_commands.Range[str, 5, 1000]):
        canal = interaction.guild.get_channel(self.conf(interaction.guild_id).get("sugestoes") or 0)
        if canal is None:
            return await interaction.response.send_message("As sugestões não foram configuradas (/pro sugestoes).",
                                                           ephemeral=True)
        embed = discord.Embed(description=sugestao, color=COR)
        embed.set_author(name=f"Sugestão de {interaction.user.display_name}",
                         icon_url=interaction.user.display_avatar.url)
        msg = await canal.send(embed=embed)
        for emoji in ("✅", "❌"):
            try:
                await msg.add_reaction(emoji)
            except discord.HTTPException:
                pass
        await interaction.response.send_message(f"Sugestão enviada em {canal.mention}.", ephemeral=True)

    # ---------- configuração e painéis (administradores) ----------
    grupo = app_commands.Group(name="pro", description="Recursos do plano Pro", guild_only=True,
                               default_permissions=ADMIN)

    async def ok(self, interaction, texto):
        self.salvar()
        await interaction.response.send_message(texto, ephemeral=True)

    @grupo.command(name="voz-temporaria", description="Quem entra neste canal ganha uma sala de voz só dela")
    @app_commands.describe(canal="Canal de voz que cria as salas (deixe vazio para desligar)")
    async def voz_temporaria(self, interaction: discord.Interaction, canal: discord.VoiceChannel | None = None):
        self.conf(interaction.guild_id)["voz_gatilho"] = canal.id if canal else 0
        await self.ok(interaction, f"Salas temporárias ligadas: quem entra em {canal.mention} ganha uma sala."
                      if canal else "Salas temporárias desligadas.")

    @grupo.command(name="niveis", description="Liga ou desliga níveis por mensagem")
    @app_commands.describe(canal="Onde avisar quem sobe de nível (vazio = no mesmo canal da mensagem)")
    async def niveis(self, interaction: discord.Interaction, ativar: bool, canal: discord.TextChannel | None = None):
        n = self.conf(interaction.guild_id).setdefault("niveis", {})
        n["ativo"], n["canal"] = ativar, canal.id if canal else 0
        await self.ok(interaction, "Níveis ligados." if ativar else "Níveis desligados (o XP fica guardado).")

    @grupo.command(name="nivel-cargo", description="Dá um cargo a quem chegar num nível")
    @app_commands.describe(cargo="Cargo do nível (vazio para remover a recompensa desse nível)")
    async def nivel_cargo(self, interaction: discord.Interaction, nivel: app_commands.Range[int, 1, 200],
                          cargo: discord.Role | None = None):
        cargos = self.conf(interaction.guild_id).setdefault("niveis", {}).setdefault("cargos", {})
        if cargo:
            cargos[str(nivel)] = cargo.id
        else:
            cargos.pop(str(nivel), None)
        await self.ok(interaction, f"Nível {nivel}: {cargo.mention if cargo else 'sem cargo'}.")

    @grupo.command(name="automod", description="Moderação automática de mensagens")
    @app_commands.describe(convites="Apagar convites de outros servidores", links="Apagar qualquer link",
                           maiusculas="Apagar mensagens com excesso de maiúsculas",
                           spam="Apagar quem manda mais de 5 mensagens em 6 segundos",
                           castigo_minutos="Castigo automático para spam (0 = sem castigo)")
    async def automod(self, interaction: discord.Interaction, convites: bool, links: bool, maiusculas: bool,
                      spam: bool, castigo_minutos: app_commands.Range[int, 0, 1440] = 5):
        self.conf(interaction.guild_id)["automod"] = {"convites": convites, "links": links, "maiusculas": maiusculas,
                                                      "spam": spam, "castigo": castigo_minutos}
        await self.ok(interaction, "Moderação automática salva. Quem pode gerenciar mensagens não é afetado.")

    @grupo.command(name="logs-detalhados", description="Registra mensagens apagadas e editadas, entradas e saídas")
    async def logs_det(self, interaction: discord.Interaction, ativar: bool):
        self.conf(interaction.guild_id)["logs_detalhados"] = ativar
        aviso = "" if self.cfg(interaction.guild_id).get("logs") else " Configure o canal com /config logs."
        await self.ok(interaction, ("Logs detalhados ligados." if ativar else "Logs detalhados desligados.") + aviso)

    @grupo.command(name="sugestoes", description="Canal onde as sugestões de /sugerir aparecem para votação")
    async def sugestoes(self, interaction: discord.Interaction, canal: discord.TextChannel):
        self.conf(interaction.guild_id)["sugestoes"] = canal.id
        await self.ok(interaction, f"Sugestões vão para {canal.mention}. Os membros usam /sugerir.")

    @grupo.command(name="youtube", description="Avisa quando sair vídeo novo num canal do YouTube")
    @app_commands.describe(id_do_canal="ID do canal no YouTube, começa com UC (está no link do canal)",
                           canal="Canal do Discord que recebe o aviso", remover="Parar de avisar desse canal")
    async def youtube(self, interaction: discord.Interaction, id_do_canal: str, canal: discord.TextChannel,
                      remover: bool = False):
        lista = self.conf(interaction.guild_id).setdefault("youtube", [])
        lista[:] = [i for i in lista if i["canal_yt"] != id_do_canal.strip()]
        if remover:
            return await self.ok(interaction, "Aviso desse canal removido.")
        if not RE_CANAL_YT.match(id_do_canal.strip()):
            return await interaction.response.send_message(
                "ID inválido. Ele começa com UC e tem 24 letras (YouTube > canal > Compartilhar > Copiar ID do canal).",
                ephemeral=True)
        if len(lista) >= 3:
            return await interaction.response.send_message("Limite de 3 canais do YouTube por servidor.", ephemeral=True)
        lista.append({"canal_yt": id_do_canal.strip(), "canal": canal.id})
        await self.ok(interaction, f"Vídeos novos vão aparecer em {canal.mention} (o bot confere a cada 15 minutos).")

    @grupo.command(name="painel-verificacao", description="Botão que libera o servidor para quem entra")
    @app_commands.describe(cargo="Cargo dado a quem clica (os canais devem ser visíveis só para ele)")
    async def painel_verificacao(self, interaction: discord.Interaction, canal: discord.TextChannel,
                                 cargo: discord.Role, titulo: str = "Verificação",
                                 texto: str = "Clique em Verificar para liberar o servidor."):
        view = discord.ui.View(timeout=None)
        view.add_item(BotaoVerificar(cargo.id))
        await canal.send(embed=discord.Embed(title=titulo, description=texto, color=COR), view=view)
        await interaction.response.send_message(f"Painel de verificação publicado em {canal.mention}.", ephemeral=True)

    @grupo.command(name="painel-recrutamento", description="Formulário de candidatura com aprovar e recusar")
    @app_commands.describe(canal="Onde aparece o botão Candidatar-se", avaliacao="Canal da staff que recebe as respostas",
                           cargo="Cargo dado a quem for aprovado",
                           perguntas="Até 5 perguntas separadas por ; (ex.: Nome no jogo; Idade; Por que quer entrar)")
    async def painel_recrutamento(self, interaction: discord.Interaction, canal: discord.TextChannel,
                                  avaliacao: discord.TextChannel, cargo: discord.Role, perguntas: str,
                                  titulo: str = "Recrutamento", texto: str = "Clique para se candidatar."):
        try:
            lista = ler_perguntas(perguntas)
        except ValueError as erro:
            return await interaction.response.send_message(str(erro), ephemeral=True)
        msg = await canal.send(embed=discord.Embed(title=titulo, description=texto, color=COR))
        self.dados["formularios"][str(msg.id)] = {"guild": interaction.guild_id, "avaliacao": avaliacao.id,
                                                  "cargo": cargo.id, "perguntas": lista, "titulo": titulo}
        view = discord.ui.View(timeout=None)
        view.add_item(BotaoCandidatar(msg.id))
        await msg.edit(view=view)
        await self.ok(interaction, f"Recrutamento publicado em {canal.mention}; respostas em {avaliacao.mention}.")

    @grupo.command(name="painel-ponto", description="Bate-ponto: entrar e sair de serviço com botões")
    async def painel_ponto(self, interaction: discord.Interaction, canal: discord.TextChannel,
                           titulo: str = "Bate-ponto", texto: str = "Registre quando entra e sai de serviço."):
        view = discord.ui.View(timeout=None)
        view.add_item(BotaoPonto("in"))
        view.add_item(BotaoPonto("out"))
        await canal.send(embed=discord.Embed(title=titulo, description=texto, color=COR), view=view)
        await interaction.response.send_message(f"Bate-ponto publicado em {canal.mention}.", ephemeral=True)

    @grupo.command(name="ponto-relatorio", description="Horas em serviço de cada membro")
    async def ponto_relatorio(self, interaction: discord.Interaction, dias: app_commands.Range[int, 1, 60] = 7):
        agora = time.time()
        inicio = agora - dias * DIA
        linhas = []
        for uid, reg in self.dados["ponto"].get(str(interaction.guild_id), {}).items():
            seg = segundos_no_periodo(reg.get("sessoes", []), reg.get("aberto"), inicio, agora)
            if seg > 0:
                linhas.append((seg, f"<@{uid}> · {horas_texto(seg)}" + (" (em serviço)" if reg.get("aberto") else "")))
        linhas.sort(reverse=True)
        texto = "\n".join(t for _, t in linhas[:25]) or "Ninguém bateu ponto nesse período."
        await interaction.response.send_message(embed=discord.Embed(title=f"Horas em serviço: últimos {dias} dias",
                                                                    description=texto, color=COR), ephemeral=True)
