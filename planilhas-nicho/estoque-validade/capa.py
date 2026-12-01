"""Monta capa.html (1280x760) com os números reais da cópia de teste (previa/resumo.json) e a prévia da aba Validade.

Uso: python capa.py && sh render.sh capa.html imagens/capa.png 1280 760
"""
import json
from pathlib import Path

AQUI = Path(__file__).parent
R = json.loads((AQUI / "previa" / "resumo.json").read_text(encoding="utf-8"))
IMG = (AQUI / "imagens" / "previa-validade.png").resolve().as_posix()

linhas = [
    ("Produtos para repor", R["Produtos para repor"]),
    ("Lotes vencidos", R["Lotes vencidos com saldo"]),
    ("Vencem em 30 dias", R["Lotes que vencem em 30 dias"]),
]
itens = "".join(
    f'<div class="lin"><span>{rot}</span><b>{val}</b></div>' for rot, val in linhas)

HTML = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<style>
body{{margin:0}}
.capa{{position:relative;width:1280px;height:760px;overflow:hidden;box-sizing:border-box;background:#123a2e;color:#fff;font-family:Archivo,system-ui,sans-serif}}
.txt{{position:absolute;left:72px;top:64px;width:760px;display:flex;flex-direction:column;gap:22px}}
h1{{margin:0;font-size:60px;line-height:1;font-weight:800;font-stretch:112%;letter-spacing:-0.02em}}
p{{margin:0;font-size:25px;line-height:1.4;color:#cfe3da;max-width:38ch}}
.tags{{display:flex;flex-wrap:wrap;gap:12px}}
.tags span{{padding:10px 18px;border-radius:999px;border:2px solid rgba(255,255,255,0.38);font-size:19px;font-weight:600}}
.card{{position:absolute;right:72px;top:64px;width:330px;box-sizing:border-box;padding:26px 30px;border-radius:18px;background:#ffe37a;color:#123a2e;display:flex;flex-direction:column;gap:12px;box-shadow:0 24px 60px rgba(0,0,0,0.35)}}
.card .cab{{margin:0;font-size:19px;font-weight:600;line-height:1.3;color:#123a2e}}
.lin{{display:flex;justify-content:space-between;align-items:baseline;border-top:2px solid rgba(18,58,46,0.16);padding-top:10px;font-size:20px;font-weight:500}}
.lin b{{font-size:40px;font-weight:800;font-stretch:112%;line-height:1}}
.print{{position:absolute;left:72px;top:420px;width:830px;box-sizing:border-box;padding:10px;border-radius:14px 14px 0 0;background:#fff;box-shadow:0 24px 60px rgba(0,0,0,0.35);height:340px;overflow:hidden}}
.print img{{display:block;width:810px;height:auto}}
.lado{{position:absolute;right:72px;top:460px;width:280px;font-size:21px;line-height:1.45;color:#cfe3da}}
.lado b{{color:#fff;font-weight:700}}
</style></head><body>
<div class="capa">
<div class="txt">
<h1>Controle de estoque com validade</h1>
<p>Saldo de cada produto, alerta de reposição e os lotes vencidos ou perto de vencer.</p>
<div class="tags"><span>Google Planilhas e Excel</span><span>Entrega automática</span><span>Alerta de vencimento</span></div>
</div>
<div class="card">
<p class="cab">Exemplo com {R["Produtos cadastrados"]} produtos lançados, aba Resumo</p>
{itens}
</div>
<div class="print"><img src="file:///{IMG}" alt="Aba Validade da planilha com 11 lotes calculados"></div>
<div class="lado"><b>Até 200 produtos</b> e 1000 movimentações. Entradas, saídas, lote e validade numa aba só.</div>
</div>
</body></html>
"""

(AQUI / "capa.html").write_text(HTML, encoding="utf-8")
print(AQUI / "capa.html")
