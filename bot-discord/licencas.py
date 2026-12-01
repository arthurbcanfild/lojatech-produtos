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


def gerar_codigo(segredo: bytes, dias: int, ident: bytes | None = None) -> str:
    if not 1 <= dias <= 255:
        raise ValueError("dias deve ficar entre 1 e 255")
    ident = ident or os.urandom(4)
    corpo = ident + bytes([dias])
    letras = base64.b32encode(corpo + _assinatura(segredo, corpo)).decode()
    return "LT-" + "-".join(letras[i:i + 4] for i in range(0, 16, 4))


def ler_codigo(segredo: bytes, texto: str):
    """Devolve (identificação em hex, dias) se o código for válido, ou None."""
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
    return corpo[:4].hex(), corpo[4]


def ativar(dados: dict, guild_id, segredo: bytes, texto: str, agora: float):
    """Aplica um código ao servidor. Devolve (True, vencimento) ou (False, motivo)."""
    lido = ler_codigo(segredo, texto)
    if lido is None:
        return False, "invalido"
    ident, dias = lido
    usados = dados.setdefault("codigos_usados", {})
    if ident in usados:
        return False, "usado"
    lic = dados.setdefault("licencas", {}).setdefault(str(guild_id), {})
    inicio = max(agora, lic.get("ate", 0))  # renovar antes de vencer soma os dias
    lic["ate"] = inicio + dias * DIA
    lic["aviso_vencendo"] = False
    lic["aviso_vencido"] = False
    usados[ident] = {"guild": str(guild_id), "em": int(agora), "dias": dias}
    return True, lic["ate"]


def vencimento(dados: dict, guild_id):
    return dados.get("licencas", {}).get(str(guild_id), {}).get("ate")


def ativo(dados: dict, guild_id, agora: float, liberados=()) -> bool:
    if guild_id is None:
        return True
    if int(guild_id) in {int(g) for g in liberados}:
        return True
    ate = vencimento(dados, guild_id)
    return bool(ate and ate > agora)


def avisos_pendentes(dados: dict, agora: float):
    """Lista (guild_id, "vencendo"|"vencido") que ainda não foram avisados, e marca como avisados."""
    saida = []
    for gid, lic in dados.get("licencas", {}).items():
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
