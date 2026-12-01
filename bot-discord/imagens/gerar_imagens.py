"""Gera capa e galeria do anúncio do bot (1280x760) com o Chrome headless. Rode: python gerar_imagens.py
Os textos dos painéis e respostas são os mesmos do bot.py; o desenho imita o Discord e diz que é ilustração."""
import subprocess
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

BASE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..800&family=JetBrains+Mono:wght@500;700&family=Noto+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1280px;height:760px;overflow:hidden;background:#17162b;color:#fff;font-family:'Noto Sans',sans-serif}
.h{font-family:'Archivo';font-weight:800;font-stretch:112%;line-height:.98;letter-spacing:-.01em}
.mono{font-family:'JetBrains Mono',monospace}
.tag{display:inline-block;border:2px solid #4a4868;border-radius:999px;padding:9px 18px;font-weight:700;font-size:19px;margin:0 10px 12px 0}
.tag.on{background:#3ba55d;border-color:#3ba55d}
.dc{background:#313338;border-radius:16px;box-shadow:0 24px 60px rgba(0,0,0,.45);padding:22px 24px;font-size:16px;color:#dbdee1}
.msg{display:flex;gap:14px;margin-bottom:18px}
.av{width:42px;height:42px;border-radius:50%;background:#5865f2;flex:none;display:grid;place-items:center;font-weight:700;color:#fff;font-size:15px}
.nome{font-weight:700;color:#fff}.bot{background:#5865f2;color:#fff;font-size:11px;font-weight:700;border-radius:4px;padding:1px 5px;margin-left:6px;vertical-align:2px}
.hora{color:#949ba4;font-size:12px;margin-left:8px}
.emb{background:#2b2d31;border-left:4px solid #5865f2;border-radius:4px;padding:12px 16px;margin-top:6px;max-width:520px}
.emb b{color:#fff;display:block;margin-bottom:4px;font-size:16px}
.btn{display:inline-block;border-radius:4px;padding:7px 14px;font-weight:600;font-size:14px;margin:8px 8px 0 0;color:#fff}
.azul{background:#5865f2}.cinza{background:#4e5058}.verde{background:#248046}
.eph{color:#949ba4;font-size:12px;margin-top:4px}
.cmd{color:#c9cdfb;background:#3c4270;border-radius:3px;padding:0 4px}
.nota{position:absolute;bottom:20px;right:36px;color:#8f8db0;font-size:14px}
</style></head><body>"""

CAPA = BASE + """
<div style="position:absolute;left:72px;top:92px;width:560px">
  <div class="h" style="font-size:84px">Bot de Discord<br>online 24h</div>
  <p style="font-size:26px;color:#cfcdf0;margin:26px 0 30px;line-height:1.35">Ticket, cargos, sorteio, boas-vindas e moderação. Ativa com um código, sem instalar nada.</p>
  <span class="tag on">30 dias</span><span class="tag">Ativa com /ativar</span><br>
  <span class="tag">Hospedado por nós</span><span class="tag">Renova somando dias</span>
</div>
<div style="position:absolute;right:64px;top:78px;width:520px" class="dc">
  <div class="msg"><div class="av" style="background:#e67e22">VC</div><div>
    <span class="nome">você</span><span class="hora">hoje</span>
    <div style="margin-top:4px"><span class="cmd">/ativar</span> codigo: LT-XXXX-XXXX-XXXX-XXXX</div></div></div>
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div>
    <span class="nome">TecBot</span><span class="bot">APP</span><span class="hora">hoje</span>
    <div style="margin-top:4px">Plano ativo até 30 de dezembro de 2026 (em um mês). Use <span class="cmd">/ajuda</span> para ver os comandos.</div>
    <div class="eph">Somente você pode ver esta mensagem</div></div></div>
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div>
    <span class="nome">TecBot</span><span class="bot">APP</span><span class="hora">hoje</span>
    <div class="emb"><b>Atendimento</b>Clique no botão para abrir um ticket.</div>
    <span class="btn azul">📩 Abrir ticket</span></div></div>
</div>
<div class="nota">Ilustração com os textos reais do bot</div>
</body></html>"""

PASSOS = BASE + """
<div class="h" style="position:absolute;left:72px;top:56px;font-size:54px">Como funciona</div>
<div style="position:absolute;left:72px;top:150px;display:grid;grid-template-columns:repeat(3,360px);gap:28px">
 <div><div class="h" style="font-size:24px;color:#57f287;margin-bottom:12px">1. Compre</div>
  <p style="font-size:18px;color:#cfcdf0;line-height:1.4;margin-bottom:16px">A entrega é automática: na hora chega o código de 30 dias e o link para adicionar o bot.</p>
  <div class="dc" style="font-size:14px;padding:16px">Obrigado pela compra! Seu código de 30 dias do TecBot:<br><span class="mono" style="color:#fff">LT-XXXX-XXXX-XXXX-XXXX</span><br><br>Como ativar:<br>1. Adicione o bot ao seu servidor…<br>2. No servidor, digite /ativar e cole o código.</div></div>
 <div><div class="h" style="font-size:24px;color:#57f287;margin-bottom:12px">2. Ative</div>
  <p style="font-size:18px;color:#cfcdf0;line-height:1.4;margin-bottom:16px">Adicione o bot (precisa ser administrador) e use <span class="cmd">/ativar</span>. Não pedimos senha nem login.</p>
  <div class="dc" style="font-size:14px;padding:16px"><span class="nome">TecBot</span><span class="bot">APP</span><div style="margin-top:6px">Plano ativo até 30 de dezembro de 2026 (em um mês). Use <span class="cmd">/ajuda</span> para ver os comandos.</div></div></div>
 <div><div class="h" style="font-size:24px;color:#57f287;margin-bottom:12px">3. Configure</div>
  <p style="font-size:18px;color:#cfcdf0;line-height:1.4;margin-bottom:16px">Tudo pelos comandos de barra. Para renovar, outro código: os dias somam.</p>
  <div class="dc mono" style="font-size:14px;padding:16px;line-height:1.9;color:#c9cdfb">/config boas-vindas<br>/config logs<br>/painel ticket<br>/painel cargos<br>/painel sorteio<br>/painel anuncio<br>/limpar /castigo /banir</div></div>
</div>
<div style="position:absolute;left:72px;bottom:56px;font-size:19px;color:#cfcdf0">3 dias antes de vencer o bot avisa no servidor. Se vencer, as funções pausam e as configurações ficam guardadas.</div>
<div class="nota">Ilustração com os textos reais do bot</div>
</body></html>"""

PAINEIS = BASE + """
<div class="h" style="position:absolute;left:72px;top:56px;font-size:54px">Painéis com botões</div>
<p style="position:absolute;left:72px;top:126px;font-size:20px;color:#cfcdf0">Os botões continuam funcionando mesmo depois de o bot reiniciar.</p>
<div style="position:absolute;left:72px;top:190px;width:560px" class="dc">
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb"><b>Atendimento</b>Clique no botão para abrir um ticket.</div><span class="btn azul">📩 Abrir ticket</span></div></div>
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb"><b>Escolha seus cargos</b>Clique para pegar ou tirar um cargo.</div>
    <span class="btn cinza">Notícias</span><span class="btn cinza">Eventos</span><span class="btn cinza">Sorteios</span></div></div>
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb"><b>🎉 Sorteio: Cargo VIP</b>Clique em <b style="display:inline">Participar</b>.<br>Termina em 2 dias. Vencedores: 1</div>
    <span class="btn verde">🎉 Participar</span></div></div>
</div>
<div style="position:absolute;right:64px;top:190px;width:520px" class="dc">
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb" style="border-color:#57f287">Bem-vindo(a), @novo_membro! Você é o membro número 128.</div></div></div>
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb"><b>Ticket aberto</b>Explique o que você precisa. A equipe responde por aqui.</div><span class="btn" style="background:#da373c">🔒 Fechar ticket</span></div></div>
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb">🔨 @moderador → castigo por 10 min em @usuario. Motivo: spam</div><div class="eph">no canal de registros</div></div></div>
</div>
<div class="nota">Ilustração com os textos reais do bot · nomes de exemplo</div>
</body></html>"""


def render(nome, html):
    arq = PASTA / f"{nome}.html"
    arq.write_text(html, encoding="utf-8")
    png = PASTA / f"{nome}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1280,760",
                    "--virtual-time-budget=6000", f"--screenshot={png}", arq.as_uri()],
                   check=True, capture_output=True)
    print(png)


if __name__ == "__main__":
    render("capa", CAPA)
    render("galeria-1-como-funciona", PASSOS)
    render("galeria-2-paineis", PAINEIS)
