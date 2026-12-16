"""Receita 04 - Rotina diária: o "livro" da CBS do cliente, sempre completo.

POR QUE EXISTE
  Cada consulta à Apuração Assistida devolve só o que MUDOU desde a última consulta
  concluída, e nunca volta mais que 8 dias (F1/faq 13). Quem consulta de vez em quando
  PERDE movimentação. A solução é consultar todo dia útil e ir juntando os arquivos
  num "livro" local, onde cada documento aparece com sua versão mais recente.

O QUE FAZ
  1. Consulta débitos, créditos, pagamentos e recolhimentos (1 pedido de cada por dia,
     o limite é 4 por API; F1/faq 12).
  2. Guarda o arquivo bruto de cada consulta em saida/historico/<cnpj>/.
     Em demonstração vai para saida/historico-demo/<cnpj>/ e na produção restrita para
     saida/historico-restrita/<cnpj>/, para os ensaios não se misturarem com os dados reais.
  3. Remonta o livro a partir de TODOS os arquivos brutos: para cada documento,
     vale a versão com o campo `atualizacao` mais recente.
  4. Grava saida/livro_<api>_<cnpj>.csv (com _demo ou _restrita no nome, nos ensaios).

Rodar uma vez:     python receitas/04-rotina-diaria-livro-cbs/rotina.py
Só remontar livro: python receitas/04-rotina-diaria-livro-cbs/rotina.py --so-livro
Agendar: veja o README desta receita (Agendador de Tarefas do Windows).
"""

import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import apuracao, planilha  # noqa: E402

CONVERSORES = {
    "debitos": planilha.linhas_debitos,
    "creditos": planilha.linhas_creditos,
    "pagamentos": planilha.linhas_pagamentos,
    "recolhimentos": planilha.linhas_pagamentos,
}


def chave_unica(api: str, linha: dict) -> tuple:
    """Identifica o 'mesmo registro' entre consultas diferentes."""
    if api in ("debitos", "creditos"):
        # Um mesmo documento pode ter linhas de origens e períodos diferentes (ex.: devolução).
        return (linha["periodo"], linha["chave"], linha["origem"])
    return (linha["numero_darf"], linha["periodo"], linha["chave_dfe"], linha["contraparte"])


def montar_livro(api: str, pasta: Path) -> list[dict]:
    livro: dict[tuple, dict] = {}
    for arquivo in sorted(pasta.glob(f"{api}_*.json")):  # ordem cronológica pelo nome
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        for linha in CONVERSORES[api](dados):
            k = chave_unica(api, linha)
            anterior = livro.get(k)
            # débitos/créditos têm `atualizacao`; pagamentos não, então vale o arquivo mais novo.
            if anterior is None or linha.get("atualizacao", "") >= anterior.get("atualizacao", ""):
                livro[k] = linha
    return list(livro.values())


def main() -> None:
    cnpj = os.getenv("CNPJ", "12345678")
    base = apuracao.cnpj_base(cnpj)
    # demo e produção restrita têm histórico e livro próprios: nunca se misturam com os dados reais.
    pasta = apuracao.pasta_historico(cnpj)
    sufixo = ("_demo" if apuracao.modo_demo()
              else "_restrita" if apuracao.ambiente() == "restrita" else "")
    so_livro = "--so-livro" in sys.argv

    if not so_livro:
        if not apuracao.modo_demo() and "--sim" not in sys.argv:
            print("⚠️  EFEITO REAL: usa 1 pedido de cada API (débitos, créditos, pagamentos, recolhimentos).")
            if input("Continuar? (s/n) ").strip().lower() != "s":
                return
        for api in CONVERSORES:
            try:
                apuracao.consultar(api, cnpj, pasta_saida=pasta)
            except apuracao.ErroReceita as erro:
                # Uma API com problema não impede as outras.
                print(f"❌ {api}: {erro}")

    print("\nRemontando o livro a partir de todo o histórico...")
    for api in CONVERSORES:
        linhas = montar_livro(api, pasta)
        destino = RAIZ / "saida" / f"livro_{api}_{base}{sufixo}.csv"
        planilha.salvar_csv(linhas, destino)
        print(f"  {api:<14} {len(linhas):>5} registros -> {destino.name}")


if __name__ == "__main__":
    main()
