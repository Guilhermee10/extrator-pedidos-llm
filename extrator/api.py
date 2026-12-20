"""API HTTP em volta do extrator.

Rodar:  uvicorn extrator.api:app --reload
Docs automáticas (Swagger): http://127.0.0.1:8000/docs
"""

from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException
from google.genai import errors
from pydantic import BaseModel, Field

from extrator.extrator import ExtracaoFalhou, extrair_pedido
from extrator.llm import Gerador, GeminiGerador
from extrator.schemas import Pedido

app = FastAPI(
    title="Extrator de pedidos",
    description="Transforma mensagens informais de clientes em pedidos estruturados e validados.",
)


class EntradaExtracao(BaseModel):
    # Limite de tamanho: protege o custo (tokens) e evita abuso.
    texto: str = Field(
        min_length=1,
        max_length=1000,
        examples=["oi sou o Gui, quero 2 coxinha e 1 refri gelado pra amanhã 15h, pode entregar"],
    )


@lru_cache
def obter_gerador() -> Gerador:
    # Cria o cliente do Gemini uma vez só. Nos testes, esta função é substituída
    # por um gerador falso (dependency_overrides), sem tocar na internet.
    return GeminiGerador()


@app.get("/saude")
def saude() -> dict:
    return {"status": "ok"}


@app.post("/extrair", response_model=Pedido)
def extrair(entrada: EntradaExtracao, gerador: Gerador = Depends(obter_gerador)) -> Pedido:
    # `def` e não `async def`: a chamada ao Gemini é bloqueante, e o FastAPI
    # roda funções `def` numa thread separada, sem travar outras requisições.
    try:
        return extrair_pedido(entrada.texto, gerador)
    except ExtracaoFalhou:
        # 422 = entendi o pedido HTTP, mas não consegui extrair um pedido válido desse texto.
        raise HTTPException(
            status_code=422,
            detail="Não foi possível extrair um pedido válido dessa mensagem.",
        )
    except errors.APIError:
        # 502 = o problema está no serviço de IA por trás, não no cliente.
        # Não vazamos detalhes internos da API na resposta.
        raise HTTPException(status_code=502, detail="Serviço de IA indisponível no momento.")
