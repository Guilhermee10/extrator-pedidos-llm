import pytest
from pydantic import ValidationError

from extrator.schemas import FormaEntrega, Pedido


def test_pedido_valido_minimo():
    pedido = Pedido(itens=[{"produto": "Coxinha", "quantidade": 2}])
    assert pedido.itens[0].produto == "coxinha"  # normalizado
    assert pedido.forma_entrega is None


def test_pedido_completo():
    pedido = Pedido(
        itens=[{"produto": "refri", "quantidade": 1, "observacao": "gelado"}],
        forma_entrega="entrega",
        data="2026-12-21",
        hora="15:00",
        nome_cliente="Ana",
    )
    assert pedido.forma_entrega == FormaEntrega.ENTREGA
    assert pedido.hora == "15:00"


def test_rejeita_pedido_sem_itens():
    with pytest.raises(ValidationError):
        Pedido(itens=[])


@pytest.mark.parametrize("quantidade", [0, -1])
def test_rejeita_quantidade_invalida(quantidade):
    with pytest.raises(ValidationError):
        Pedido(itens=[{"produto": "coxinha", "quantidade": quantidade}])


@pytest.mark.parametrize("hora", ["25:00", "9:30", "15h", "12:60"])
def test_rejeita_hora_invalida(hora):
    with pytest.raises(ValidationError):
        Pedido(itens=[{"produto": "coxinha", "quantidade": 1}], hora=hora)


def test_rejeita_data_invalida():
    with pytest.raises(ValidationError):
        Pedido(itens=[{"produto": "coxinha", "quantidade": 1}], data="21/12/2026")
