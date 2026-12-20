"""Camada que conversa com o Gemini.

Fica isolada de propósito: o resto do projeto só conhece o método `gerar`.
Nos testes trocamos esta classe por uma falsa, sem gastar API nem internet.
"""

import os
import time
from typing import Callable, Protocol

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

MODELO_PADRAO = "gemini-3.5-flash"


class Gerador(Protocol):
    """Qualquer objeto com este método serve como 'cérebro' do extrator."""

    def gerar(self, instrucao: str, mensagem: str, schema: dict) -> str: ...


def erro_transitorio(erro: errors.APIError) -> bool:
    """Erros que costumam passar sozinhos: 5xx (servidor) e 429 (limite de uso)."""
    return erro.code == 429 or (erro.code is not None and erro.code >= 500)


class GeminiGerador:
    def __init__(
        self,
        modelo: str | None = None,
        api_key: str | None = None,
        tentativas_api: int = 4,
        espera_inicial: float = 2.0,
        dormir: Callable[[float], None] = time.sleep,
    ):
        load_dotenv()
        chave = api_key or os.getenv("GEMINI_API_KEY")
        if not chave:
            raise RuntimeError(
                "GEMINI_API_KEY não encontrada. Copie .env.example para .env "
                "e coloque sua chave."
            )
        self.modelo = modelo or os.getenv("GEMINI_MODEL", MODELO_PADRAO)
        self.client = genai.Client(api_key=chave)
        self.tentativas_api = tentativas_api
        self.espera_inicial = espera_inicial
        self.dormir = dormir  # injetável: nos testes não precisamos esperar de verdade

    def gerar(self, instrucao: str, mensagem: str, schema: dict) -> str:
        espera = self.espera_inicial
        for tentativa in range(1, self.tentativas_api + 1):
            try:
                return self._chamar(instrucao, mensagem, schema)
            except errors.APIError as erro:
                ultima = tentativa == self.tentativas_api
                if ultima or not erro_transitorio(erro):
                    raise
                # Backoff exponencial: espera 2s, 4s, 8s... para não martelar
                # um servidor que já está sobrecarregado.
                self.dormir(espera)
                espera *= 2
        raise AssertionError("inalcançável")

    def _chamar(self, instrucao: str, mensagem: str, schema: dict) -> str:
        resposta = self.client.models.generate_content(
            model=self.modelo,
            contents=mensagem,
            config=types.GenerateContentConfig(
                system_instruction=instrucao,
                response_mime_type="application/json",
                response_json_schema=schema,
                temperature=0,  # extração de dados: queremos previsível, não criativo
            ),
        )
        return resposta.text or ""
