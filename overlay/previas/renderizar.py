"""Gera as prévias PNG do anúncio a partir das cenas reais.

Abre cada página no Chrome headless em tempo real (protocolo de depuração), espera as animações
de entrada terminarem e captura a tela. Assim a imagem mostra o que o OBS mostra.
Uso: python previas/renderizar.py [nome.png ...]   (precisa de aiohttp)
Saída: imagens/*.png
"""
import asyncio, base64, functools, http.server, json, os, shutil, struct, subprocess, sys, tempfile, threading, urllib.request
from urllib.parse import quote
import aiohttp

CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "imagens")
BASE = "file:///" + RAIZ.replace("\\", "/")
PORTA = 9334
PORTA_HTTP = 8766  # o configurador é capturado como se estivesse hospedado (sem o aviso de arquivo local)
HTTP = f"http://127.0.0.1:{PORTA_HTTP}"

DEMO = "nome=" + quote("Nina Lumen") + "&" + "&".join(
    f"{r}=ninalumen" for r in ["twitch", "kick", "youtube", "tiktok", "insta", "discord"])

# (arquivo de saída, largura, altura, página?parâmetros, segundos de espera)
# 4,5 s: as entradas já terminaram e a barra ainda está na primeira rede (troca aos 6 s).
TAREFAS = [
    ("cena-comecando.png", 1920, 1080, f"comecando.html?{DEMO}&minutos=5", 4.5),
    ("cena-pausa.png", 1920, 1080, f"pausa.html?{DEMO}&minutos=3", 4.5),
    ("cena-encerrando.png", 1920, 1080, f"encerrando.html?{DEMO}", 4.5),
    ("cena-barra-redes.png", 1920, 1080, f"previas/palco.html?layout=barra&{DEMO}", 4.5),
    ("cena-moldura-webcam.png", 1920, 1080, f"previas/palco.html?layout=webcam&{DEMO}", 4.5),
    ("cena-moldura-chat.png", 1920, 1080, f"previas/palco.html?layout=chat&{DEMO}", 4.5),
    ("exemplo-completo.png", 1920, 1080, f"previas/palco.html?layout=completo&{DEMO}", 4.5),
    ("tema-arcade-comecando.png", 1920, 1080, f"comecando.html?{DEMO}&tema=arcade&minutos=5", 4.5),
    ("tema-minimal-comecando.png", 1920, 1080, f"comecando.html?{DEMO}&tema=minimal&minutos=5", 4.5),
    ("tema-arcade-completo.png", 1920, 1080, f"previas/palco.html?layout=completo&tema=arcade&{DEMO}", 4.5),
    ("tema-minimal-completo.png", 1920, 1080, f"previas/palco.html?layout=completo&tema=minimal&{DEMO}", 4.5),
    ("vertical-comecando.png", 1080, 1920, f"comecando.html?{DEMO}&formato=vertical&minutos=5", 4.5),
    ("vertical-completo.png", 1080, 1920, f"previas/palco.html?layout=completo&formato=vertical&{DEMO}", 4.5),
    ("vertical-encerrando-arcade.png", 1080, 1920, f"encerrando.html?{DEMO}&formato=vertical&tema=arcade", 4.5),
    ("configurador.png", 1440, 1000, f"{HTTP}/configurador.html?{DEMO}&minutos=5", 5.0),
    # capa e galeria do anúncio (1280x760), montadas com as imagens acima
    ("capa.png", 1280, 760, "previas/anuncio/capa.html", 2.0),
    ("galeria-1-cenas.png", 1280, 760, "previas/anuncio/galeria-1-cenas.html", 2.0),
    ("galeria-2-temas.png", 1280, 760, "previas/anuncio/galeria-2-temas.html", 2.0),
    ("galeria-3-vertical.png", 1280, 760, "previas/anuncio/galeria-3-vertical.html", 2.0),
    ("galeria-4-configurador.png", 1280, 760, "previas/anuncio/galeria-4-configurador.html", 2.0),
]


def tamanho_png(caminho):
    with open(caminho, "rb") as f:
        cab = f.read(24)
    return struct.unpack(">II", cab[16:24])


async def main(so):
    os.makedirs(SAIDA, exist_ok=True)
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", PORTA_HTTP), functools.partial(
        type("Quieto", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=RAIZ))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    perfil = tempfile.mkdtemp(prefix="ov-render-")
    proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                             f"--remote-debugging-port={PORTA}", f"--user-data-dir={perfil}",
                             "--window-size=1920,1920", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    try:
        pag = []
        for _ in range(60):
            try:
                pag = [a for a in json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORTA}/json/list")) if a["type"] == "page"]
                if pag:
                    break
            except Exception:
                pass
            await asyncio.sleep(0.25)
        async with aiohttp.ClientSession() as s:
            async with s.ws_connect(pag[0]["webSocketDebuggerUrl"], max_msg_size=0) as ws:
                n = 0

                async def cmd(metodo, **p):
                    nonlocal n
                    n += 1
                    meu = n
                    await ws.send_str(json.dumps({"id": meu, "method": metodo, "params": p}))
                    async for msg in ws:
                        d = json.loads(msg.data)
                        if d.get("id") == meu:
                            return d.get("result", {})

                await cmd("Page.enable")
                for nome, w, h, pagina, espera in TAREFAS:
                    if so and nome not in so:
                        continue
                    await cmd("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
                    await cmd("Page.navigate", url=pagina if pagina.startswith("http") else f"{BASE}/{pagina}")
                    await asyncio.sleep(espera)
                    r = await cmd("Page.captureScreenshot", format="png", captureBeyondViewport=False)
                    destino = os.path.join(SAIDA, nome)
                    with open(destino, "wb") as f:
                        f.write(base64.b64decode(r["data"]))
                    real = tamanho_png(destino)
                    print(f"{'ok ' if real == (w, h) else 'ERRO'} {nome} {real[0]}x{real[1]}")
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except Exception:
            proc.kill()
        shutil.rmtree(perfil, ignore_errors=True)
        servidor.shutdown()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
