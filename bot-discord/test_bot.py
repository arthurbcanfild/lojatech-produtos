"""Testa o bloqueio por plano, /ativar, /plano, os avisos de vencimento e os botões de ticket com objetos falsos
(sem conectar). Rode: python test_bot.py"""
import asyncio
import itertools
import sys
import tempfile
import time
from pathlib import Path

import discord
from discord.components import _component_factory
from discord.ui.view import ViewStore

import bot as B
import licencas

SEGREDO = b"segredo-de-teste"
tmp = Path(tempfile.mkdtemp())
B.ARQ_DADOS = tmp / "dados.json"
B.DADOS = B.carregar_dados()
B.SEGREDO = SEGREDO
B.LIBERADOS = [999]


class Resposta:
    def __init__(self):
        self.textos = []

    async def send_message(self, texto=None, **kw):
        self.textos.append(texto)


class Canal:
    def __init__(self):
        self.enviados = []

    def permissions_for(self, _):
        return type("P", (), {"send_messages": True})()

    async def send(self, texto=None, embed=None, **kw):
        self.enviados.append(embed.description if embed else texto)


class Servidor:
    def __init__(self, gid):
        self.id, self.name, self.me, self.owner, self.owner_id = gid, f"servidor {gid}", object(), None, None
        self.system_channel = Canal()

    def get_channel(self, _):
        return None

    def get_role(self, _):
        raise AssertionError("não devia chegar aqui")


class Comando:
    def __init__(self, nome):
        self.qualified_name = nome


class Interacao:
    def __init__(self, gid, comando=None):
        self.guild_id, self.guild = gid, Servidor(gid)
        self.command = Comando(comando) if comando else None
        self.response = Resposta()
        self.user = type("U", (), {"mention": "@admin"})()


async def principal():
    arvore = B.bot.tree
    assert isinstance(arvore, B.Arvore)
    arvore.add_command(B.grupo_config)  # o setup_hook faz isso ao ligar
    arvore.add_command(B.grupo_painel)
    nomes = {c.name for c in arvore.get_commands()}
    assert {"ativar", "plano", "ajuda", "config", "painel", "limpar", "banir"} <= nomes, nomes

    # sem plano: comandos bloqueados, menos ativar/plano/ajuda
    for cmd, passa in (("config logs", False), ("painel ticket", False), ("banir", False),
                       ("ativar", True), ("plano", True), ("ajuda", True)):
        i = Interacao(111, cmd)
        assert await arvore.interaction_check(i) is passa, cmd
        assert bool(i.response.textos) is (not passa), cmd
    # botões também
    i = Interacao(111)
    assert await B.sem_plano(i) and "não tem plano ativo" in i.response.textos[0]
    # servidor liberado passa sem plano
    assert await arvore.interaction_check(Interacao(999, "config logs"))
    assert not await B.sem_plano(Interacao(999))

    # boas-vindas não roda em servidor sem plano
    B.cfg(111)["boas_vindas"] = {"canal": 1, "mensagem": "oi", "cargo": 2}
    membro = type("M", (), {"guild": Servidor(111)})()
    await B.bot.on_member_join(membro)  # Servidor.get_role levantaria erro se seguisse

    # /ativar: inválido, válido, repetido
    i = Interacao(111, "ativar")
    await B.ativar.callback(i, "LT-AAAA-BBBB-CCCC-DDDD")
    assert "inválido" in i.response.textos[-1]
    codigo = licencas.gerar_codigo(SEGREDO, 30)
    await B.ativar.callback(i, codigo.lower())
    assert "Plano ativo até" in i.response.textos[-1], i.response.textos
    await B.ativar.callback(i, codigo)
    assert "já foi usado" in i.response.textos[-1]
    salvo = B.ARQ_DADOS.read_text(encoding="utf-8")
    assert '"111"' in salvo and "codigos_usados" in salvo, "ativação precisa ir para o arquivo"
    # agora o servidor passa
    assert await arvore.interaction_check(Interacao(111, "config logs"))
    assert not await B.sem_plano(Interacao(111))
    # /plano
    i = Interacao(111, "plano")
    await B.plano.callback(i)
    assert "Plano básico ativo até" in i.response.textos[-1]
    # plano Pro: com só o básico, os comandos Pro pedem o Pro; com código Pro, liberam
    for cmd in ("pro niveis", "rank", "ranking", "sugerir"):
        i = Interacao(111, cmd)
        assert await arvore.interaction_check(i) is False and "plano Pro" in i.response.textos[-1], cmd
    assert await arvore.interaction_check(Interacao(999, "pro automod")), "servidor liberado tem Pro"
    i = Interacao(111, "ativar")
    await B.ativar.callback(i, licencas.gerar_codigo(SEGREDO, 30, pro=True))
    assert "Plano **Pro** ativo até" in i.response.textos[-1] and "plano básico continua" in i.response.textos[-1]
    assert await arvore.interaction_check(Interacao(111, "pro niveis"))
    i = Interacao(111, "plano")
    await B.plano.callback(i)
    assert "Plano **Pro** ativo até" in i.response.textos[-1] and "Depois, plano básico até" in i.response.textos[-1]
    i = Interacao(222, "plano")
    await B.plano.callback(i)
    assert "não tem plano ativo" in i.response.textos[-1]
    i = Interacao(999, "plano")
    await B.plano.callback(i)
    assert "liberado" in i.response.textos[-1]

    # limite de tentativas: 5 por 10 min por servidor (já usamos 3 no 111)
    i = Interacao(333, "ativar")
    for _ in range(5):
        await B.ativar.callback(i, "errado")
    await B.ativar.callback(i, licencas.gerar_codigo(SEGREDO, 30))
    assert "Muitas tentativas" in i.response.textos[-1]

    # avisos de vencimento vão para o canal de sistema
    servidor = Servidor(111)
    B.bot.get_guild = lambda gid: servidor if int(gid) == 111 else None
    B.DADOS["licencas"]["111"]["ate"] = time.time() + 2 * licencas.DIA
    await B.verificar_planos.coro()
    assert len(servidor.system_channel.enviados) == 1 and "vence" in servidor.system_channel.enviados[0]
    await B.verificar_planos.coro()
    assert len(servidor.system_channel.enviados) == 1, "não repete o aviso"
    B.DADOS["licencas"]["111"]["ate"] = time.time() - 10
    await B.verificar_planos.coro()
    assert "venceu" in servidor.system_channel.enviados[-1]
    assert not B.servidor_ativo(111)

    # sem segredo no config (uso próprio), nada é bloqueado
    B.SEGREDO = b""
    assert await arvore.interaction_check(Interacao(444, "config logs"))
    print("ok  bloqueio, /ativar, /plano, limite de tentativas e avisos de vencimento")


# ---------- botões de ticket ----------

ids = itertools.count(5000)


class Cargo:
    def __init__(self, cid=None):
        self.id = cid or next(ids)
        self.mention = f"<@&{self.id}>"


class Categoria(discord.CategoryChannel):
    """Passa no isinstance(categoria, discord.CategoryChannel) do bot."""

    def __init__(self):
        self.id = next(ids)


class Membro:
    def __init__(self, nome, cargos=(), gerencia_canais=False):
        self.id, self.name, self.roles = next(ids), nome, list(cargos)
        self.mention = f"<@{self.id}>"
        self.guild_permissions = type("P", (), {"manage_channels": gerencia_canais})()


class CanalTicket:
    def __init__(self, nome, overwrites, topic, category):
        self.id, self.name, self.overwrites, self.topic, self.category = next(ids), nome, overwrites, topic, category
        self.mention, self.enviados, self.apagado = f"<#{self.id}>", [], False

    async def send(self, texto=None, embed=None, view=None, **kw):
        self.enviados.append((texto, embed, view))

    async def history(self, limit=None, oldest_first=False):
        for texto, _, _ in self.enviados:
            yield type("M", (), {"created_at": discord.utils.utcnow(), "author": "LojaTech", "content": texto})()

    async def delete(self, reason=None):
        self.apagado = True


class ServidorTicket:
    def __init__(self, gid, cargos=(), categorias=()):
        self.id, self.name = gid, f"servidor {gid}"
        self.default_role, self.me = Cargo(gid), Membro("LojaTech")
        self.cargos = {c.id: c for c in cargos}
        self.categorias = {c.id: c for c in categorias}
        self.text_channels, self.system_channel = [], None

    def get_role(self, rid):
        return self.cargos.get(rid)

    def get_channel(self, cid):
        return self.categorias.get(cid)

    async def create_text_channel(self, nome, overwrites=None, topic=None, category=None, **kw):
        canal = CanalTicket(nome, overwrites, topic, category)
        self.text_channels.append(canal)
        return canal


class InteracaoBotao:
    def __init__(self, guild, membro, canal=None):
        self.guild, self.guild_id, self.user, self.channel = guild, guild.id, membro, canal
        self.response = Resposta()


async def clicar(guild, membro, custom_id):
    """Faz o que o discord.py faz ao receber o clique: acha o DynamicItem pelo template e chama o callback."""
    achou = B.BotaoTicket.__discord_ui_compiled_template__.fullmatch(custom_id)
    assert achou, custom_id
    i = InteracaoBotao(guild, membro)
    item = await B.BotaoTicket.from_custom_id(i, None, achou)
    await item.callback(i)
    return i


async def tickets():
    B.SEGREDO = SEGREDO
    modelo = B.BotaoTicket.__discord_ui_compiled_template__
    assert modelo.fullmatch("ticket:abrir:123:0") and modelo.fullmatch("ticket:abrir:123:456")["categoria"] == "456"
    for outro in ("ticket:abrir", "ticket:abrir:123", "ticket:abrir:x:1", "ticket:fechar", "cargo:123"):
        assert modelo.fullmatch(outro) is None, outro
    assert B.BotaoTicket(1, 2).item.custom_id == "ticket:abrir:1:2"
    # o painel antigo continua com o custom_id fixo
    assert [b.custom_id for b in B.PainelTicket().children] == ["ticket:abrir"]

    # setup_hook registra o botão novo junto com os antigos
    class ArvoreFalsa:
        def add_command(self, _):
            pass

        async def sync(self):
            pass

    class BotFalso:
        def __init__(self):
            self.tree, self.views, self.dinamicos = ArvoreFalsa(), [], []

        def add_view(self, view):
            self.views.append(view)

        def add_dynamic_items(self, *itens):
            self.dinamicos += itens

        async def add_cog(self, cog):
            self.cogs = getattr(self, "cogs", []) + [cog]

    tarefas = (B.verificar_sorteios, B.verificar_planos, B.backup_diario)
    for t in tarefas:
        t.start = lambda *a, **k: None
    falso = BotFalso()
    try:
        await B.Bot.setup_hook(falso)
    finally:
        for t in tarefas:
            del t.start
    assert {B.BotaoCargo, B.BotaoSorteio, B.BotaoTicket} <= set(falso.dinamicos)
    assert set(B.pro.DINAMICOS) <= set(falso.dinamicos), "botões do Pro registrados"
    assert [type(c) for c in falso.cogs] == [B.pro.Pro], "módulo Pro carregado"
    assert {type(v) for v in falso.views} == {B.PainelTicket, B.FecharTicket}

    equipe, cat = Cargo(), Categoria()
    g = ServidorTicket(555, [equipe], [cat])
    aluno = Membro("Aluno_1")
    # sem plano: não cria canal
    i = await clicar(g, aluno, f"ticket:abrir:{equipe.id}:{cat.id}")
    assert "não tem plano ativo" in i.response.textos[-1] and not g.text_channels
    # com plano: canal na categoria do botão, visível para o membro e para a equipe do botão
    ok, _ = licencas.ativar(B.DADOS, 555, SEGREDO, licencas.gerar_codigo(SEGREDO, 30), time.time())
    assert ok
    i = await clicar(g, aluno, f"ticket:abrir:{equipe.id}:{cat.id}")
    canal, = g.text_channels
    assert "Ticket criado" in i.response.textos[-1]
    assert canal.category is cat and canal.topic == f"ticket:{aluno.id}" and canal.name == "ticket-aluno1"
    assert canal.overwrites[g.default_role].view_channel is False
    assert canal.overwrites[aluno].view_channel is True and canal.overwrites[equipe].view_channel is True
    texto, embed, view = canal.enviados[0]
    assert equipe.mention in texto and aluno.mention in texto
    assert embed.title == "Ticket aberto" and isinstance(view, B.FecharTicket)
    assert "ticket" not in B.cfg(555), "o botão não grava config"
    # segundo clique do mesmo membro: aponta o ticket aberto
    i = await clicar(g, aluno, f"ticket:abrir:{equipe.id}:{cat.id}")
    assert "já tem um ticket aberto" in i.response.textos[-1] and len(g.text_channels) == 1
    # 0 = sem equipe e sem categoria; cargo apagado também não quebra
    for custom_id in ("ticket:abrir:0:0", "ticket:abrir:987654321:0"):
        outro = Membro(f"membro-{custom_id[-3:]}")
        await clicar(g, outro, custom_id)
        canal_outro = g.text_channels[-1]
        assert canal_outro.category is None and canal_outro.topic == f"ticket:{outro.id}"
        assert set(canal_outro.overwrites) == {g.default_role, outro, g.me}

    # fechar: a equipe do botão fecha mesmo sem config e sem permissão de gerenciar canais
    antigo_sleep = B.asyncio.sleep

    async def sem_espera(_):
        pass

    B.asyncio.sleep = sem_espera
    try:
        curioso = Membro("curioso", [Cargo()])
        i = InteracaoBotao(g, curioso, canal)
        await B.FecharTicket().fechar.callback(i)
        assert "Só quem abriu" in i.response.textos[-1] and not canal.apagado
        monitor = Membro("monitor", [g.default_role, equipe])
        i = InteracaoBotao(g, monitor, canal)
        await B.FecharTicket().fechar.callback(i)
        assert "Fechando" in i.response.textos[-1] and canal.apagado
        # quem abriu fecha o próprio ticket; outro membro sem cargo não fecha
        i = InteracaoBotao(g, aluno, canal_outro)
        await B.FecharTicket().fechar.callback(i)
        assert "Só quem abriu" in i.response.textos[-1] and not canal_outro.apagado
        await B.FecharTicket().fechar.callback(InteracaoBotao(g, outro, canal_outro))
        assert canal_outro.apagado
    finally:
        B.asyncio.sleep = antigo_sleep

    # com /painel ticket configurado no servidor, a config vale (equipe, categoria e mensagem)
    outra_equipe = Cargo()
    g.cargos[outra_equipe.id] = outra_equipe
    B.cfg(555)["ticket"] = {"equipe": outra_equipe.id, "categoria": 0, "mensagem": "Mensagem da config"}
    novo = Membro("novo")
    await clicar(g, novo, f"ticket:abrir:{equipe.id}:{cat.id}")
    canal = g.text_channels[-1]
    assert outra_equipe in canal.overwrites and equipe not in canal.overwrites and canal.category is None
    assert canal.enviados[0][1].description == "Mensagem da config"
    # o botão antigo "ticket:abrir" segue funcionando com a config
    velho = Membro("velho")
    i = InteracaoBotao(g, velho)
    await B.PainelTicket().abrir.callback(i)
    assert "Ticket criado" in i.response.textos[-1] and outra_equipe in g.text_channels[-1].overwrites
    # e também bloqueia sem plano
    g2 = ServidorTicket(556, [equipe])
    i = InteracaoBotao(g2, Membro("x"))
    await B.PainelTicket().abrir.callback(i)
    assert "não tem plano ativo" in i.response.textos[-1] and not g2.text_channels
    print("ok  botão de ticket com equipe no custom_id, painel antigo, fechar pela equipe e setup_hook")


# ---------- painéis do montador (servidor temático), pelo roteador de verdade do discord.py ----------
# O montar.py (servidor-discord/) posta os painéis num servidor falso; os botões viram o payload que o Discord
# guarda; o clique passa pelo ViewStore do discord.py registrado pelo setup_hook. Cada botão tem que cair num
# lugar só, com os ids do servidor montado, e "ticket:abrir" (antigo) e "ticket:fechar" seguem no caminho deles.

PASTA_SERVIDOR = Path(__file__).resolve().parent.parent / "servidor-discord"
sys.path.append(str(PASTA_SERVIDOR))
import montar  # noqa: E402  (não conecta)
from test_montar import Servidor as ServidorMontador  # noqa: E402  (o servidor falso do montador)


class MsgPainel:
    """A mensagem do painel como volta do Discord: só os componentes (payload)."""

    def __init__(self, view):
        self.id, self.flags = 777, discord.MessageFlags()
        self.components = [_component_factory(linha) for linha in view.to_components()]


class MembroClique:
    def __init__(self):
        self.id, self.roles, self.mention, self.dados = 4242, [], "<@4242>", []
        self.guild_permissions = discord.Permissions.none()

    async def add_roles(self, cargo, reason=None):
        self.dados.append(("add", cargo.id))


class GuildClique:
    def __init__(self, gid):
        self.id = gid

    def get_role(self, rid):
        return type("C", (), {"id": rid, "mention": f"<@&{rid}>"})()


class InteracaoClique:
    def __init__(self, msg, custom_id, gid=31337):
        self.message, self.data = msg, {"custom_id": custom_id, "component_type": 2}
        self.guild_id, self.guild, self.user = gid, GuildClique(gid), MembroClique()
        self.channel = type("C", (), {"topic": "ticket:1", "overwrites": {}})()
        self.response = Resposta()


async def paineis_do_montador():
    B.SEGREDO = b""  # aqui o que importa é o roteamento; o bloqueio sem plano já foi testado acima
    store = ViewStore(None)

    class ArvoreFalsa:
        def add_command(self, _):
            pass

        async def sync(self):
            pass

    class BotFalso:
        tree = ArvoreFalsa()

        def add_view(self, view):
            store.add_view(view)

        def add_dynamic_items(self, *itens):
            store.add_dynamic_items(*itens)

        async def add_cog(self, cog):
            pass

    tarefas = (B.verificar_sorteios, B.verificar_planos, B.backup_diario)
    for t in tarefas:
        t.start = lambda *a, **k: None
    try:
        await B.Bot.setup_hook(BotFalso())
    finally:
        for t in tarefas:
            del t.start

    async def clicar_de_verdade(msg, custom_id):
        i = InteracaoClique(msg, custom_id)
        store.dispatch_view(2, custom_id, i)
        while pendentes := [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]:
            await asyncio.gather(*pendentes)  # as tarefas que o discord.py criou para o clique
        return i

    chamadas = []

    async def abrir_ticket_falso(interaction, equipe_id=0, categoria_id=0):
        chamadas.append((equipe_id, categoria_id))
        await interaction.response.send_message("ok")

    original, B.abrir_ticket = B.abrir_ticket, abrir_ticket_falso
    try:
        for tema in ("estudos", "estudio-edicao", "rp-anime", "faccao-rp"):
            m = montar.carregar_modelo(PASTA_SERVIDOR / "modelos" / f"{tema}.json", "Clã Teste")
            g = ServidorMontador()
            cargos, criados = await montar.montar(g, m, discord, paineis=True, log=lambda *_: None)
            b = m["bot"]
            # painel de cargos: cada botão dá exatamente o cargo criado, e nenhum abre ticket
            (_, view), = criados[b["painel_cargos"]["canal"]].paineis
            msg = MsgPainel(view)
            escolhiveis = [c["nome"] for c in m["cargos"] if c.get("escolhivel")]
            assert len(msg.components) <= 5 and len(view.children) == len(escolhiveis), tema
            for botao, nome in zip(view.children, escolhiveis):
                assert len(botao.custom_id) <= 100 and len(botao.label) <= 80
                i = await clicar_de_verdade(msg, botao.custom_id)
                assert i.user.dados == [("add", cargos[nome].id)], (tema, nome, i.user.dados)
                assert i.response.textos == [f"Cargo <@&{cargos[nome].id}> adicionado."], i.response.textos
            assert not chamadas, f"{tema}: botão de cargo abriu ticket"
            # painel de ticket: um clique, uma chamada, com a equipe e a categoria criadas
            (_, view), = criados[b["painel_ticket"]["canal"]].paineis
            botao, = view.children
            i = await clicar_de_verdade(MsgPainel(view), botao.custom_id)
            esperado = (cargos[b["painel_ticket"]["equipe"]].id, g.categoria(b["painel_ticket"]["categoria"]).id)
            assert chamadas == [esperado], (tema, chamadas, esperado)
            assert i.response.textos == ["ok"], "o painel antigo também respondeu ao botão novo"
            chamadas.clear()
        # painel antigo (/painel ticket): continua no PainelTicket, que usa a config (aqui, nenhuma: 0, 0)
        antigo = discord.ui.View(timeout=None)
        antigo.add_item(discord.ui.Button(label="Abrir ticket", custom_id="ticket:abrir"))
        i = await clicar_de_verdade(MsgPainel(antigo), "ticket:abrir")
        assert chamadas == [(0, 0)] and i.response.textos == ["ok"], chamadas
        chamadas.clear()
        # fechar ticket: não é confundido com o botão de abrir
        fechar = discord.ui.View(timeout=None)
        fechar.add_item(discord.ui.Button(label="Fechar ticket", custom_id="ticket:fechar"))
        i = await clicar_de_verdade(MsgPainel(fechar), "ticket:fechar")
        assert not chamadas and i.response.textos == ["Só quem abriu o ticket ou a equipe pode fechar."], i.response.textos
    finally:
        B.abrir_ticket = original
    print("ok  painéis do montador (4 temas) chegam ao bot.py pelo roteador do discord.py com os ids certos; "
          "ticket:abrir antigo e ticket:fechar seguem no caminho deles")


asyncio.run(principal())
asyncio.run(tickets())
asyncio.run(paineis_do_montador())
