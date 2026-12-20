import pytest
from google.genai import errors

from extrator.llm import GeminiGerador


class RespostaFalsa:
    text = '{"ok": true}'


class ModelosFalsos:
    """Falha com os erros da lista e depois responde com sucesso."""

    def __init__(self, erros):
        self.erros = list(erros)
        self.chamadas = 0

    def generate_content(self, **kwargs):
        self.chamadas += 1
        if self.erros:
            raise self.erros.pop(0)
        return RespostaFalsa()


class ClienteFalso:
    def __init__(self, erros):
        self.models = ModelosFalsos(erros)


def criar_gerador(erros):
    esperas = []
    gerador = GeminiGerador(api_key="chave-falsa", dormir=esperas.append)
    gerador.client = ClienteFalso(erros)
    return gerador, esperas


def erro_503():
    return errors.ServerError(503, {"error": {"message": "high demand"}})


def test_recupera_de_503_com_backoff():
    gerador, esperas = criar_gerador([erro_503(), erro_503()])
    assert gerador.gerar("i", "m", {}) == '{"ok": true}'
    assert gerador.client.models.chamadas == 3
    assert esperas == [2.0, 4.0]  # dobra a cada tentativa


def test_desiste_depois_do_limite():
    gerador, esperas = criar_gerador([erro_503()] * 4)
    with pytest.raises(errors.ServerError):
        gerador.gerar("i", "m", {})
    assert gerador.client.models.chamadas == 4


def test_nao_repete_erro_de_cliente():
    # 400 = nossa requisição está errada; tentar de novo não resolve.
    erro_400 = errors.ClientError(400, {"error": {"message": "bad request"}})
    gerador, esperas = criar_gerador([erro_400])
    with pytest.raises(errors.ClientError):
        gerador.gerar("i", "m", {})
    assert gerador.client.models.chamadas == 1
    assert esperas == []
