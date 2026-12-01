"""Testa o bloqueio por plano, /ativar, /plano e os avisos de vencimento com objetos falsos (sem conectar).
Rode: python test_bot.py"""
import asyncio
import tempfile
import time
from pathlib import Path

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
    assert "Plano ativo até" in i.response.textos[-1]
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


asyncio.run(principal())
