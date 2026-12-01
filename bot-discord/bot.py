"""Bot de Discord multifunção: boas-vindas, tickets, cargos por botão, sorteios, anúncios e moderação.

Requer Python 3.10+ e discord.py 2.4+ (pip install -r requirements.txt).
Configuração: coloque o token em config.json (veja config.exemplo.json) e rode: python bot.py
Tudo o mais se configura pelo próprio Discord, com os comandos de barra (/).
"""
import asyncio
import io
import json
import random
import re
import sys
import time
from datetime import timedelta
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

import licencas
import pro

PASTA = Path(__file__).resolve().parent
ARQ_CONFIG = PASTA / "config.json"
if not ARQ_CONFIG.exists() and (PASTA.parent / "servidor-discord" / "config.json").exists():
    ARQ_CONFIG = PASTA.parent / "servidor-discord" / "config.json"  # mesmo app da LojaTech
CONFIG = json.loads(ARQ_CONFIG.read_text(encoding="utf-8")) if ARQ_CONFIG.exists() else {}
ARQ_DADOS = PASTA / CONFIG.get("arquivo_dados", "dados.json")
COR = 0x5865F2

# Plano por servidor (veja licencas.py). Sem "segredo_codigos" no config, o bot fica liberado em todo servidor,
# como era antes (uso próprio). Com ele, cada servidor precisa de um código de /ativar.
SEGREDO = CONFIG.get("segredo_codigos", "").encode()
LIBERADOS = [int(g) for g in CONFIG.get("servidores_liberados", [])]  # servidores nossos, sem plano
CANAL_BACKUP = int(CONFIG.get("canal_backup", 0) or 0)  # canal num servidor nosso que recebe cópia dos dados
LOJA = CONFIG.get("onde_comprar", "no anúncio da LojaTech na GGMAX")
COMANDOS_LIVRES = {"ativar", "plano", "ajuda"}
COMANDOS_PRO = {"pro", "rank", "ranking", "sugerir"}  # só com plano Pro (pro.py)
SEM_PLANO = ("Este servidor não tem plano ativo do bot. Um administrador ativa com `/ativar` e o código "
             f"recebido na compra. Para comprar um código de 30 dias: {LOJA}.")


# ---------- dados salvos (um arquivo JSON, por servidor) ----------

def carregar_dados():
    dados = json.loads(ARQ_DADOS.read_text(encoding="utf-8")) if ARQ_DADOS.exists() else {}
    for chave in ("servidores", "sorteios", "licencas", "codigos_usados"):
        dados.setdefault(chave, {})
    dados.setdefault("comandos_locais_limpos", [])
    return dados


DADOS = carregar_dados()


def servidor_ativo(guild_id):
    if not SEGREDO:
        return True
    return licencas.ativo(DADOS, guild_id, time.time(), LIBERADOS)


def servidor_pro(guild_id):
    if not SEGREDO:
        return True
    return licencas.pro_ativo(DADOS, guild_id, time.time(), LIBERADOS)


async def sem_plano(interaction: discord.Interaction) -> bool:
    """Para botões: responde e devolve True se o servidor está sem plano."""
    if servidor_ativo(interaction.guild_id):
        return False
    await interaction.response.send_message(SEM_PLANO, ephemeral=True)
    return True


def salvar():
    tmp = ARQ_DADOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(DADOS, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(ARQ_DADOS)


def cfg(guild_id):
    return DADOS["servidores"].setdefault(str(guild_id), {})


async def registrar_log(guild, texto, arquivo=None):
    canal_id = cfg(guild.id).get("logs")
    canal = guild.get_channel(canal_id) if canal_id else None
    if canal:
        extra = {"file": arquivo} if arquivo else {}
        try:
            await canal.send(embed=discord.Embed(description=texto, color=COR), **extra)
        except discord.HTTPException:
            pass


# ---------- botões que continuam funcionando depois de reiniciar o bot ----------

class BotaoCargo(discord.ui.DynamicItem[discord.ui.Button], template=r"cargo:(?P<id>\d+)"):
    def __init__(self, cargo_id: int, rotulo: str = "Cargo"):
        super().__init__(discord.ui.Button(label=rotulo, style=discord.ButtonStyle.secondary,
                                           custom_id=f"cargo:{cargo_id}"))
        self.cargo_id = cargo_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]), item.label or "Cargo")

    async def callback(self, interaction: discord.Interaction):
        if await sem_plano(interaction):
            return
        cargo = interaction.guild.get_role(self.cargo_id)
        if cargo is None:
            return await interaction.response.send_message("Esse cargo não existe mais.", ephemeral=True)
        membro = interaction.user
        try:
            if cargo in membro.roles:
                await membro.remove_roles(cargo, reason="Painel de cargos")
                msg = f"Cargo {cargo.mention} removido."
            else:
                await membro.add_roles(cargo, reason="Painel de cargos")
                msg = f"Cargo {cargo.mention} adicionado."
        except discord.Forbidden:
            msg = "Não tenho permissão para dar esse cargo. O cargo do bot precisa ficar acima dele na lista de cargos."
        await interaction.response.send_message(msg, ephemeral=True)


class BotaoSorteio(discord.ui.DynamicItem[discord.ui.Button], template=r"sorteio:(?P<id>\d+)"):
    def __init__(self, sorteio_id: int):
        super().__init__(discord.ui.Button(label="Participar", emoji="🎉", style=discord.ButtonStyle.success,
                                           custom_id=f"sorteio:{sorteio_id}"))
        self.sorteio_id = sorteio_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]))

    async def callback(self, interaction: discord.Interaction):
        if await sem_plano(interaction):
            return
        s = DADOS["sorteios"].get(str(self.sorteio_id))
        if not s or s.get("encerrado"):
            return await interaction.response.send_message("Esse sorteio já terminou.", ephemeral=True)
        uid = interaction.user.id
        if uid in s["participantes"]:
            s["participantes"].remove(uid)
            msg = "Você saiu do sorteio."
        else:
            s["participantes"].append(uid)
            msg = "Você está participando. Boa sorte!"
        salvar()
        await interaction.response.send_message(msg, ephemeral=True)


async def abrir_ticket(interaction: discord.Interaction, equipe_id: int = 0, categoria_id: int = 0):
    """Cria o canal privado do ticket. Vale a configuração de /painel ticket; sem ela, a equipe e a categoria
    que vêm no botão (painéis postados pelo montador de servidor, servidor-discord/montar.py --paineis)."""
    if await sem_plano(interaction):
        return
    guild, membro = interaction.guild, interaction.user
    conf = cfg(guild.id).get("ticket") or {"equipe": equipe_id, "categoria": categoria_id}
    for canal in guild.text_channels:
        if canal.topic == f"ticket:{membro.id}":
            return await interaction.response.send_message(f"Você já tem um ticket aberto: {canal.mention}", ephemeral=True)
    equipe = guild.get_role(conf.get("equipe") or 0)
    categoria = guild.get_channel(conf.get("categoria") or 0)
    permissoes = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        membro: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True),
    }
    if equipe:
        permissoes[equipe] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    nome = re.sub(r"[^a-z0-9-]", "", f"ticket-{membro.name}".lower())[:90] or f"ticket-{membro.id}"
    try:
        canal = await guild.create_text_channel(nome, overwrites=permissoes, topic=f"ticket:{membro.id}",
                                                category=categoria if isinstance(categoria, discord.CategoryChannel) else None)
    except discord.Forbidden:
        return await interaction.response.send_message("Não tenho permissão para criar canais.", ephemeral=True)
    aviso = f"{membro.mention} {equipe.mention if equipe else ''}".strip()
    embed = discord.Embed(title="Ticket aberto", color=COR,
                          description=conf.get("mensagem") or "Explique o que você precisa. A equipe responde por aqui.")
    await canal.send(aviso, embed=embed, view=FecharTicket())
    await interaction.response.send_message(f"Ticket criado: {canal.mention}", ephemeral=True)
    await registrar_log(guild, f"📩 Ticket aberto por {membro.mention}: {canal.mention}")


class PainelTicket(discord.ui.View):
    """Painel antigo de /painel ticket (custom_id fixo): a equipe e a categoria vêm da config do servidor."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Abrir ticket", emoji="📩", style=discord.ButtonStyle.primary, custom_id="ticket:abrir")
    async def abrir(self, interaction: discord.Interaction, _):
        await abrir_ticket(interaction)


class BotaoTicket(discord.ui.DynamicItem[discord.ui.Button],
                  template=r"ticket:abrir:(?P<equipe>\d+):(?P<categoria>\d+)"):
    """Botão de ticket que leva a equipe e a categoria no custom_id (0 = nenhuma). Funciona sem ninguém rodar
    /painel ticket: é o que o montador posta nos servidores temáticos."""

    def __init__(self, equipe_id: int = 0, categoria_id: int = 0):
        super().__init__(discord.ui.Button(label="Abrir ticket", emoji="📩", style=discord.ButtonStyle.primary,
                                           custom_id=f"ticket:abrir:{equipe_id}:{categoria_id}"))
        self.equipe_id, self.categoria_id = equipe_id, categoria_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["equipe"]), int(match["categoria"]))

    async def callback(self, interaction: discord.Interaction):
        await abrir_ticket(interaction, self.equipe_id, self.categoria_id)


class FecharTicket(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Fechar ticket", emoji="🔒", style=discord.ButtonStyle.danger, custom_id="ticket:fechar")
    async def fechar(self, interaction: discord.Interaction, _):
        canal, guild = interaction.channel, interaction.guild
        dono = canal.topic.split(":", 1)[1] if canal.topic and canal.topic.startswith("ticket:") else None
        equipe = guild.get_role(cfg(guild.id).get("ticket", {}).get("equipe", 0))
        # A equipe do botão (BotaoTicket) não fica na config: é o cargo que recebeu acesso ao canal do ticket
        com_acesso = {alvo.id for alvo, perm in canal.overwrites.items() if perm.view_channel}
        pode = (str(interaction.user.id) == dono or interaction.user.guild_permissions.manage_channels
                or (equipe and equipe in interaction.user.roles)
                or any(cargo.id in com_acesso for cargo in interaction.user.roles))
        if not pode:
            return await interaction.response.send_message("Só quem abriu o ticket ou a equipe pode fechar.", ephemeral=True)
        await interaction.response.send_message("Fechando o ticket em 5 segundos...")
        linhas = []
        async for m in canal.history(limit=None, oldest_first=True):
            linhas.append(f"[{m.created_at:%d/%m/%Y %H:%M}] {m.author}: {m.content}")
        arquivo = discord.File(io.BytesIO("\n".join(linhas).encode("utf-8")), filename=f"{canal.name}.txt")
        await registrar_log(guild, f"🔒 Ticket {canal.name} fechado por {interaction.user.mention}", arquivo)
        await asyncio.sleep(5)
        await canal.delete(reason=f"Ticket fechado por {interaction.user}")


# ---------- bot ----------

class Arvore(app_commands.CommandTree):
    """Bloqueia os comandos (menos /ativar, /plano e /ajuda) em servidor sem plano."""

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        comando = interaction.command.qualified_name.split()[0] if interaction.command else ""
        if comando in COMANDOS_PRO:
            if servidor_pro(interaction.guild_id):
                return True
            await interaction.response.send_message(pro.SO_PRO, ephemeral=True)
            return False
        if comando in COMANDOS_LIVRES or servidor_ativo(interaction.guild_id):
            return True
        await interaction.response.send_message(SEM_PLANO, ephemeral=True)
        return False

    async def on_error(self, interaction, error):
        if isinstance(error, app_commands.CheckFailure):
            return  # já respondido acima
        await super().on_error(interaction, error)


class Bot(commands.Bot):
    async def setup_hook(self):
        self.add_view(PainelTicket())
        self.add_view(FecharTicket())
        self.add_dynamic_items(BotaoCargo, BotaoSorteio, BotaoTicket, *pro.DINAMICOS)
        self.tree.add_command(grupo_config)
        self.tree.add_command(grupo_painel)
        await self.add_cog(pro.Pro(self, DADOS, salvar, cfg, servidor_pro, registrar_log))  # /pro, /rank, eventos
        # Comandos globais: um só registro vale para todos os servidores (por servidor estoura o limite do Discord).
        await self.tree.sync()
        verificar_sorteios.start()
        if SEGREDO:
            verificar_planos.start()
        if CANAL_BACKUP:
            backup_diario.start()

    async def on_ready(self):
        # A versão antiga registrava os comandos em cada servidor; isso duplicaria com os globais. Limpa uma vez.
        for g in self.guilds:
            if str(g.id) in DADOS["comandos_locais_limpos"]:
                continue
            try:
                if await self.tree.fetch_commands(guild=g):
                    self.tree.clear_commands(guild=g)
                    await self.tree.sync(guild=g)
                DADOS["comandos_locais_limpos"].append(str(g.id))
            except discord.HTTPException as erro:
                print(f"Não consegui limpar os comandos antigos de {g.name}: {erro}")
        salvar()
        print(f"Bot online como {self.user} em {len(self.guilds)} servidor(es).")

    async def on_guild_join(self, guild):
        DADOS["comandos_locais_limpos"].append(str(guild.id))
        salvar()
        if servidor_ativo(guild.id):
            return
        texto = ("Obrigado por adicionar o bot! Para ligar as funções, um administrador usa `/ativar` com o código "
                 f"recebido na compra. Depois, `/ajuda` mostra tudo. Para comprar um código: {LOJA}.")
        await avisar_servidor(guild, texto)

    async def on_member_join(self, membro):
        if not servidor_ativo(membro.guild.id):
            return
        conf = cfg(membro.guild.id).get("boas_vindas")
        if not conf:
            return
        cargo = membro.guild.get_role(conf.get("cargo", 0))
        if cargo:
            try:
                await membro.add_roles(cargo, reason="Cargo automático de entrada")
            except discord.Forbidden:
                pass
        canal = membro.guild.get_channel(conf.get("canal", 0))
        if canal:
            texto = conf.get("mensagem") or "Bem-vindo(a), {membro}!"
            for chave, valor in (("{membro}", membro.mention), ("{nome}", membro.display_name),
                                 ("{servidor}", membro.guild.name), ("{contagem}", str(membro.guild.member_count))):
                texto = texto.replace(chave, valor)
            embed = discord.Embed(description=texto, color=COR)
            embed.set_thumbnail(url=membro.display_avatar.url)
            await canal.send(embed=embed)


intents = discord.Intents.default()
intents.members = True          # entrada de membros (boas-vindas)
intents.message_content = True  # histórico do ticket ao fechar
bot = Bot(command_prefix=commands.when_mentioned, intents=intents, tree_cls=Arvore)


async def avisar_servidor(guild, texto):
    """Manda um aviso no canal de logs; sem ele, no canal de sistema; sem os dois, na DM do dono."""
    for canal in (guild.get_channel(cfg(guild.id).get("logs") or 0), guild.system_channel):
        if canal and canal.permissions_for(guild.me).send_messages:
            try:
                return await canal.send(embed=discord.Embed(description=texto, color=COR))
            except discord.HTTPException:
                pass
    dono = guild.owner
    if dono is None and guild.owner_id:
        try:
            dono = await guild.fetch_member(guild.owner_id)
        except discord.HTTPException:
            dono = None
    if dono:
        try:
            await dono.send(f"**{guild.name}**: {texto}")
        except discord.HTTPException:
            pass


async def enviar_backup(motivo):
    canal = bot.get_channel(CANAL_BACKUP) if CANAL_BACKUP else None
    if canal is None:
        return
    salvar()
    nome = f"dados-{time.strftime('%Y%m%d-%H%M')}.json"
    try:
        await canal.send(f"Backup ({motivo})", file=discord.File(ARQ_DADOS, filename=nome))
    except discord.HTTPException as erro:
        print(f"Backup não enviado: {erro}")


@tasks.loop(hours=24)
async def backup_diario():
    await enviar_backup("diário")


@tasks.loop(minutes=30)
async def verificar_planos():
    pendentes = licencas.avisos_pendentes(DADOS, time.time(), incluir_pro=True)
    if not pendentes:
        return
    salvar()
    for gid, tipo in pendentes:
        guild = bot.get_guild(int(gid))
        if guild is None:
            continue
        ate = int(licencas.vencimento(DADOS, gid) or 0)
        pro_ate = int(licencas.vencimento_pro(DADOS, gid) or 0)
        if tipo == "pro_vencendo":
            texto = (f"O plano Pro do bot neste servidor vence <t:{pro_ate}:R> (<t:{pro_ate}:f>). Depois disso o "
                     f"servidor continua no plano básico até <t:{ate}:f>. Para manter o Pro, compre outro código Pro "
                     f"{LOJA} e use `/ativar`.")
        elif tipo == "pro_vencido":
            texto = (f"O plano Pro do bot neste servidor venceu: os recursos Pro estão pausados e as configurações "
                     f"ficam guardadas. O plano básico segue até <t:{ate}:f>.")
        elif tipo == "vencendo":
            texto = (f"O plano do bot neste servidor vence <t:{ate}:R> (<t:{ate}:f>). Para renovar, compre outro "
                     f"código de 30 dias {LOJA} e use `/ativar`. Os dias novos somam aos que faltam.")
        else:
            texto = (f"O plano do bot neste servidor venceu. As funções estão pausadas e as configurações ficam "
                     f"guardadas. Para voltar, compre um código {LOJA} e use `/ativar`.")
        await avisar_servidor(guild, texto)


@backup_diario.before_loop
@verificar_planos.before_loop
async def esperar_pronto():
    await bot.wait_until_ready()

ADMIN = discord.Permissions(administrator=True)
grupo_config = app_commands.Group(name="config", description="Configurações do bot", guild_only=True, default_permissions=ADMIN)
grupo_painel = app_commands.Group(name="painel", description="Cria painéis com botões", guild_only=True, default_permissions=ADMIN)


@grupo_config.command(name="boas-vindas", description="Mensagem para quem entra no servidor")
@app_commands.describe(canal="Canal da mensagem", mensagem="Use {membro}, {nome}, {servidor} e {contagem}",
                       cargo="Cargo dado automaticamente a quem entra (opcional)")
async def config_boas_vindas(interaction: discord.Interaction, canal: discord.TextChannel,
                             mensagem: str = "Bem-vindo(a), {membro}! Você é o membro número {contagem}.",
                             cargo: discord.Role | None = None):
    cfg(interaction.guild_id)["boas_vindas"] = {"canal": canal.id, "mensagem": mensagem, "cargo": cargo.id if cargo else 0}
    salvar()
    await interaction.response.send_message(f"Boas-vindas configuradas em {canal.mention}.", ephemeral=True)


@grupo_config.command(name="logs", description="Canal onde o bot registra tickets e punições")
async def config_logs(interaction: discord.Interaction, canal: discord.TextChannel):
    cfg(interaction.guild_id)["logs"] = canal.id
    salvar()
    await interaction.response.send_message(f"Registros vão para {canal.mention}.", ephemeral=True)


@grupo_painel.command(name="ticket", description="Publica o painel com o botão Abrir ticket")
@app_commands.describe(canal="Onde o painel aparece", equipe="Cargo que atende os tickets",
                       categoria="Categoria onde os tickets são criados (opcional)",
                       titulo="Título do painel", texto="Texto do painel", mensagem_inicial="Mensagem dentro de cada ticket")
async def painel_ticket(interaction: discord.Interaction, canal: discord.TextChannel, equipe: discord.Role,
                        categoria: discord.CategoryChannel | None = None, titulo: str = "Atendimento",
                        texto: str = "Clique no botão para abrir um ticket.", mensagem_inicial: str | None = None):
    cfg(interaction.guild_id)["ticket"] = {"equipe": equipe.id, "categoria": categoria.id if categoria else 0,
                                           "mensagem": mensagem_inicial}
    salvar()
    await canal.send(embed=discord.Embed(title=titulo, description=texto, color=COR), view=PainelTicket())
    await interaction.response.send_message(f"Painel de tickets publicado em {canal.mention}.", ephemeral=True)


@grupo_painel.command(name="cargos", description="Painel em que o membro escolhe cargos clicando")
@app_commands.describe(canal="Onde o painel aparece", titulo="Título do painel", texto="Texto do painel")
async def painel_cargos(interaction: discord.Interaction, canal: discord.TextChannel, cargo1: discord.Role,
                        cargo2: discord.Role | None = None, cargo3: discord.Role | None = None,
                        cargo4: discord.Role | None = None, cargo5: discord.Role | None = None,
                        titulo: str = "Escolha seus cargos", texto: str = "Clique para pegar ou tirar um cargo."):
    view = discord.ui.View(timeout=None)
    for c in (cargo1, cargo2, cargo3, cargo4, cargo5):
        if c:
            view.add_item(BotaoCargo(c.id, c.name))
    await canal.send(embed=discord.Embed(title=titulo, description=texto, color=COR), view=view)
    await interaction.response.send_message(f"Painel de cargos publicado em {canal.mention}.", ephemeral=True)


@grupo_painel.command(name="anuncio", description="Publica um anúncio em destaque (embed)")
@app_commands.describe(cor="Cor em hexadecimal, ex.: #ff0000", marcar_todos="Marca @everyone")
async def painel_anuncio(interaction: discord.Interaction, canal: discord.TextChannel, titulo: str, texto: str,
                         cor: str = "#5865F2", imagem: str | None = None, marcar_todos: bool = False):
    try:
        valor_cor = int(cor.lstrip("#"), 16)
    except ValueError:
        valor_cor = COR
    embed = discord.Embed(title=titulo, description=texto.replace("\\n", "\n"), color=valor_cor)
    if imagem:
        embed.set_image(url=imagem)
    await canal.send("@everyone" if marcar_todos else None, embed=embed,
                     allowed_mentions=discord.AllowedMentions(everyone=marcar_todos))
    await interaction.response.send_message(f"Anúncio publicado em {canal.mention}.", ephemeral=True)


@grupo_painel.command(name="sorteio", description="Cria um sorteio com botão de participar")
@app_commands.describe(premio="O que vai ser sorteado", minutos="Duração em minutos", vencedores="Quantos ganham")
async def painel_sorteio(interaction: discord.Interaction, canal: discord.TextChannel, premio: str,
                         minutos: app_commands.Range[int, 1, 43200], vencedores: app_commands.Range[int, 1, 20] = 1):
    fim = int(time.time()) + minutos * 60
    embed = discord.Embed(title=f"🎉 Sorteio: {premio}", color=COR,
                          description=f"Clique em **Participar**.\nTermina <t:{fim}:R> (<t:{fim}:f>).\nVencedores: {vencedores}")
    msg = await canal.send(embed=embed)
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoSorteio(msg.id))
    await msg.edit(view=view)
    DADOS["sorteios"][str(msg.id)] = {"guild": interaction.guild_id, "canal": canal.id, "premio": premio, "fim": fim,
                                      "vencedores": vencedores, "participantes": [], "encerrado": False}
    salvar()
    await interaction.response.send_message(f"Sorteio criado em {canal.mention}.", ephemeral=True)


@tasks.loop(seconds=20)
async def verificar_sorteios():
    agora = time.time()
    for msg_id, s in list(DADOS["sorteios"].items()):
        if s["encerrado"] or s["fim"] > agora:
            continue
        s["encerrado"] = True
        salvar()
        canal = bot.get_channel(s["canal"])
        if canal is None:
            continue
        try:
            await anunciar_resultado(canal, msg_id, s)
        except discord.HTTPException as erro:
            print(f"Sorteio {msg_id}: não consegui anunciar o resultado ({erro}).")


async def anunciar_resultado(canal, msg_id, s):
    ganhadores = random.sample(s["participantes"], min(s["vencedores"], len(s["participantes"])))
    texto = ", ".join(f"<@{u}>" for u in ganhadores) if ganhadores else "ninguém participou"
    try:
        msg = await canal.fetch_message(int(msg_id))
        embed = msg.embeds[0] if msg.embeds else discord.Embed(color=COR)
        embed.description = f"Encerrado. Vencedor(es): {texto}"
        await msg.edit(embed=embed, view=None)
    except discord.HTTPException:
        pass
    await canal.send(f"🎉 Sorteio de **{s['premio']}** encerrado. Vencedor(es): {texto}")


@verificar_sorteios.before_loop
async def antes_dos_sorteios():
    await bot.wait_until_ready()


LIMITE_ATIVAR = licencas.Limite(maximo=5, janela=600)


@bot.tree.command(name="ativar", description="Ativa ou renova o plano do bot neste servidor com o código da compra")
@app_commands.guild_only()
@app_commands.default_permissions(manage_guild=True)
@app_commands.describe(codigo="Código recebido na compra, no formato LT-XXXX-XXXX-XXXX-XXXX")
async def ativar(interaction: discord.Interaction, codigo: str):
    if not SEGREDO:
        return await interaction.response.send_message("Este bot não usa códigos: já está liberado.", ephemeral=True)
    agora = time.time()
    if not LIMITE_ATIVAR.permitir(interaction.guild_id, agora):
        return await interaction.response.send_message("Muitas tentativas. Espere 10 minutos e tente de novo.",
                                                       ephemeral=True)
    ok, resultado = licencas.ativar(DADOS, interaction.guild_id, SEGREDO, codigo, agora)
    if not ok:
        motivo = {"invalido": "Código inválido. Confira se copiou inteiro (LT-XXXX-XXXX-XXXX-XXXX).",
                  "usado": "Esse código já foi usado. Cada código vale uma vez."}[resultado]
        return await interaction.response.send_message(motivo, ephemeral=True)
    salvar()
    ate = int(resultado)
    if licencas.ler_codigo_completo(SEGREDO, codigo)[2]:
        pro_ate = int(licencas.vencimento_pro(DADOS, interaction.guild_id))
        texto = (f"Plano **Pro** ativo até <t:{pro_ate}:f> (<t:{pro_ate}:R>). Use `/ajuda` para ver os comandos; "
                 "os do Pro começam com `/pro`.")
        if ate > pro_ate:
            texto += f" Depois disso, o plano básico continua até <t:{ate}:f>."
    else:
        texto = f"Plano ativo até <t:{ate}:f> (<t:{ate}:R>). Use `/ajuda` para ver os comandos."
    await interaction.response.send_message(texto, ephemeral=True)
    await registrar_log(interaction.guild, f"✅ Código ativado por {interaction.user.mention}. {texto.split('. Use')[0]}.")
    await enviar_backup(f"ativação em {interaction.guild.name}")


@bot.tree.command(name="plano", description="Mostra até quando o plano do bot vale neste servidor")
@app_commands.guild_only()
async def plano(interaction: discord.Interaction):
    if not SEGREDO or int(interaction.guild_id) in LIBERADOS:
        texto = "Este servidor está liberado, sem prazo."
    else:
        ate = licencas.vencimento(DADOS, interaction.guild_id)
        pro_ate = licencas.vencimento_pro(DADOS, interaction.guild_id)
        if pro_ate and pro_ate > time.time():
            texto = f"Plano **Pro** ativo até <t:{int(pro_ate)}:f> (<t:{int(pro_ate)}:R>)."
            if ate and ate > pro_ate:
                texto += f" Depois, plano básico até <t:{int(ate)}:f>."
        elif ate and ate > time.time():
            texto = f"Plano básico ativo até <t:{int(ate)}:f> (<t:{int(ate)}:R>)."
        else:
            texto = SEM_PLANO
    await interaction.response.send_message(texto, ephemeral=True)


@bot.tree.command(name="ajuda", description="Lista os comandos do bot")
async def ajuda(interaction: discord.Interaction):
    texto = (
        "**Plano**\n"
        "`/ativar` ativa ou renova com o código da compra · `/plano` mostra até quando vale\n\n"
        "**Configuração (administradores)**\n"
        "`/config boas-vindas` mensagem e cargo automático para quem entra\n"
        "`/config logs` canal de registros (tickets e punições)\n\n"
        "**Painéis**\n"
        "`/painel ticket` botão para abrir atendimento privado\n"
        "`/painel cargos` botões para o membro pegar cargos\n"
        "`/painel sorteio` sorteio com botão de participar\n"
        "`/painel anuncio` anúncio em destaque\n\n"
        "**Moderação**\n"
        "`/limpar` `/castigo` `/expulsar` `/banir`\n\n"
        "**Plano Pro**\n"
        "`/pro voz-temporaria` salas de voz que se criam e se apagam sozinhas\n"
        "`/pro niveis` e `/pro nivel-cargo` XP por mensagem e cargo por nível · `/rank` `/ranking`\n"
        "`/pro painel-verificacao` botão que libera o servidor para quem entra\n"
        "`/pro automod` apaga convites, links, maiúsculas e spam\n"
        "`/pro logs-detalhados` mensagens apagadas e editadas, entradas e saídas\n"
        "`/pro painel-recrutamento` formulário com aprovar e recusar\n"
        "`/pro painel-ponto` e `/pro ponto-relatorio` bate-ponto e horas\n"
        "`/pro sugestoes` + `/sugerir` · `/pro youtube` aviso de vídeo novo"
    )
    await interaction.response.send_message(embed=discord.Embed(title="Comandos", description=texto, color=COR), ephemeral=True)


# ---------- moderação ----------

@bot.tree.command(name="limpar", description="Apaga mensagens recentes deste canal")
@app_commands.guild_only()
@app_commands.default_permissions(manage_messages=True)
async def limpar(interaction: discord.Interaction, quantidade: app_commands.Range[int, 1, 100]):
    await interaction.response.defer(ephemeral=True)
    apagadas = await interaction.channel.purge(limit=quantidade)
    await interaction.followup.send(f"{len(apagadas)} mensagens apagadas.", ephemeral=True)


async def punir(interaction, membro, acao, motivo, minutos=None):
    if membro.top_role >= interaction.user.top_role and interaction.user != interaction.guild.owner:
        return await interaction.response.send_message("Você não pode punir alguém com cargo igual ou maior que o seu.", ephemeral=True)
    try:
        if acao == "expulsar":
            await membro.kick(reason=motivo)
        elif acao == "banir":
            await membro.ban(reason=motivo, delete_message_seconds=0)
        else:
            await membro.timeout(discord.utils.utcnow() + timedelta(minutes=minutos), reason=motivo)
    except discord.Forbidden:
        return await interaction.response.send_message("Não tenho permissão para isso (o cargo do bot precisa estar acima).", ephemeral=True)
    extra = f" por {minutos} min" if minutos else ""
    await interaction.response.send_message(f"{membro.mention}: {acao}{extra}. Motivo: {motivo}", ephemeral=True)
    await registrar_log(interaction.guild, f"🔨 {interaction.user.mention} → {acao}{extra} em {membro.mention}. Motivo: {motivo}")


@bot.tree.command(name="expulsar", description="Expulsa um membro")
@app_commands.guild_only()
@app_commands.default_permissions(kick_members=True)
async def expulsar(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Sem motivo informado"):
    await punir(interaction, membro, "expulsar", motivo)


@bot.tree.command(name="banir", description="Bane um membro")
@app_commands.guild_only()
@app_commands.default_permissions(ban_members=True)
async def banir(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Sem motivo informado"):
    await punir(interaction, membro, "banir", motivo)


@bot.tree.command(name="castigo", description="Deixa um membro sem falar por alguns minutos")
@app_commands.guild_only()
@app_commands.default_permissions(moderate_members=True)
async def castigo(interaction: discord.Interaction, membro: discord.Member,
                  minutos: app_commands.Range[int, 1, 40320], motivo: str = "Sem motivo informado"):
    await punir(interaction, membro, "castigo", motivo, minutos)


def main():
    if not ARQ_CONFIG.exists():
        sys.exit("Falta o arquivo config.json. Copie config.exemplo.json, renomeie e cole o token do bot.")
    token = json.loads(ARQ_CONFIG.read_text(encoding="utf-8")).get("token", "").strip()
    if not token or "COLE" in token:
        sys.exit("Cole o token do bot no config.json (veja o LEIA-ME).")
    try:
        bot.run(token)
    except discord.PrivilegedIntentsRequired:
        sys.exit("Ative 'Server Members Intent' e 'Message Content Intent' no Discord Developer Portal (aba Bot) e rode de novo.")
    except discord.LoginFailure:
        sys.exit("Token inválido. Gere um novo no Developer Portal (aba Bot > Reset Token) e cole no config.json.")


if __name__ == "__main__":
    main()
