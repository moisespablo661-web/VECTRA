"""
Configurações e Fixtures do Pytest para os Testes do VECTRA.
Garante isolamento completo criando um banco de dados limpo para cada teste.
"""
import os
import tempfile
import pytest
from src.database.database import get_connection, seed_demo_data
from src.services.catalog_service import CatalogService
from src.services.wallet_service import WalletService
from src.services.purchase_service import PurchaseService
from src.services.auth_service import AuthService


@pytest.fixture
def temp_db():
    """Cria um banco de dados temporário com schema e seed completo para o teste."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    conn = get_connection(path)
    schema_path = os.path.join(os.path.dirname(__file__), "..", "src", "database", "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    seed_demo_data(conn)
    conn.close()

    yield path

    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


@pytest.fixture
def catalog_service(temp_db):
    return CatalogService(db_path=temp_db)


@pytest.fixture
def wallet_service(temp_db):
    return WalletService(db_path=temp_db)


@pytest.fixture
def purchase_service(temp_db, catalog_service, wallet_service):
    return PurchaseService(
        db_path=temp_db,
        catalog_service=catalog_service,
        wallet_service=wallet_service,
    )


@pytest.fixture
def auth_service(temp_db):
    return AuthService(db_path=temp_db)
