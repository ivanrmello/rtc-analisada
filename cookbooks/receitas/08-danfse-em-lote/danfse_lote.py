"""Receita 08 - Gerar o PDF (DANFSe) de uma pasta inteira de XMLs de NFS-e.

Usa o gerador oficial instalado no seu computador
(repositório calculadora-rtc-gerador-danfse; rodando no Docker como no guia: http://localhost:8090/api/danfse).
Análise completa em analise/repo-gerador-danfse.md.

Entrada: pasta com os XMLs AUTORIZADOS da NFS-e nacional (raiz <NFSe>).
Saída:   um PDF para cada XML, com o mesmo nome.

Opções do gerador (parâmetros de consulta, conforme o código):
  stc=0 válida | 1 substituída | 2 cancelada  (marca d'água)
  canhoto=true|false

Status: escrita a partir do código. Não foi executada contra uma instalação real
durante esta análise. O repositório oficial não traz XMLs de exemplo.

Rodar:  python receitas/08-danfse-em-lote/danfse_lote.py C:\\caminho\\da\\pasta_xml
"""

import os
import sys
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

import rtc_client  # noqa: E402,F401
from dotenv import load_dotenv  # noqa: E402

load_dotenv(RAIZ / ".env")
URL = os.getenv("DANFSE_URL", "http://localhost:8090/api/danfse")
LIMITE_PADRAO = 5 * 1024 * 1024  # 5 MiB (XML_MAX_SIZE_BYTES, ajustável até 32 MiB)


def main() -> None:
    if len(sys.argv) < 2:
        print("Uso: python danfse_lote.py <pasta com XMLs> [stc] [canhoto]")
        sys.exit(2)
    pasta = Path(sys.argv[1])
    params = {"stc": sys.argv[2] if len(sys.argv) > 2 else "0",
              "canhoto": sys.argv[3] if len(sys.argv) > 3 else "true"}
    saida = RAIZ / "saida" / "danfse"
    saida.mkdir(parents=True, exist_ok=True)

    xmls = sorted(pasta.glob("*.xml"))
    print(f"{len(xmls)} XMLs em {pasta} -> {URL}\n")
    ok = falhas = 0
    for xml in xmls:
        conteudo = xml.read_bytes()
        if len(conteudo) > LIMITE_PADRAO:
            print(f"  ⏭️  {xml.name}: maior que 5 MiB, pulei")
            falhas += 1
            continue
        try:
            r = requests.post(URL, data=conteudo, params=params,
                              headers={"Content-Type": "application/xml"}, timeout=120)
        except requests.ConnectionError:
            print(f"❌ Não achei o gerador em {URL}. Ele está ligado?")
            sys.exit(1)
        if r.ok and r.headers.get("Content-Type", "").startswith("application/pdf"):
            (saida / f"{xml.stem}.pdf").write_bytes(r.content)
            print(f"  ✅ {xml.name}")
            ok += 1
        else:
            # Erros vêm como {"sucesso": false, "mensagem": "..."} (mensagens técnicas, em inglês)
            try:
                msg = r.json().get("mensagem", r.text[:200])
            except ValueError:
                msg = r.text[:200]
            print(f"  ❌ {xml.name}: HTTP {r.status_code} - {msg}")
            falhas += 1
    print(f"\n{ok} PDFs gerados, {falhas} com problema. PDFs em {saida}")


if __name__ == "__main__":
    main()
