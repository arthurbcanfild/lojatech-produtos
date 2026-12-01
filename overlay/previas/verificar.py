"""Teste em tempo real (sem tempo virtual) das cenas, pelo protocolo de depuração do Chrome.

Confere: nenhuma exceção de JavaScript em cada página, a contagem andando, a barra trocando de rede,
o configurador gerando as URLs certas e o fundo transparente nas sobreposições.
Uso: python previas/verificar.py   (precisa de aiohttp)
"""
import asyncio, datetime, json, os, shutil, subprocess, tempfile, urllib.request
from urllib.parse import quote
import aiohttp

CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "file:///" + RAIZ.replace("\\", "/")
PORTA = 9333
DEMO = "nome=" + quote("Nina Lumen") + "&twitch=ninalumen&kick=ninalumen&tiktok=ninalumen&insta=ninalumen"

VERTICAL = {"comecando": (1080, 1920), "pausa": (1080, 1920), "encerrando": (1080, 1920),
            "barra-redes": (1000, 130), "moldura-webcam": (960, 540), "moldura-chat": (960, 520)}
HORIZONTAL = {"comecando": (1920, 1080), "pausa": (1920, 1080), "encerrando": (1920, 1080),
              "barra-redes": (1000, 110), "moldura-webcam": (640, 360), "moldura-chat": (460, 720)}

ALFA_JS = """(async function(){
  var i = new Image(); i.src = 'data:image/png;base64,%s'; await i.decode();
  var c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
  var x = c.getContext('2d'); x.drawImage(i, 0, 0);
  var px = function(a, b) { return x.getImageData(a, b, 1, 1).data[3]; };
  return [px(Math.round(i.width/2), Math.round(i.height*0.6)), px(1, 1)];
})()"""


class Aba:
    def __init__(self, ws):
        self.ws, self.n, self.erros, self.pend = ws, 0, [], {}

    async def ouvir(self):
        async for msg in self.ws:
            d = json.loads(msg.data)
            if "id" in d and d["id"] in self.pend:
                self.pend.pop(d["id"]).set_result(d)
            elif d.get("method") == "Runtime.exceptionThrown":
                self.erros.append(d["params"]["exceptionDetails"].get("exception", {}).get("description", "erro"))
            elif d.get("method") == "Log.entryAdded" and d["params"]["entry"]["level"] == "error":
                self.erros.append(d["params"]["entry"].get("text", "erro"))

    async def cmd(self, metodo, **p):
        self.n += 1
        f = asyncio.get_event_loop().create_future()
        self.pend[self.n] = f
        await self.ws.send_str(json.dumps({"id": self.n, "method": metodo, "params": p}))
        return (await asyncio.wait_for(f, 30)).get("result", {})

    async def js(self, expr):
        r = await self.cmd("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        return r.get("result", {}).get("value")

    async def abrir(self, url, w, h, espera=2.5):
        self.erros = []
        await self.cmd("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
        await self.cmd("Page.navigate", url=url)
        await asyncio.sleep(espera)


def ok(cond, txt):
    print(("ok      " if cond else "FALHOU  ") + txt)
    return bool(cond)


async def main():
    perfil = tempfile.mkdtemp(prefix="ov-cdp-")
    proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", f"--remote-debugging-port={PORTA}",
                             f"--user-data-dir={perfil}", "--window-size=1920,1080", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    tudo = True
    try:
        pag = []
        for _ in range(60):
            try:
                alvos = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORTA}/json/list"))
                pag = [a for a in alvos if a["type"] == "page"]
                if pag:
                    break
            except Exception:
                pass
            await asyncio.sleep(0.25)
        async with aiohttp.ClientSession() as s:
            async with s.ws_connect(pag[0]["webSocketDebuggerUrl"], max_msg_size=0) as ws:
                a = Aba(ws)
                tarefa = asyncio.create_task(a.ouvir())
                for m in ("Runtime.enable", "Page.enable", "Log.enable"):
                    await a.cmd(m)

                # 6 cenas x 3 temas x 2 formatos
                for tema in ("neon", "arcade", "minimal"):
                    for formato, tams in (("horizontal", HORIZONTAL), ("vertical", VERTICAL)):
                        for nome, (w, h) in tams.items():
                            await a.abrir(f"{BASE}/{nome}.html?{DEMO}&tema={tema}&formato={formato}&minutos=2", w, h, 1.5)
                            cabe = await a.js("document.documentElement.scrollWidth <= innerWidth + 1 && document.documentElement.scrollHeight <= innerHeight + 1")
                            tudo &= ok(not a.erros and cabe, f"{nome} {tema} {formato}: sem erro de JS e sem rolagem" + (f" {a.erros}" if a.erros else ""))

                # Contagem anda em tempo real
                await a.abrir(f"{BASE}/comecando.html?{DEMO}&minutos=5", 1920, 1080)
                t1 = await a.js("document.getElementById('tempo').textContent")
                await asyncio.sleep(3)
                t2 = await a.js("document.getElementById('tempo').textContent")
                tudo &= ok(t1 != t2 and t1.startswith("04:5"), f"contagem anda: {t1} -> {t2}")
                await a.abrir(f"{BASE}/comecando.html?{DEMO}", 1920, 1080)
                sem = await a.js("getComputedStyle(document.getElementById('carregando')).display !== 'none' && getComputedStyle(document.getElementById('tempo').parentNode).display === 'none'")
                tudo &= ok(sem, "sem ?minutos mostra 'Preparando a live'")
                await a.abrir(f"{BASE}/comecando.html?{DEMO}&hora=23:59", 1920, 1080)
                hv = await a.js("document.getElementById('tempo').textContent")
                tudo &= ok(bool(hv) and hv != "--:--", f"?hora=23:59 mostra contagem: {hv}")
                await a.abrir(f"{BASE}/pausa.html?{DEMO}&minutos=0.05", 1920, 1080, 4.5)
                fim = await a.js("document.getElementById('rot').textContent + ' / ' + document.getElementById('tempo').textContent")
                tudo &= ok(fim == "Voltando / Agora", f"pausa ao zerar: {fim}")
                # Horário que já passou há mais de 12 h conta até o mesmo horário de amanhã (ex.: 00:30 configurado às 23:00)
                alvo = (datetime.datetime.now() - datetime.timedelta(hours=13)).strftime("%H:%M")
                await a.abrir(f"{BASE}/comecando.html?{DEMO}&hora={alvo}", 1920, 1080)
                hv = await a.js("document.getElementById('tempo').textContent")
                tudo &= ok(hv.startswith("10:") or hv.startswith("11:"), f"?hora={alvo} (13 h atrás) conta até amanhã: {hv}")

                # Texto com HTML na URL aparece como texto (sem virar elemento) e acentos funcionam
                inj = quote('<img src=x onerror="alert(1)">Ação & "ç"')
                await a.abrir(f"{BASE}/comecando.html?nome={inj}&frase={inj}&twitch={inj}", 1920, 1080)
                r = await a.js("[document.querySelectorAll('img').length, document.querySelector('[data-ov=nome]').textContent]")
                tudo &= ok(r[0] == 0 and r[1] == '<img src=x onerror="alert(1)">Ação & "ç"' and not a.erros, f"HTML na URL vira texto: {r}")

                # Muitas redes com @ longo: o conteúdo sobe e não fica por baixo das redes
                longo = "&".join(f"{k}=nome_muito_comprido_mesmo_2026" for k in ("twitch", "kick", "youtube", "tiktok", "insta", "x", "discord"))
                frase = quote("Hoje: ranked até o diamante com os inscritos e sorteio")
                sobre_js = """(function(){var a=document.querySelector('.rodape .redes').getBoundingClientRect(),n=0;
                  document.querySelectorAll('.conteudo .col > *').forEach(function(c){if(getComputedStyle(c).display==='none')return;var b=c.getBoundingClientRect();
                  if(b.width&&b.bottom>a.top&&b.top<a.bottom&&b.right>a.left&&b.left<a.right)n++;});return n})()"""
                for tema, formato, (w, h) in (("neon", "horizontal", (1920, 1080)), ("arcade", "vertical", (1080, 1920)), ("minimal", "vertical", (1080, 1920))):
                    await a.abrir(f"{BASE}/comecando.html?nome=Nina&tema={tema}&formato={formato}&minutos=5&frase={frase}&{longo}", w, h, 3)
                    n = await a.js(sobre_js)
                    tudo &= ok(n == 0, f"7 redes com @ longo, {tema} {formato}: conteúdo não fica por baixo das redes ({n} sobreposições)")

                # Barra troca de rede
                await a.abrir(f"{BASE}/barra-redes.html?{DEMO}&tempo=3", 1000, 110, 1.0)
                q = "(function(){var e=document.querySelector('.b-item.ativo');return e?e.querySelector('.b-rede').textContent:null})()"
                r1 = await a.js(q)
                await asyncio.sleep(3.2)
                r2 = await a.js(q)
                await asyncio.sleep(3.2)
                r3 = await a.js(q)
                await asyncio.sleep(1.0)
                vis = await a.js("getComputedStyle(document.querySelector('.b-item.ativo')).opacity")
                tudo &= ok(r1 == "Twitch" and r2 == "Kick" and r3 == "TikTok" and vis == "1", f"barra alterna: {r1} -> {r2} -> {r3} (opacidade {vis})")
                await a.abrir(f"{BASE}/barra-redes.html?nome=Nina", 1000, 110)
                r0 = await a.js("document.querySelector('.b-arroba').textContent")
                tudo &= ok(r0 == "Nina", f"barra sem redes mostra o nome: {r0}")

                # Fundo transparente nas sobreposições
                await a.cmd("Emulation.setDefaultBackgroundColorOverride", color={"r": 0, "g": 0, "b": 0, "a": 0})
                for nome in ("moldura-webcam", "moldura-chat", "barra-redes"):
                    w, h = HORIZONTAL[nome]
                    await a.abrir(f"{BASE}/{nome}.html?{DEMO}", w, h)
                    img = await a.cmd("Page.captureScreenshot", format="png")
                    alfa = await a.js(ALFA_JS % img["data"])
                    if nome == "barra-redes":
                        tudo &= ok(alfa[1] == 0, f"{nome}: canto transparente (alfa {alfa[1]})")
                    else:
                        # o canto pode ter um resto do brilho (neon), por isso aceita alfa baixo ali
                        tudo &= ok(alfa[0] == 0 and alfa[1] <= 30, f"{nome}: meio transparente (alfa {alfa[0]}), canto só com brilho leve (alfa {alfa[1]})")
                await a.cmd("Emulation.setDefaultBackgroundColorOverride")

                # Configurador
                await a.abrir(f"{BASE}/configurador.html?{DEMO}&tema=arcade&formato=vertical&minutos=5&tempo=8&cor=%2300c2ff", 1440, 1000, 3)
                urls = await a.js("Array.from(document.querySelectorAll('.url')).map(function(e){return e.value})")
                tudo &= ok(len(urls) == 6, f"configurador gera {len(urls)} URLs")
                u0, u3 = urls[0], urls[3]
                tudo &= ok(all(k in u0 for k in ("comecando.html?", "tema=arcade", "formato=vertical", "minutos=5", "cor=%2300c2ff", "nome=Nina%20Lumen", "twitch=ninalumen")),
                           "URL do começando tem nome, tema, formato, cor, redes e minutos")
                tudo &= ok("barra-redes.html?" in u3 and "tempo=8" in u3 and "minutos" not in u3, "URL da barra tem tempo e não tem minutos")
                tudo &= ok("twitch=" not in urls[4], "URL da moldura da câmera não leva as redes")
                tam = await a.js("Array.from(document.querySelectorAll('.tam')).map(function(e){return e.textContent})")
                tudo &= ok(tam[0] == "Largura 1080 · Altura 1920" and tam[3] == "Largura 1000 · Altura 130", f"tamanhos no vertical: {tam[0]} / {tam[3]}")
                srcs = await a.js("Array.from(document.querySelectorAll('.prev iframe')).map(function(e){return e.getAttribute('src')})")
                tudo &= ok(srcs == urls, "prévias usam as mesmas URLs que são copiadas")
                await a.js("var n=document.querySelector('[name=nome]'); n.value='Outro Nome'; n.dispatchEvent(new Event('input',{bubbles:true})); true")
                await asyncio.sleep(0.8)
                u0b = await a.js("document.querySelector('.url').value")
                tudo &= ok("nome=Outro%20Nome" in u0b, "digitar o nome atualiza a URL")
                await a.js("document.getElementById('t-minimal').click(); true")
                await asyncio.sleep(0.8)
                u0c = await a.js("document.querySelector('.url').value")
                tudo &= ok("tema=minimal" in u0c and "cor2" not in u0c, "trocar o tema atualiza a URL (sem cor2 quando não marcada)")
                tudo &= ok(not a.erros, f"configurador sem erro de JS {a.erros if a.erros else ''}")
                # o configurador lembra a última configuração neste navegador
                await a.abrir(f"{BASE}/configurador.html", 1440, 1000)
                lembra = await a.js("document.querySelector('[name=nome]').value")
                tudo &= ok(lembra == "Outro Nome", f"configurador lembra o que foi digitado: {lembra}")
                # valor estranho na URL do configurador (aspas, colchete, HTML) não quebra a página
                await a.abrir(f"{BASE}/configurador.html?tema=" + quote('a"]b') + "&nome=" + quote("<b>João</b>"), 1440, 1000, 3)
                r = await a.js("[document.querySelectorAll('.url').length, document.querySelector('.url').value, document.querySelectorAll('main b').length]")
                tudo &= ok(not a.erros and r[0] == 6 and "tema=neon" in r[1] and "nome=%3Cb%3EJo%C3%A3o%3C%2Fb%3E" in r[1] and r[2] == 0,
                           f"configurador aguenta tema inválido e HTML no nome {a.erros if a.erros else ''}")
                # telas estreitas
                await a.abrir(f"{BASE}/configurador.html", 560, 900)
                rol = await a.js("document.documentElement.scrollWidth <= innerWidth")
                tudo &= ok(rol, "configurador sem rolagem lateral em 560px")
                await a.abrir(f"{BASE}/guia-obs.html", 560, 900)
                rol = await a.js("document.documentElement.scrollWidth <= innerWidth")
                tudo &= ok(rol and not a.erros, "guia sem rolagem lateral em 560px e sem erro")
                tarefa.cancel()
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except Exception:
            proc.kill()
        shutil.rmtree(perfil, ignore_errors=True)
    print("\nRESULTADO:", "tudo certo" if tudo else "há falhas")


asyncio.run(main())
