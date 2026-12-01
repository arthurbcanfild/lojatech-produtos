"""Testes dos códigos e do prazo do plano. Rode: python test_licencas.py"""
import licencas as L

S = b"segredo-de-teste"
AGORA = 1_800_000_000.0
DIA = L.DIA


def test_codigo():
    c = L.gerar_codigo(S, 30, ident=b"\x01\x02\x03\x04")
    assert c.startswith("LT-") and len(c) == 22, c
    assert L.ler_codigo(S, c) == ("01020304", 30)
    # digitação: minúsculas, sem traço, com espaços, sem o LT-
    assert L.ler_codigo(S, c.lower()) == ("01020304", 30)
    assert L.ler_codigo(S, c.replace("-", "")) == ("01020304", 30)
    assert L.ler_codigo(S, "  " + c[3:].replace("-", " ") + " ") == ("01020304", 30)
    # assinatura: outro segredo, letra trocada, lixo
    assert L.ler_codigo(b"outro", c) is None
    trocado = c[:-1] + ("A" if c[-1] != "A" else "B")
    assert L.ler_codigo(S, trocado) is None
    for lixo in ("", "LT-", "abc", "LT-AAAA-AAAA-AAAA-AAAA", "x" * 40, None):
        assert L.ler_codigo(S, lixo) is None, lixo
    # código sem o prefixo que por acaso começa com LT
    for i in range(3000):
        c2 = L.gerar_codigo(S, 30, ident=i.to_bytes(4, "big"))
        if c2[3:5] == "LT":
            assert L.ler_codigo(S, c2[3:]) is not None
    # 0/1/8 digitados no lugar de O/I/B
    c3 = next(L.gerar_codigo(S, 7, ident=i.to_bytes(4, "big")) for i in range(5000)
              if "O" in L.gerar_codigo(S, 7, ident=i.to_bytes(4, "big"))[3:])
    assert L.ler_codigo(S, c3.replace("O", "0")) is not None
    # dias fora do intervalo
    for ruim in (0, 256):
        try:
            L.gerar_codigo(S, ruim)
            raise AssertionError("devia recusar")
        except ValueError:
            pass
    # códigos aleatórios não se repetem num lote grande
    lote = {L.gerar_codigo(S, 30) for _ in range(2000)}
    assert len(lote) == 2000


def test_ativar():
    d = {}
    c1, c2, c3 = (L.gerar_codigo(S, 30) for _ in range(3))
    ok, ate = L.ativar(d, 111, S, c1, AGORA)
    assert ok and ate == AGORA + 30 * DIA
    assert L.ativar(d, 111, S, c1, AGORA) == (False, "usado")
    assert L.ativar(d, 222, S, c1, AGORA) == (False, "usado"), "o mesmo código não vale em outro servidor"
    assert L.ativar(d, 111, S, "LT-AAAA-BBBB-CCCC-DDDD", AGORA) == (False, "invalido")
    # renovar antes de vencer soma
    ok, ate = L.ativar(d, 111, S, c2, AGORA + 10 * DIA)
    assert ok and ate == AGORA + 60 * DIA
    # renovar depois de vencido conta a partir de agora
    depois = AGORA + 100 * DIA
    ok, ate = L.ativar(d, 111, S, c3, depois)
    assert ok and ate == depois + 30 * DIA
    assert set(d["codigos_usados"]) == {L.ler_codigo(S, c)[0] for c in (c1, c2, c3)}
    assert d["codigos_usados"][L.ler_codigo(S, c1)[0]]["guild"] == "111"


def test_ativo():
    d = {}
    assert not L.ativo(d, 111, AGORA)
    assert L.ativo(d, None, AGORA), "fora de servidor (DM) não bloqueia"
    assert L.ativo(d, 999, AGORA, liberados=[999]) and L.ativo(d, "999", AGORA, liberados=["999"])
    L.ativar(d, 111, S, L.gerar_codigo(S, 30), AGORA)
    assert L.ativo(d, 111, AGORA + 29 * DIA) and L.ativo(d, "111", AGORA)
    assert not L.ativo(d, 111, AGORA + 30 * DIA), "no segundo exato do vencimento já não vale"
    assert not L.ativo(d, 222, AGORA)


def test_avisos():
    d = {}
    L.ativar(d, 111, S, L.gerar_codigo(S, 30), AGORA)
    assert L.avisos_pendentes(d, AGORA) == []
    assert L.avisos_pendentes(d, AGORA + 26 * DIA) == []
    assert L.avisos_pendentes(d, AGORA + 27 * DIA + 1) == [("111", "vencendo")]
    assert L.avisos_pendentes(d, AGORA + 28 * DIA) == [], "avisa uma vez só"
    assert L.avisos_pendentes(d, AGORA + 31 * DIA) == [("111", "vencido")]
    assert L.avisos_pendentes(d, AGORA + 40 * DIA) == []
    # renovou: os avisos voltam a valer para o novo prazo
    L.ativar(d, 111, S, L.gerar_codigo(S, 30), AGORA + 40 * DIA)
    assert L.avisos_pendentes(d, AGORA + 68 * DIA) == [("111", "vencendo")]
    # servidor que vence sem passar pelo aviso de 3 dias (bot desligado) recebe só o de vencido
    d2 = {}
    L.ativar(d2, 5, S, L.gerar_codigo(S, 1), AGORA)
    assert L.avisos_pendentes(d2, AGORA + 2 * DIA) == [("5", "vencido")]
    assert L.avisos_pendentes(d2, AGORA + 3 * DIA) == []


def test_pro():
    # códigos básicos já vendidos (30 dias, sem o bit Pro) continuam iguais
    b = L.gerar_codigo(S, 30, ident=b"\x01\x02\x03\x04")
    assert L.ler_codigo_completo(S, b) == ("01020304", 30, False)
    p = L.gerar_codigo(S, 30, ident=b"\x05\x06\x07\x08", pro=True)
    assert L.ler_codigo_completo(S, p) == ("05060708", 30, True)
    assert L.ler_codigo(S, p) == ("05060708", 30), "ler_codigo devolve os dias sem o bit Pro"
    try:
        L.gerar_codigo(S, 128)
        raise AssertionError("128 dias não cabe com o bit Pro")
    except ValueError:
        pass
    # Pro sozinho: os dois prazos andam juntos
    d = {}
    ok, ate = L.ativar(d, 1, S, L.gerar_codigo(S, 30, pro=True), AGORA)
    assert ok and ate == AGORA + 30 * DIA and L.vencimento_pro(d, 1) == AGORA + 30 * DIA
    assert L.pro_ativo(d, 1, AGORA) and L.ativo(d, 1, AGORA)
    assert not L.pro_ativo(d, 1, AGORA + 30 * DIA)
    # básico com 20 dias sobrando + Pro de 30: Pro até +30, básico continua mais 20 depois
    d = {}
    L.ativar(d, 2, S, L.gerar_codigo(S, 30), AGORA - 10 * DIA)        # básico até AGORA+20
    L.ativar(d, 2, S, L.gerar_codigo(S, 30, pro=True), AGORA)
    assert L.vencimento_pro(d, 2) == AGORA + 30 * DIA
    assert L.vencimento(d, 2) == AGORA + 50 * DIA, "os 20 dias de básico não se perdem"
    # básico comprado durante o Pro fica para depois do Pro; Pro renovado empurra o básico junto
    L.ativar(d, 2, S, L.gerar_codigo(S, 30), AGORA + 1 * DIA)
    assert L.vencimento(d, 2) == AGORA + 80 * DIA
    L.ativar(d, 2, S, L.gerar_codigo(S, 30, pro=True), AGORA + 2 * DIA)
    assert L.vencimento_pro(d, 2) == AGORA + 60 * DIA and L.vencimento(d, 2) == AGORA + 110 * DIA
    # servidor liberado tem Pro; servidor sem nada não tem
    assert L.pro_ativo({}, 9, AGORA, liberados=[9]) and not L.pro_ativo({}, 8, AGORA) and not L.pro_ativo({}, None, AGORA)
    # avisos do Pro só quando o básico continua depois
    av = L.avisos_pendentes(d, AGORA + 58 * DIA, incluir_pro=True)
    assert ("2", "pro_vencendo") in av and ("2", "vencendo") not in av
    assert L.avisos_pendentes(d, AGORA + 59 * DIA, incluir_pro=True) == []
    assert ("2", "pro_vencido") in L.avisos_pendentes(d, AGORA + 61 * DIA, incluir_pro=True)
    assert L.avisos_pendentes(d, AGORA + 62 * DIA) == [], "sem incluir_pro, comportamento antigo"
    d3 = {}
    L.ativar(d3, 3, S, L.gerar_codigo(S, 30, pro=True), AGORA)
    assert L.avisos_pendentes(d3, AGORA + 28 * DIA, incluir_pro=True) == [("3", "vencendo")], \
        "Pro e plano acabam juntos: um aviso só"


def test_limite():
    lim = L.Limite(maximo=5, janela=600)
    assert all(lim.permitir(1, AGORA + i) for i in range(5))
    assert not lim.permitir(1, AGORA + 10)
    assert lim.permitir(2, AGORA + 10), "outro servidor não é afetado"
    assert lim.permitir(1, AGORA + 700), "depois da janela libera"


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("test_"):
            f()
            print("ok ", nome)
