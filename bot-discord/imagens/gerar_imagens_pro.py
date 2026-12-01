"""Capa e galeria do anúncio do bot Pro (1280x760). Mesmo estilo de gerar_imagens.py. Rode: python gerar_imagens_pro.py
Os textos são os mesmos de pro.py; o desenho imita o Discord e diz que é ilustração."""
from gerar_imagens import BASE, render

EXTRA = """<style>
.lado{background:#2b2d31;border-radius:16px;padding:18px 0;font-size:15px;color:#949ba4;box-shadow:0 24px 60px rgba(0,0,0,.45)}
.cat{font-size:12px;font-weight:700;letter-spacing:.02em;padding:10px 18px 4px;color:#949ba4}
.ch{padding:5px 18px 5px 26px}.ch.on{background:#404249;color:#fff;border-radius:6px;margin:0 8px}
.sub{padding:3px 18px 3px 48px;color:#dbdee1;font-size:14px}
.pill{display:inline-block;background:#5865f2;color:#fff;border-radius:999px;padding:2px 10px;font-size:13px;font-weight:700}
</style>"""

CAPA = BASE + EXTRA + """
<div style="position:absolute;left:72px;top:84px;width:560px">
  <div style="display:flex;align-items:center;gap:26px"><img src="avatar.png" style="width:132px;height:132px;border-radius:50%">
    <div class="h" style="font-size:88px">TecBot<br><span style="color:#57f287">Pro</span></div></div>
  <div class="h" style="font-size:34px;margin-top:22px;color:#fff">Bot de Discord 24h</div>
  <p style="font-size:24px;color:#cfcdf0;margin:24px 0 26px;line-height:1.35">Tudo do básico, mais níveis, salas de voz temporárias, recrutamento, bate-ponto e moderação automática.</p>
  <span class="tag on">30 ou 90 dias</span><span class="tag">Ativa com /ativar</span><br>
  <span class="tag">Hospedado por nós</span><span class="tag">Sem instalar nada</span>
</div>
<div style="position:absolute;right:64px;top:72px;width:520px" class="dc">
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div style="margin-top:4px">🎉 @jogador subiu para o nível <b style="color:#fff">12</b>!</div></div></div>
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb"><b>Recrutamento</b>Clique para se candidatar.</div><span class="btn azul">📝 Candidatar-se</span></div></div>
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb"><b>Bate-ponto</b>Registre quando entra e sai de serviço.</div>
    <span class="btn verde">🟢 Entrar em serviço</span><span class="btn cinza">🔴 Sair de serviço</span></div></div>
</div>
<div class="nota">Ilustração com os textos reais do bot · nomes de exemplo</div>
</body></html>"""

NIVEIS = BASE + EXTRA + """
<div class="h" style="position:absolute;left:72px;top:56px;font-size:54px">Níveis e salas de voz</div>
<p style="position:absolute;left:72px;top:126px;font-size:20px;color:#cfcdf0">XP por mensagem (1 vez por minuto), cargo automático por nível e salas que se apagam sozinhas.</p>
<div style="position:absolute;left:72px;top:190px;width:560px" class="dc">
  <div class="msg"><div class="av" style="background:#e67e22">VC</div><div><span class="nome">você</span>
    <div style="margin-top:4px"><span class="cmd">/ranking</span></div></div></div>
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb" style="min-width:420px"><b>Ranking</b>
      <b style="display:inline">1.</b> @ana · nível 14 (5.120 XP)<br><b style="display:inline">2.</b> @leo · nível 12 (3.980 XP)<br>
      <b style="display:inline">3.</b> @kai · nível 9 (2.230 XP)<br><b style="display:inline">4.</b> @bia · nível 7 (1.410 XP)</div>
    <div style="margin-top:10px">🎉 @kai subiu para o nível <b style="color:#fff">10</b>!</div></div></div>
</div>
<div style="position:absolute;right:64px;top:190px;width:400px" class="lado">
  <div class="cat">🔊 VOZ</div>
  <div class="ch">🔊 Bate-papo</div>
  <div class="ch on">➕ Criar sala</div>
  <div class="ch">🔊 Sala de leo</div><div class="sub">● leo</div><div class="sub">● ana</div>
  <div class="ch">🔊 Sala de bia</div><div class="sub">● bia</div>
  <p style="padding:14px 18px 0;color:#cfcdf0;font-size:14px;line-height:1.45">Entrou em <b style="color:#fff">➕ Criar sala</b>: o bot cria a sala da pessoa e move ela para lá. Ficou vazia, o bot apaga.</p>
</div>
<div class="nota">Ilustração com os textos reais do bot · nomes de exemplo</div>
</body></html>"""

STAFF = BASE + EXTRA + """
<div class="h" style="position:absolute;left:72px;top:56px;font-size:54px">Recrutamento e bate-ponto</div>
<p style="position:absolute;left:72px;top:126px;font-size:20px;color:#cfcdf0">Para clãs, equipes e facções de RP: formulário, aprovação com um clique e horas de serviço.</p>
<div style="position:absolute;left:72px;top:190px;width:560px" class="dc">
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span><span class="hora">#avaliação</span>
    <div class="emb" style="min-width:430px"><b>Candidatura: leo</b>
      <span style="color:#fff;font-weight:600">Nome no jogo</span><br>Leo Martins<br>
      <span style="color:#fff;font-weight:600">Idade</span><br>19<br>
      <span style="color:#fff;font-weight:600">Por que quer entrar</span><br>Jogo todo dia à noite e já fui de outra organização.</div>
    <span class="btn verde">Aprovar</span><span class="btn" style="background:#da373c">Recusar</span></div></div>
</div>
<div style="position:absolute;right:64px;top:190px;width:520px" class="dc">
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb" style="min-width:400px"><b>Horas em serviço: últimos 7 dias</b>
      @ana · 21h40 (em serviço)<br>@leo · 18h05<br>@kai · 9h30<br>@bia · 4h15</div>
    <div class="eph">Somente você pode ver esta mensagem</div></div></div>
</div>
<div class="nota">Ilustração com os textos reais do bot · nomes de exemplo</div>
</body></html>"""

MODERACAO = BASE + EXTRA + """
<div class="h" style="position:absolute;left:72px;top:56px;font-size:54px">Servidor protegido</div>
<p style="position:absolute;left:72px;top:126px;font-size:20px;color:#cfcdf0">Verificação na entrada, moderação automática e registro de tudo. A equipe com permissão não é afetada.</p>
<div style="position:absolute;left:72px;top:190px;width:560px" class="dc">
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb"><b>Verificação</b>Clique em Verificar para liberar o servidor.</div><span class="btn verde">✅ Verificar</span></div></div>
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div style="margin-top:4px">@novato, mensagem removida: convite de outro servidor.</div></div></div>
</div>
<div style="position:absolute;right:64px;top:190px;width:520px" class="dc">
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span><span class="hora">#registros</span>
    <div class="emb">🛡️ Moderação automática: mensagem de @novato em #geral removida (convite de outro servidor).</div></div></div>
  <div class="msg"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb">🗑️ Mensagem de @kai apagada em #geral: alguém viu meu fone?</div></div></div>
  <div class="msg" style="margin-bottom:0"><div class="av"><img src="avatar.png" style="width:100%;height:100%;border-radius:50%"></div><div><span class="nome">TecBot</span><span class="bot">APP</span>
    <div class="emb">📥 @novato entrou (conta criada há 2 dias).</div></div></div>
</div>
<div class="nota">Ilustração com os textos reais do bot · nomes de exemplo</div>
</body></html>"""

VITRINE = BASE + """<style>
body{background:#0d0a26}
.fundo{position:absolute;inset:0;
  background:radial-gradient(620px 520px at 900px 380px,rgba(88,101,242,.55),transparent 70%),
             radial-gradient(420px 360px at 120px 700px,rgba(87,242,135,.18),transparent 70%),
             radial-gradient(circle at 1px 1px,rgba(255,255,255,.07) 1px,transparent 1.5px) 0 0/28px 28px}
.chip{position:absolute;display:flex;align-items:center;gap:10px;background:rgba(23,20,58,.88);
  border:1.5px solid rgba(201,205,251,.25);border-radius:16px;padding:12px 18px;font-weight:700;font-size:19px;
  box-shadow:0 14px 34px rgba(0,0,0,.45);backdrop-filter:blur(4px)}
.chip i{font-style:normal;font-size:24px}
.pro{display:inline-block;background:#57f287;color:#0d0a26;border-radius:14px;padding:4px 18px 6px;transform:rotate(-4deg);
  font-size:64px;margin-left:14px;vertical-align:18px;box-shadow:0 10px 30px rgba(87,242,135,.35)}
</style>
<div class="fundo"></div>
<div style="position:absolute;left:72px;top:150px;width:600px">
  <span class="tag" style="border-color:#5865f2;background:rgba(88,101,242,.25)">Bot de Discord · online 24h</span>
  <div class="h" style="font-size:112px;margin-top:18px;white-space:nowrap">TecBot<span class="pro">PRO</span></div>
  <p style="font-size:26px;color:#d9d7f5;margin:22px 0 34px;line-height:1.35;width:540px">Níveis, salas de voz, recrutamento, bate&#8209;ponto e anti&#8209;raid. Você adiciona, ativa com um código e pronto.</p>
  <div style="display:flex;align-items:flex-end;gap:16px">
    <div class="h" style="font-size:64px;color:#57f287">R$ 14,90</div>
    <div style="font-size:22px;color:#d9d7f5;padding-bottom:10px">por 30 dias<br><span style="color:#a7a4d6">ou 90 dias por R$ 39,90</span></div>
  </div>
</div>
<img src="robo.svg" style="position:absolute;left:770px;top:150px;width:360px">
<div class="chip" style="left:690px;top:72px;transform:rotate(-5deg)"><i>🏆</i>Níveis e ranking</div>
<div class="chip" style="left:1012px;top:112px;transform:rotate(4deg)"><i>🔊</i>Salas de voz</div>
<div class="chip" style="left:654px;top:578px;transform:rotate(3deg)"><i>📝</i>Recrutamento</div>
<div class="chip" style="left:892px;top:596px;transform:rotate(-3deg)"><i>🕒</i>Bate-ponto</div>
<div class="chip" style="left:1092px;top:574px;transform:rotate(4deg)"><i>🎫</i>Tickets</div>
<div class="chip" style="left:790px;top:672px;transform:rotate(-2deg)"><i>🛡️</i>Anti-raid e logs</div>
</body></html>"""

if __name__ == "__main__":
    render("pro-capa", VITRINE)
    render("pro-galeria-0-chat", CAPA)
    render("pro-galeria-1-niveis", NIVEIS)
    render("pro-galeria-2-staff", STAFF)
    render("pro-galeria-3-moderacao", MODERACAO)
