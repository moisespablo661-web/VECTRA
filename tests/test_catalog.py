"""
Testes Unitários do Serviço 1: Vitrine de Itens (CatalogService)
"""

import pytest
from src.services.catalog_service import CatalogService


def test_list_products_returns_demo_items(catalog_service):
    """Valida se a listagem inicial carrega os itens cadastrados."""
    products = catalog_service.list_products()
    assert len(products) >= 10

    names = [p.name for p in products]
    assert "Vandal Prime" in names
    assert "MP40 Cobra" in names
    assert "Battle Pass Temporada 5" in names


def test_filter_products_by_category(catalog_service):
    """Valida filtro por categoria."""
    skins = catalog_service.list_products(category="Skins")

    assert len(skins) > 0

    for p in skins:
        assert p.category == "Skins"


def test_search_products_by_query(catalog_service):
    """Valida busca textual por nome de arma ou jogo."""
    results = catalog_service.list_products(search_query="Cobra")

    assert len(results) >= 1
    assert any("MP40 Cobra" in p.name for p in results)

    results_game = catalog_service.list_products(search_query="Valorant")

    assert len(results_game) >= 2


def test_get_product_by_id(catalog_service):
    """Valida busca por ID de produto existente e inexistente."""
    prod = catalog_service.get_product_by_id(1)

    assert prod is not None
    assert prod.id == 1

    inexistent = catalog_service.get_product_by_id(99999)

    assert inexistent is None


def test_anti_fraud_rejects_negative_or_zero_price_on_item_creation(
    catalog_service,
):
    """
    REGRA DEVOPS: Teste de segurança contra manipulação de preços.
    Preços menores ou iguais a zero devem ser rejeitados com ValueError.
    """
    with pytest.raises(ValueError, match="Fraude ou valor inválido"):
        catalog_service.create_or_update_product(
            name="Skin Fraudulenta",
            game="Gamecraft",
            category="Skins",
            description="Tentativa de inserir skin com preço negativo",
            price_gc=-500,
        )

    with pytest.raises(ValueError, match="Fraude ou valor inválido"):
        catalog_service.create_or_update_product(
            name="Skin Grátis Nula",
            game="Gamecraft",
            category="Skins",
            description="Tentativa de inserir skin com preço zero",
            price_gc=0,
        )


def test_update_nonexistent_product_raises_lookup_error(catalog_service):
    """
    Valida se a atualização de um produto inexistente gera LookupError.
    """
    with pytest.raises(
        LookupError,
        match="Produto com ID 99999 não encontrado",
    ):
        catalog_service.create_or_update_product(
            name="Produto Inexistente",
            game="Valorant",
            category="Skins",
            description="Teste de atualização com ID inexistente",
            price_gc=500,
            product_id=99999,
        )


@pytest.mark.parametrize(
    "invalid_price",
    [
        True,
        False,
        -100,
        0,
        15.5,
        "1000",
        None,
    ],
)
def test_create_or_update_product_rejects_invalid_prices(
    catalog_service, invalid_price
):
    """
    [RSK-06] Garante que preços inválidos (booleanos, negativos, zero, decimais, strings, None)
    sejam estritamente rejeitados com ValueError.
    """
    with pytest.raises(ValueError, match="Fraude ou valor inválido"):
        catalog_service.create_or_update_product(
            name="Skin Teste Preço Inválido",
            game="Gamecraft",
            category="Skins",
            description="Tentativa de cadastrar produto com preço impróprio",
            price_gc=invalid_price,
        )


def test_create_or_update_product_accepts_valid_positive_integer_price(
    catalog_service,
):
    """
    [RSK-06] Valida que preços inteiros estritamente positivos continuam sendo aceitos.
    """
    product = catalog_service.create_or_update_product(
        name="Skin Válida",
        game="Gamecraft",
        category="Skins",
        description="Produto com preço válido em GC",
        price_gc=1200,
    )
    assert product is not None
    assert product.price_gc == 1200
    assert product.name == "Skin Válida"
