"""Gera um lote de códigos de ativação e o texto para colar no estoque automático da GGMAX.

Uso:  python gerar_codigos.py 50            (50 códigos de 30 dias)
      python gerar_codigos.py 10 --dias 7

Na primeira vez, cria o "segredo_codigos" no config.json. O bot no ar precisa ter o MESMO segredo
(rode empacotar.py de novo e suba se o segredo for novo). Novos lotes com o mesmo segredo não precisam de deploy.
Saída em codigos/ (fora do git): lote-<data>.txt com os códigos e estoque-<data>.txt para a GGMAX,
um item por código, separados por @@@ (modo avançado > Separador).
"""
import argparse
import json
import secrets
import time
from pathlib import Path

import discord

import licencas

PASTA = Path(__file__).resolve().parent
CANDIDATOS = [PASTA / "config.json", PASTA.parent / "servidor-discord" / "config.json"]

# Só o que o bot usa: cargos, canais de ticket, moderação, mensagens e histórico do ticket
PERMISSOES = discord.Permissions(
    manage_roles=True, manage_channels=True, kick_members=True, ban_members=True, moderate_members=True,
    view_channel=True, send_messages=True, embed_links=True, attach_files=True, read_message_history=True,
    manage_messages=True, mention_everyone=True, add_reactions=True)


PERMISSOES_PRO = discord.Permissions(PERMISSOES.value)
PERMISSOES_PRO.update(move_members=True)  # sala de voz temporária move a pessoa para a sala nova


def link_convite(app_id, pro=False):
    perms = PERMISSOES_PRO if pro else PERMISSOES
    return (f"https://discord.com/oauth2/authorize?client_id={app_id}"
            f"&scope=bot+applications.commands&permissions={perms.value}")


def texto_entrega(codigo, dias, convite, pro=False):
    if pro:
        return (f"Obrigado pela compra! Seu código de {dias} dias do TecBot Pro (o bot da LojaTech):\n"
                f"{codigo}\n\n"
                "Como ativar:\n"
                f"1. Adicione o bot ao seu servidor (precisa ser administrador): {convite}\n"
                "2. No servidor, digite /ativar e cole o código.\n"
                "3. Em Configurações do servidor > Cargos, arraste o cargo do bot para cima dos cargos que ele vai dar.\n"
                "4. Use /ajuda: além do básico, o Pro tem os comandos /pro (salas de voz temporárias, níveis, "
                "verificação, moderação automática, logs detalhados, recrutamento, bate-ponto, sugestões e YouTube).\n\n"
                f"Se o bot já está no seu servidor, é só usar /ativar: os {dias} dias somam aos que faltam.\n"
                "Dúvidas, chame no chat do pedido.")
    return (f"Obrigado pela compra! Seu código de {dias} dias do TecBot (o bot da LojaTech):\n"
            f"{codigo}\n\n"
            "Como ativar:\n"
            f"1. Adicione o bot ao seu servidor (precisa ser administrador): {convite}\n"
            "2. No servidor, digite /ativar e cole o código.\n"
            "3. Em Configurações do servidor > Cargos, arraste o cargo do bot para cima dos cargos que ele vai dar.\n"
            "4. Use /ajuda para configurar boas-vindas, tickets, cargos, sorteios e moderação.\n\n"
            f"Se o bot já está no seu servidor, é só usar /ativar: os {dias} dias somam aos que faltam.\n"
            "Dúvidas, chame no chat do pedido.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("quantidade", type=int)
    p.add_argument("--dias", type=int, default=30)
    p.add_argument("--pro", action="store_true", help="códigos do plano Pro")
    a = p.parse_args()

    arq = next((c for c in CANDIDATOS if c.exists()), None)
    if arq is None:
        raise SystemExit("Falta config.json (com token e app_id).")
    cfg = json.loads(arq.read_text(encoding="utf-8"))
    if not cfg.get("app_id") or "COLE" in str(cfg["app_id"]):
        raise SystemExit(f"Falta o app_id em {arq}.")
    if not cfg.get("segredo_codigos"):
        cfg["segredo_codigos"] = secrets.token_hex(32)
        arq.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Segredo novo criado em {arq}. Rode empacotar.py e suba o bot antes de vender estes códigos.")
    segredo = cfg["segredo_codigos"].encode()

    codigos = [licencas.gerar_codigo(segredo, a.dias, pro=a.pro) for _ in range(a.quantidade)]
    assert all(licencas.ler_codigo_completo(segredo, c)[2] == a.pro for c in codigos)
    saida = PASTA / "codigos"
    saida.mkdir(exist_ok=True)
    data = time.strftime("%Y%m%d-%H%M%S") + ("-pro" if a.pro else "")
    (saida / f"lote-{data}.txt").write_text("\n".join(codigos) + "\n", encoding="utf-8")
    convite = link_convite(cfg["app_id"], a.pro)
    estoque = "\n@@@\n".join(texto_entrega(c, a.dias, convite, a.pro) for c in codigos)
    (saida / f"estoque-{data}.txt").write_text(estoque, encoding="utf-8")
    print(f"{len(codigos)} códigos{' Pro' if a.pro else ''} de {a.dias} dias em {saida / f'lote-{data}.txt'}")
    print(f"Texto do estoque automático: {saida / f'estoque-{data}.txt'}")
    print(f"Link de convite: {convite}")


if __name__ == "__main__":
    main()
