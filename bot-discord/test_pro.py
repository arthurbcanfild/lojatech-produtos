"""Testes do plano Pro (pro.py) com objetos falsos, sem conectar no Discord. Rode: python test_pro.py"""
import asyncio
import random
import types

import pro as P

# ---------------- regras ----------------

def test_niveis():
    assert P.nivel_de(0) == (0, 0, 100)
    assert P.nivel_de(99) == (0, 99, 100)
    assert P.nivel_de(100) == (1, 0, 155)
    assert P.nivel_de(255) == (2, 0, 220)
    assert P.nivel_de(254) == (1, 154, 155)
    reg = {}
    assert P.ganhar_xp(reg, 1000, 20) == 0 and reg == {"xp": 20, "ult": 1000}
    assert P.ganhar_xp(reg, 1030, 20) is None, "1 ganho por minuto"
    assert reg["xp"] == 20
    reg["xp"] = 95
    assert P.ganhar_xp(reg, 1061, 10) == 1, "subiu para o nível 1"
    reg["xp"] = 90
    assert P.ganhar_xp({"xp": 90, "ult": 0}, 5000, 500) == 3, "590 XP: pula do 0 para o 3 (o 3 começa em 475)"


def test_automod():
    conf = {"convites": True, "links": False, "maiusculas": True}
    assert P.motivo_automod("entra aí discord.gg/abc123", conf) == "convite de outro servidor"
    assert P.motivo_automod("https://discord.com/invite/xyz", conf) == "convite de outro servidor"
    assert P.motivo_automod("olha https://exemplo.com", conf) is None, "links desligado"
    assert P.motivo_automod("olha https://exemplo.com", {"links": True}) == "link"
    assert P.motivo_automod("www.site.com.br", {"links": True}) == "link"
    assert P.motivo_automod("OLHA ISSO AQUI GENTE AGORA", conf) == "excesso de maiúsculas"
    assert P.motivo_automod("OK", conf) is None, "texto curto não conta"
    assert P.motivo_automod("GG pessoal, boa partida hoje", conf) is None
    assert P.motivo_automod("discord.gg/abc", {}) is None, "tudo desligado"
    j = P.Janela(limite=5, segundos=6)
    assert not any(j.registrar("a", 100 + i * 0.5) for i in range(5))
    assert j.registrar("a", 102.6), "6ª mensagem em 6 s é spam"
    assert not j.registrar("b", 102.6), "outra pessoa não conta"
    assert not j.registrar("a", 200), "depois da janela zera"


FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns="http://www.w3.org/2005/Atom">
 <entry><yt:videoId>vid3</yt:videoId><title>Terceiro</title><link rel="alternate" href="https://www.youtube.com/watch?v=vid3"/></entry>
 <entry><yt:videoId>vid2</yt:videoId><title>Segundo</title><link rel="alternate" href="https://www.youtube.com/watch?v=vid2"/></entry>
 <entry><yt:videoId>vid1</yt:videoId><title>Primeiro</title><link rel="alternate" href="https://www.youtube.com/watch?v=vid1"/></entry>
</feed>"""


def test_youtube():
    v = P.ler_feed(FEED)
    assert [x["id"] for x in v] == ["vid3", "vid2", "vid1"] and v[0]["titulo"] == "Terceiro"
    assert v[0]["link"].endswith("v=vid3")
    assert P.videos_novos(v, None) == [], "primeira leitura só guarda"
    assert P.videos_novos(v, "vid3") == []
    assert [x["id"] for x in P.videos_novos(v, "vid2")] == ["vid3"]
    assert [x["id"] for x in P.videos_novos(v, "vid1")] == ["vid2", "vid3"], "do mais antigo ao mais novo"
    assert [x["id"] for x in P.videos_novos(v, "sumiu")] == ["vid3"], "não inunda o canal"
    assert P.RE_CANAL_YT.match("UC" + "a" * 22) and not P.RE_CANAL_YT.match("@canal")


def test_ponto_e_perguntas():
    s = [[100, 200], [300, 400]]
    assert P.segundos_no_periodo(s, None, 0, 1000) == 200
    assert P.segundos_no_periodo(s, None, 150, 1000) == 150, "corta no início do período"
    assert P.segundos_no_periodo(s, 900, 0, 1000) == 300, "turno aberto conta até agora"
    assert P.horas_texto(3600 + 5 * 60) == "1h05"
    assert P.ler_perguntas(" Nome no jogo ; Idade;;Por que quer entrar ") == ["Nome no jogo", "Idade", "Por que quer entrar"]
    assert len(P.ler_perguntas(";".join(f"p{i}" for i in range(8)))) == 5
    assert len(P.ler_perguntas("x" * 80)[0]) == 45
    try:
        P.ler_perguntas(" ; ")
        raise AssertionError("devia recusar")
    except ValueError:
        pass


# ---------------- Cog com objetos falsos ----------------

class Perms:
    def __init__(self, **kw):
        self.manage_messages = kw.get("manage_messages", False)
        self.manage_roles = kw.get("manage_roles", False)


class Canal:
    def __init__(self, cid, nome="geral", membros=None, categoria=None):
        self.id, self.name, self.mention = cid, nome, f"#{nome}"
        self.members, self.category, self.overwrites = membros or [], categoria, {}
        self.enviados, self.apagado = [], False

    async def send(self, texto=None, **kw):
        self.enviados.append(texto or (kw.get("embed").description if kw.get("embed") else ""))
        return types.SimpleNamespace(id=999, add_reaction=self._noop, edit=self._noop)

    async def _noop(self, *a, **kw):
        pass

    async def delete(self, reason=None):
        self.apagado = True


class Cargo:
    def __init__(self, cid):
        self.id, self.mention = cid, f"@cargo{cid}"


class Servidor:
    def __init__(self, gid):
        self.id, self.name = gid, f"servidor {gid}"
        self.canais, self.cargos, self.membros, self.criados = {}, {}, {}, []

    def get_channel(self, cid):
        return self.canais.get(cid)

    def get_role(self, cid):
        return self.cargos.get(cid)

    def get_member(self, uid):
        return self.membros.get(uid)

    async def create_voice_channel(self, nome, **kw):
        c = Canal(5000 + len(self.criados), nome, categoria=kw.get("category"))
        self.criados.append(c)
        return c


class Membro:
    def __init__(self, uid, guild, **perms):
        self.id, self.guild, self.bot = uid, guild, False
        self.mention, self.display_name = f"<@{uid}>", f"membro{uid}"
        self.guild_permissions = Perms(**perms)
        self.roles, self.movido, self.castigo, self.dms = [], None, None, []

    async def add_roles(self, *cargos, reason=None):
        self.roles.extend(cargos)

    async def move_to(self, canal, reason=None):
        self.movido = canal

    async def timeout(self, ate, reason=None):
        self.castigo = ate

    async def send(self, texto):
        self.dms.append(texto)


class Mensagem:
    def __init__(self, autor, canal, texto):
        self.author, self.channel, self.content, self.guild = autor, canal, texto, autor.guild
        self.apagada = False

    async def delete(self):
        self.apagada = True


class Resposta:
    def __init__(self):
        self.textos, self.editado = [], None

    async def send_message(self, texto=None, **kw):
        self.textos.append(texto if texto is not None else kw.get("embed").description)

    async def edit_message(self, **kw):
        self.editado = kw


def montar(ativos):
    dados = {"servidores": {}}
    logs = []

    async def registrar_log(guild, texto, arquivo=None):
        logs.append(texto)

    cog = P.Pro(bot=None, dados=dados, salvar=lambda: None,
                cfg=lambda gid: dados["servidores"].setdefault(str(gid), {}),
                pro_ativo=lambda gid: int(gid) in ativos, registrar_log=registrar_log, rng=random.Random(1))
    return cog, dados, logs


async def cenarios():
    cog, dados, logs = montar(ativos={1})
    g = Servidor(1)
    geral = Canal(10)
    g.canais[10] = geral

    # moderação automática
    cog.conf(1)["automod"] = {"convites": True, "links": False, "maiusculas": False, "spam": True, "castigo": 5}
    m = Membro(100, g)
    msg = Mensagem(m, geral, "vem pro meu server discord.gg/abc")
    await cog.on_message(msg)
    assert msg.apagada and "convite" in geral.enviados[-1] and "Moderação automática" in logs[-1]
    staff = Membro(101, g, manage_messages=True)
    msg = Mensagem(staff, geral, "discord.gg/oficial")
    await cog.on_message(msg)
    assert not msg.apagada, "staff não é moderada"
    spammer = Membro(102, g)
    for i in range(6):
        msg = Mensagem(spammer, geral, f"oi {i}")
        await cog.on_message(msg)
    assert msg.apagada and spammer.castigo is not None, "6ª mensagem em seguida: apaga e castiga"

    # níveis
    cog.conf(1)["automod"] = {}
    cog.conf(1)["niveis"] = {"ativo": True, "canal": 0, "cargos": {"1": 77}}
    g.cargos[77] = Cargo(77)
    falador = Membro(103, g)
    dados["xp"]["1"] = {"103": {"xp": 95, "ult": 0}}
    await cog.on_message(Mensagem(falador, geral, "bom dia"))
    assert "nível **1**" in geral.enviados[-1] and g.cargos[77] in falador.roles
    xp_antes = dados["xp"]["1"]["103"]["xp"]
    await cog.on_message(Mensagem(falador, geral, "de novo"))
    assert dados["xp"]["1"]["103"]["xp"] == xp_antes, "espera 1 minuto"

    # servidor sem Pro: nada acontece
    g2 = Servidor(2)
    c2 = Canal(20)
    cog.conf(2)["automod"] = {"convites": True}
    msg = Mensagem(Membro(200, g2), c2, "discord.gg/x")
    await cog.on_message(msg)
    assert not msg.apagada

    # /rank e /ranking
    inter = types.SimpleNamespace(guild_id=1, user=falador, response=Resposta())
    await P.Pro.rank.callback(cog, inter, None)
    assert "Nível 1" in inter.response.textos[-1] and "1º no ranking" in inter.response.textos[-1]
    await P.Pro.ranking.callback(cog, inter)
    assert "<@103>" in inter.response.textos[-1]

    # bate-ponto
    assert "entrou" in cog.bater_ponto(1, 103, True, 1000)
    assert "já está em serviço" in cog.bater_ponto(1, 103, True, 1100)
    assert "1h00" in cog.bater_ponto(1, 103, False, 4600)
    assert "não está em serviço" in cog.bater_ponto(1, 103, False, 4700)
    assert dados["ponto"]["1"]["103"]["sessoes"] == [[1000, 4600]]

    # sala de voz temporária
    cog.conf(1)["voz_gatilho"] = 30
    gatilho = Canal(30, "➕ Criar sala")
    pessoa = Membro(104, g)
    vazio = types.SimpleNamespace(channel=None)
    await cog.on_voice_state_update(pessoa, vazio, types.SimpleNamespace(channel=gatilho))
    sala = g.criados[0]
    assert pessoa.movido is sala and str(sala.id) in dados["voz_temp"] and "Sala de membro104" in sala.name
    await cog.on_voice_state_update(pessoa, types.SimpleNamespace(channel=sala), vazio)
    assert sala.apagado and str(sala.id) not in dados["voz_temp"], "sala vazia é apagada"

    # logs detalhados
    cog.conf(1)["logs_detalhados"] = True
    await cog.on_message_delete(Mensagem(falador, geral, "texto apagado"))
    assert "apagada" in logs[-1] and "texto apagado" in logs[-1]
    antes, depois = Mensagem(falador, geral, "antes"), Mensagem(falador, geral, "depois")
    await cog.on_message_edit(antes, depois)
    assert "Antes:** antes" in logs[-1]

    # botões: verificação e recrutamento
    g.cargos[88] = Cargo(88)
    novato = Membro(105, g)
    inter = types.SimpleNamespace(guild_id=1, guild=g, user=novato, response=Resposta())
    await P.BotaoVerificar(88).callback(inter)
    assert g.cargos[88] in novato.roles and "Verificado" in inter.response.textos[-1]
    inter2 = types.SimpleNamespace(guild_id=2, guild=g2, user=Membro(201, g2), response=Resposta())
    await P.BotaoVerificar(88).callback(inter2)
    assert "plano Pro" in inter2.response.textos[-1], "sem Pro o botão não funciona"

    dados["formularios"]["555"] = {"guild": 1, "avaliacao": 10, "cargo": 88, "perguntas": ["Nome"], "titulo": "Recrutamento"}
    candidato = Membro(106, g)
    g.membros[106] = candidato
    avaliador = Membro(107, g, manage_roles=True)
    embed = types.SimpleNamespace(color=None, footer=None, set_footer=lambda text: setattr(embed, "footer", text))
    inter = types.SimpleNamespace(guild_id=1, guild=g, user=avaliador, response=Resposta(),
                                  message=types.SimpleNamespace(embeds=[embed]))
    await P.BotaoAvaliar("ok", 555, 106).callback(inter)
    assert g.cargos[88] in candidato.roles and "aprovada" in candidato.dms[-1] and inter.response.editado
    curioso = Membro(108, g)
    inter = types.SimpleNamespace(guild_id=1, guild=g, user=curioso, response=Resposta(),
                                  message=types.SimpleNamespace(embeds=[embed]))
    await P.BotaoAvaliar("no", 555, 106).callback(inter)
    assert "Só quem pode gerenciar cargos" in inter.response.textos[-1]
    print("ok  moderação, níveis, ranking, ponto, voz temporária, logs, verificação e recrutamento")


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("test_"):
            f()
            print("ok ", nome)
    asyncio.run(cenarios())
