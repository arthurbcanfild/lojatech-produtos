"""Monta o .zip para subir o bot na Discloud (painel > Upload, ou commit para atualizar).

Uso:  python empacotar.py [--liberar ID_DO_SERVIDOR ...] [--canal-backup ID_DO_CANAL]

O zip leva bot.py, licencas.py, requirements.txt, discloud.config e um config.json com token, app_id,
segredo_codigos e as opções de venda. NÃO leva dados.json: assim uma atualização (commit) não apaga as
ativações dos clientes. O zip contém o token: fica em dist/ (fora do git) e não deve ser enviado a ninguém.
"""
import argparse
import json
import zipfile
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CANDIDATOS = [PASTA / "config.json", PASTA.parent / "servidor-discord" / "config.json"]
ARQUIVOS = ["bot.py", "licencas.py", "pro.py", "requirements.txt", "discloud.config"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--liberar", nargs="*", default=None, help="IDs de servidores nossos que não precisam de plano")
    p.add_argument("--canal-backup", default=None, help="ID do canal (num servidor nosso) que recebe os backups")
    p.add_argument("--plano", choices=["free", "gold", "platinum"], default="platinum",
                   help="plano da Discloud: free (100 MB, sem reinício), gold (256 MB, sem reinício), "
                        "platinum (256 MB, reinicia sozinho; é o que está no discloud.config)")
    a = p.parse_args()

    arq = next((c for c in CANDIDATOS if c.exists()), None)
    if arq is None:
        raise SystemExit("Falta config.json.")
    cfg = json.loads(arq.read_text(encoding="utf-8"))
    for chave in ("token", "app_id", "segredo_codigos"):
        if not cfg.get(chave) or "COLE" in str(cfg[chave]):
            raise SystemExit(f"Falta {chave} em {arq}." + (" Rode gerar_codigos.py uma vez." if chave == "segredo_codigos" else ""))
    if a.liberar is not None:
        cfg["servidores_liberados"] = [int(x) for x in a.liberar]
    if a.canal_backup is not None:
        cfg["canal_backup"] = int(a.canal_backup)
    arq.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    publicado = {k: cfg[k] for k in ("token", "app_id", "segredo_codigos")}
    for k in ("servidores_liberados", "canal_backup", "onde_comprar"):
        if k in cfg:
            publicado[k] = cfg[k]
    destino = PASTA / "dist" / "bot-lojatech.zip"
    destino.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in ARQUIVOS:
            if nome == "discloud.config" and a.plano != "platinum":
                troca = {"RAM": "RAM=100" if a.plano == "free" else "RAM=256", "AUTORESTART": "AUTORESTART=false"}
                linhas = (PASTA / nome).read_text(encoding="utf-8").splitlines()
                texto = "\n".join(troca.get(l.split("=", 1)[0], l) for l in linhas) + "\n"
                z.writestr(nome, texto)
            else:
                z.write(PASTA / nome, nome)
        z.writestr("config.json", json.dumps(publicado, ensure_ascii=False, indent=2))
    print(f"Pronto: {destino}")
    print(f"Servidores liberados: {publicado.get('servidores_liberados', [])} | canal de backup: {publicado.get('canal_backup', 'nenhum')}")


if __name__ == "__main__":
    main()
