"""Uso: python -m extrator "quero 2 coxinhas e 1 refri pra amanhã 15h" """

import argparse
import sys

from google.genai import errors

from extrator.extrator import ExtracaoFalhou, extrair_pedido
from extrator.llm import GeminiGerador


def main() -> int:
    parser = argparse.ArgumentParser(description="Extrai um pedido estruturado de um texto.")
    parser.add_argument("texto", help="Mensagem do cliente entre aspas")
    args = parser.parse_args()

    try:
        pedido = extrair_pedido(args.texto, GeminiGerador())
    except ExtracaoFalhou as erro:
        print(f"O modelo não devolveu um pedido válido: {erro}", file=sys.stderr)
        return 1
    except errors.APIError as erro:
        print(f"A API do Gemini falhou ({erro.code}). Tente de novo ou troque GEMINI_MODEL.",
              file=sys.stderr)
        return 2
    except RuntimeError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    print(pedido.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
