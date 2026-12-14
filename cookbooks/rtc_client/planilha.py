"""Transforma os arquivos JSON da Apuração Assistida em linhas de planilha.

Lembrete da documentação (F1/debito §5, F1/credito §5): valores iguais a zero
NÃO vêm no arquivo. Por isso todo valor é lido com `valor(...)`, que devolve 0 quando falta.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

# Tabelas de códigos copiadas de F1/debito §5 (iguais em F1/credito §5).
ORIGEM = {  # F1/debito §5.1 (tabela de domínio, versão 1.5 de 11/12/2026)
    0: "NORMAL", 20: "DEVOLUCAO_POR_PCONT", 21: "DEVOLUCAO_POR_RAD", 22: "DEVOLUCAO_POR_CREDITO",
    23: "DEVOLUCAO_POR_RECUSA_TOTAL_POR_PCONT", 24: "DEVOLUCAO_POR_RECUSA_TOTAL_POR_RAD",
    25: "DEVOLUCAO_POR_RECUSA_TOTAL_POR_CREDITO", 26: "DEVOLUCAO_POR_APROPRIADO_NA_CRIACAO",
    27: "DEVOLUCAO_POR_RECUSA_TOTAL_POR_APROPRIADO_NA_CRIACAO", 28: "DEVOLUCAO_POR_CREDITO_PIS_COFINS",
    29: "DEVOLUCAO_POR_RECUSA_TOTAL_POR_CREDITO_PIS_COFINS",
    30: "CANCELAMENTO_CREDITO", 31: "CANCELAMENTO_RAD", 32: "CANCELAMENTO_PCONT",
    33: "CANCELAMENTO_POR_APROPRIADO_NA_CRIACAO", 34: "CANCELAMENTO_POR_CREDITO_PIS_COFINS",
    50: "PERECIMENTO_TRANSPORTE_FOB", 51: "PERECIMENTO_TRANSPORTE_CIF",
    52: "DEVOLUCAO_PERECIMENTO_TRANSPORTE_CIF_POR_PCONT", 53: "DEVOLUCAO_PERECIMENTO_TRANSPORTE_CIF_POR_RAD",
    54: "DEVOLUCAO_PERECIMENTO_TRANSPORTE_CIF_POR_CREDITO",
    55: "DEVOLUCAO_PERECIMENTO_TRANSPORTE_CIF_POR_APROPRIADO_NA_CRIACAO",  # até 13/11/2026 era NOTA_CREDITO_MULTA_JUROS
    56: "DEVOLUCAO_PERECIMENTO_TRANSPORTE_CIF_POR_CREDITO_PIS_COFINS",
}
DOCUMENTO = {  # F1/debito §5.1 e F1/credito §5.1 (64 GTV-e e 94 DERE saíram da tabela em 11/12/2026)
    55: "NF-e", 57: "CT-e", 62: "NFCom", 63: "BP-e", 65: "NFC-e", 66: "NF3-e",
    67: "CT-e OS", 83: "BP-e TA", 91: "NFS-e", 92: "NFS-e Via", 93: "BP-e TM", 97: "CT-e Simplificado",
    98: "PUC (pedido de uso de crédito de PIS/Cofins para compensar a CBS)",
}
TIPO_PAGAMENTO = {1: "RAD (recolhido pelo adquirente)", 2: "PCONT (pago pelo contribuinte)"}


def valor(grupo: dict | None, *caminho: str) -> Decimal:
    """valor(cbs, "apropriacao", "utilizacao", "utilizado") -> Decimal, 0 se faltar."""
    atual = grupo or {}
    for chave in caminho:
        if not isinstance(atual, dict) or chave not in atual:
            return Decimal("0")
        atual = atual[chave]
    return Decimal(str(atual))


def linhas_debitos(arquivo: dict) -> list[dict]:
    linhas = []
    for ap in arquivo.get("apuracao", []):
        for d in ap.get("debitos", []):
            cbs = d.get("cbs", {})
            linhas.append({
                "periodo": ap["pa"],
                "documento": DOCUMENTO.get(d["documento"], d["documento"]),
                "chave": d["chave"],
                "origem": ORIGEM.get(d["origem"], d["origem"]),
                "emissao": d["emissao"],
                "atualizacao": d["atualizacao"],
                "apurado": valor(cbs, "apurado"),
                "excedente": valor(cbs, "excedente"),
                "inexigivel": valor(cbs, "inexigivel"),
                "suspenso": valor(cbs, "suspenso"),
                "pgto_antecipado": valor(cbs, "pgtoAntecipado"),
                "extinto": valor(cbs, "extinto"),
                "saldo_devedor": valor(cbs, "saldoDevedor"),
            })
    return linhas


def linhas_creditos(arquivo: dict) -> list[dict]:
    linhas = []
    for ap in arquivo.get("apuracao", []):
        for c in ap.get("creditos", []):
            cbs = c.get("cbs", {})
            linhas.append({
                "periodo": ap["pa"],
                "documento": DOCUMENTO.get(c["documento"], c["documento"]),
                "chave": c["chave"],
                "origem": ORIGEM.get(c["origem"], c["origem"]),
                "emissao": c["emissao"],
                "atualizacao": c["atualizacao"],
                "apurado": valor(cbs, "apurado"),
                "a_apropriar": valor(cbs, "apropriacao", "aApropriar"),
                "apropriado": valor(cbs, "apropriacao", "apropriado"),
                "suspenso": valor(cbs, "apropriacao", "suspenso"),
                "prescrito": valor(cbs, "apropriacao", "prescrito"),
                "inapropriavel": valor(cbs, "apropriacao", "inapropriavel"),
                "utilizado": valor(cbs, "apropriacao", "utilizacao", "utilizado"),
                "saldo_credor": valor(cbs, "apropriacao", "utilizacao", "naoUtilizado", "saldoCredor"),
                "pedido_ressarcimento": valor(cbs, "apropriacao", "utilizacao", "naoUtilizado", "pedidoRessarcimento"),
            })
    return linhas


def linhas_pagamentos(arquivo: dict) -> list[dict]:
    """Serve para pagamentos e para recolhimentos (mesma estrutura, F1/pagamentos §5 e F1/recolhimentos §5)."""
    linhas = []
    for ap in arquivo.get("apuracao", []):
        for p in ap.get("pagamentos", []):
            for item in p.get("composicao", []):
                linhas.append({
                    "data_arrecadacao": ap["dataArrecadacao"],
                    "numero_darf": p["numeroDARF"],
                    "tipo": TIPO_PAGAMENTO.get(p["tipo"], p["tipo"]),
                    "periodo": item["pa"],
                    "vencimento": item["vencimento"],
                    "contraparte": item.get("niFornecedor") or item.get("niContribuinte") or p.get("niAdquirente", ""),
                    "chave_dfe": item.get("chaveDFE", ""),
                    "principal": valor(item, "principal"),
                    "multa": valor(item, "multa"),
                    "juros": valor(item, "juros"),
                    "total": valor(item, "total"),
                })
    return linhas


def salvar_csv(linhas: list[dict], caminho: Path) -> None:
    """CSV com ';' e vírgula decimal, para abrir direto no Excel em português."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if not linhas:
        caminho.write_text("sem registros no período\n", encoding="utf-8-sig")
        return
    with caminho.open("w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow({k: (str(v).replace(".", ",") if isinstance(v, Decimal) else v)
                               for k, v in linha.items()})


def somar(linhas: list[dict], campo: str, por: str = "periodo") -> dict[str, Decimal]:
    total: dict[str, Decimal] = {}
    for linha in linhas:
        total[linha[por]] = total.get(linha[por], Decimal("0")) + linha[campo]
    return dict(sorted(total.items()))


def brl(v: Decimal) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
