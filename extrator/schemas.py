"""Schemas (modelos de dados) que definem O QUE queremos extrair do texto.

O schema serve a dois propósitos:
1. Dizer ao modelo de IA o formato exato da resposta que esperamos.
2. Validar a resposta: se vier algo fora das regras, levantamos erro
   em vez de deixar dado ruim entrar no sistema.
"""

import re
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class FormaEntrega(str, Enum):
    RETIRADA = "retirada"
    ENTREGA = "entrega"


class Item(BaseModel):
    produto: str = Field(
        min_length=1,
        description="Nome do produto pedido, no singular. Ex: 'coxinha', 'refrigerante'.",
    )
    quantidade: int = Field(
        gt=0,
        description="Quantidade pedida. Deve ser maior que zero.",
    )
    observacao: str | None = Field(
        default=None,
        description="Detalhe do item, se houver. Ex: 'sem cebola', 'sabor guaraná'.",
    )

    @field_validator("produto")
    @classmethod
    def limpar_produto(cls, valor: str) -> str:
        return valor.strip().lower()


class Pedido(BaseModel):
    itens: list[Item] = Field(
        min_length=1,
        description="Lista de itens do pedido. Precisa ter pelo menos um.",
    )
    forma_entrega: FormaEntrega | None = Field(
        default=None,
        description="'retirada' ou 'entrega'. Use null se o texto não disser.",
    )
    data: str | None = Field(
        default=None,
        description="Data desejada no formato AAAA-MM-DD. Use null se não houver.",
    )
    hora: str | None = Field(
        default=None,
        description="Hora desejada no formato HH:MM (24h). Use null se não houver.",
    )
    nome_cliente: str | None = Field(
        default=None,
        description="Nome do cliente, se ele se identificou. Senão, null.",
    )

    @field_validator("data")
    @classmethod
    def validar_data(cls, valor: str | None) -> str | None:
        if valor is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
            raise ValueError("data deve estar no formato AAAA-MM-DD")
        return valor

    @field_validator("hora")
    @classmethod
    def validar_hora(cls, valor: str | None) -> str | None:
        if valor is not None and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", valor):
            raise ValueError("hora deve estar no formato HH:MM (00:00 a 23:59)")
        return valor
