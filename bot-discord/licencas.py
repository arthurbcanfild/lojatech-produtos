"""Códigos de ativação e prazo do plano de cada servidor. Sem Discord aqui, para poder testar.

Um código tem 10 bytes: 4 de identificação aleatória, 1 com os dias do plano e 5 de assinatura
(HMAC-SHA256 com o segredo do config.json). Em base32 isso dá 16 letras: LT-XXXX-XXXX-XXXX-XXXX.
O bot confere a assinatura com o mesmo segredo, então novos lotes de códigos não precisam de deploy.
O bot guarda só a identificação dos códigos já usados, para que cada código valha uma vez.
"""
import base64
import hashlib
import hmac
import os

DIA = 86400
AVISO_ANTES = 3 * DIA  # avisa 3 dias antes de vencer
# Letras que as pessoas confundem com as do base32 (que só tem A-Z e 2-7)
TROCAS = str.maketrans({"0": "O", "1": "I", "8": "B"})


def _assinatura(segredo: bytes, corpo: bytes) -> bytes:
    return hmac.new(segredo, corpo, hashlib.sha256).digest()[:5]


PRO = 0x80  # bit mais alto do byte de dias: código do plano Pro (os básicos já vendidos têm 30, sem esse bit)


def gerar_codigo(segredo: bytes, dias: int, ident: bytes | None = None, pro: bool = False) -> str:
    if not 1 <= dias <= 127:
        raise ValueError("dias deve ficar entre 1 e 127")
    ident = ident or os.urandom(4)
    corpo = ident + bytes([dias | (PRO if pro else 0)])
    letras = base64.b32encode(corpo + _assinatura(segredo, corpo)).decode()
    return "LT-" + "-".join(letras[i:i + 4] for i in range(0, 16, 4))


def ler_codigo(segredo: bytes, texto: str):
    """Devolve (identificação em hex, dias) se o código for válido, ou None."""
    lido = ler_codigo_completo(segredo, texto)
    return lido[:2] if lido else None


def ler_codigo_completo(segredo: bytes, texto: str):
    """Devolve (identificação em hex, dias, é_pro) se o código for válido, ou None."""
    limpo = "".join(c for c in (texto or "").upper().translate(TROCAS) if c.isalnum())
    if len(limpo) == 18 and limpo.startswith("LT"):
        limpo = limpo[2:]
    if len(limpo) != 16:
        return None
    try:
        bruto = base64.b32decode(limpo)
    except ValueError:
        return None
    corpo, assinatura = bruto[:5], bruto[5:]
    if not hmac.compare_digest(assinatura, _assinatura(segredo, corpo)):
        return None
    return corpo[:4].hex(), corpo[4] & ~PRO & 0xFF, bool(corpo[4] & PRO)


def ativar(dados: dict, guild_id, segredo: bytes, texto: str, agora: float):
    """Aplica um código ao servidor. Devolve (True, vencimento) ou (False, motivo).

    Código básico soma dias ao plano ("ate"). Código Pro soma dias ao Pro ("pro_ate") e o plano básico
    vale pelo menos até o fim do Pro (Pro inclui tudo do básico). Dias básicos comprados com o Pro ativo
    ficam para depois que o Pro acabar."""
    lido = ler_codigo_completo(segredo, texto)
    if lido is None:
        return False, "invalido"
    ident, dias, pro = lido
    usados = dados.setdefault("codigos_usados", {})
    if ident in usados:
        return False, "usado"
    lic = dados.setdefault("licencas", {}).setdefault(str(guild_id), {})
    if pro:
        pro_antes = lic.get("pro_ate", 0)
        sobra_basico = max(0, lic.get("ate", 0) - max(agora, pro_antes))  # básico que vinha depois do Pro
        lic["pro_ate"] = max(agora, pro_antes) + dias * DIA
        lic["ate"] = lic["pro_ate"] + sobra_basico
        lic["aviso_pro_vencendo"] = False
        lic["aviso_pro_vencido"] = False
    else:
        lic["ate"] = max(agora, lic.get("ate", 0)) + dias * DIA  # renovar antes de vencer soma os dias
    lic["aviso_vencendo"] = False
    lic["aviso_vencido"] = False
    usados[ident] = {"guild": str(guild_id), "em": int(agora), "dias": dias, "pro": pro}
    return True, lic["ate"]


def vencimento(dados: dict, guild_id):
    return dados.get("licencas", {}).get(str(guild_id), {}).get("ate")


def vencimento_pro(dados: dict, guild_id):
    return dados.get("licencas", {}).get(str(guild_id), {}).get("pro_ate")


def pro_ativo(dados: dict, guild_id, agora: float, liberados=()) -> bool:
    if guild_id is None:
        return False
    if int(guild_id) in {int(g) for g in liberados}:
        return True
    ate = vencimento_pro(dados, guild_id)
    return bool(ate and ate > agora)


def ativo(dados: dict, guild_id, agora: float, liberados=()) -> bool:
    if guild_id is None:
        return True
    if int(guild_id) in {int(g) for g in liberados}:
        return True
    ate = vencimento(dados, guild_id)
    return bool(ate and ate > agora)


def avisos_pendentes(dados: dict, agora: float, incluir_pro: bool = False):
    """Lista (guild_id, tipo) que ainda não foram avisados, e marca como avisados.
    Tipos: "vencendo" e "vencido" (o plano todo); com incluir_pro, também "pro_vencendo" e "pro_vencido"
    quando o Pro acaba antes do plano básico (quando acabam juntos, o aviso do plano todo basta)."""
    saida = []
    for gid, lic in dados.get("licencas", {}).items():
        pro_ate = lic.get("pro_ate", 0)
        if incluir_pro and pro_ate and pro_ate < lic.get("ate", 0):
            if pro_ate <= agora:
                if not lic.get("aviso_pro_vencido"):
                    lic["aviso_pro_vencido"] = lic["aviso_pro_vencendo"] = True
                    saida.append((gid, "pro_vencido"))
            elif pro_ate - agora <= AVISO_ANTES and not lic.get("aviso_pro_vencendo"):
                lic["aviso_pro_vencendo"] = True
                saida.append((gid, "pro_vencendo"))
        ate = lic.get("ate", 0)
        if ate <= agora:
            if not lic.get("aviso_vencido"):
                lic["aviso_vencido"] = True
                lic["aviso_vencendo"] = True
                saida.append((gid, "vencido"))
        elif ate - agora <= AVISO_ANTES and not lic.get("aviso_vencendo"):
            lic["aviso_vencendo"] = True
            saida.append((gid, "vencendo"))
    return saida


class Limite:
    """Limita tentativas de /ativar por servidor (contra quem tenta adivinhar código)."""

    def __init__(self, maximo=5, janela=600):
        self.maximo, self.janela, self.registros = maximo, janela, {}

    def permitir(self, chave, agora: float) -> bool:
        recentes = [t for t in self.registros.get(chave, []) if agora - t < self.janela]
        if len(recentes) >= self.maximo:
            self.registros[chave] = recentes
            return False
        recentes.append(agora)
        self.registros[chave] = recentes
        return True
