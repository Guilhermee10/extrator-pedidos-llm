import pytest
from fastapi.testclient import TestClient
from google.genai import errors

from extrator.api import app, obter_gerador

JSON_VALIDO = '{"itens": [{"produto": "coxinha", "quantidade": 2}]}'
JSON_INVALIDO = '{"itens": []}'


class GeradorFalso:
    def __init__(self, respostas=None, erro=None):
        self.respostas = list(respostas or [])
        self.erro = erro

    def gerar(self, instrucao, mensagem, schema):
        if self.erro:
            raise self.erro
        return self.respostas.pop(0)


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


def usar(gerador):
    app.dependency_overrides[obter_gerador] = lambda: gerador


def test_saude(client):
    assert client.get("/saude").json() == {"status": "ok"}


def test_extrair_sucesso(client):
    usar(GeradorFalso([JSON_VALIDO]))
    resposta = client.post("/extrair", json={"texto": "2 coxinhas"})
    assert resposta.status_code == 200
    assert resposta.json()["itens"][0] == {
        "produto": "coxinha", "quantidade": 2, "observacao": None,
    }


def test_texto_vazio_e_rejeitado(client):
    assert client.post("/extrair", json={"texto": ""}).status_code == 422


def test_texto_muito_grande_e_rejeitado(client):
    assert client.post("/extrair", json={"texto": "a" * 1001}).status_code == 422


def test_modelo_nao_consegue_pedido_valido(client):
    usar(GeradorFalso([JSON_INVALIDO] * 3))
    resposta = client.post("/extrair", json={"texto": "oi, tudo bem?"})
    assert resposta.status_code == 422
    assert "pedido válido" in resposta.json()["detail"]


def test_servico_de_ia_fora_do_ar(client):
    erro = errors.ServerError(503, {"error": {"message": "high demand"}})
    usar(GeradorFalso(erro=erro))
    resposta = client.post("/extrair", json={"texto": "2 coxinhas"})
    assert resposta.status_code == 502
    assert "high demand" not in resposta.text  # não vaza detalhe interno
