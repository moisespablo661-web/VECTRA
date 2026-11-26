"""
Suíte de Testes de Segurança Anti-Fraude (Desafio DevOps na Nuvem)
Valida as regras de segurança obrigatórias para a esteira CI/CD:
1. Impedir saldo negativo.
2. Recusar compra com saldo insuficiente.
3. Impedir cobrança duplicada (replay attack / clique duplo).
4. Impedir alteração não autorizada de saldo.
5. Garantir que compra aprovada seja registrada no histórico.
6. Garantir que compra recusada não gere débito.
7. Garantir que a atualização/cadastro de skin não permita preços nulos ou negativos.
"""
import pytest
from src.services.purchase_service import (
    PurchaseService,
    InsufficientFundsError,
    DuplicateTransactionError,
)
from src.services.wallet_service import WalletService, InvalidAmountError
from src.services.catalog_service import CatalogService


def test_sec_01_prevent_negative_balance_on_debit(wallet_service):
    """Regra 1: Impedir saldo negativo."""
    user_id = 1
    balance = wallet_service.get_balance(user_id)
    with pytest.raises(InsufficientFundsError):
        # Tenta debitar mais do que o saldo
        conn = wallet_service.get_wallet(user_id)
        from src.database.database import get_connection
        c = get_connection(wallet_service.db_path)
        try:
            wallet_service.debit_funds_atomic(c, user_id, balance + 1, "Tentativa ilícita")
        finally:
            c.close()


def test_sec_02_refuse_purchase_insufficient_funds(purchase_service, wallet_service, catalog_service):
    """Regra 2 & 6: Recusar compra com saldo insuficiente e garantir que nenhum débito ocorra."""
    user_id = 1
    initial_balance = wallet_service.get_balance(user_id)
    # Item com valor superior ao saldo de 800 GC
    expensive_item = catalog_service.create_or_update_product(
        name="Skin Hiper Cara",
        game="Gamecraft",
        category="Skins",
        description="Skin de teste",
        price_gc=50000,
    )

    with pytest.raises(InsufficientFundsError):
        purchase_service.process_purchase(user_id=user_id, product_id=expensive_item.id)

    # O saldo deve permanecer rigorosamente inalterado
    assert wallet_service.get_balance(user_id) == initial_balance


def test_sec_03_prevent_duplicate_charge(purchase_service, wallet_service, catalog_service):
    """Regra 3: Impedir cobrança duplicada (idempotência)."""
    user_id = 1
    wallet_service.add_funds(user_id, 5000)
    bp = catalog_service.list_products(search_query="Battle Pass")[0]
    token = "sec-token-anti-replay-999"

    # Primeira execução
    res = purchase_service.process_purchase(user_id=user_id, product_id=bp.id, client_token=token)
    assert res["success"] is True

    # Segunda tentativa imediata com o mesmo token DEVE ser bloqueada
    with pytest.raises(DuplicateTransactionError):
        purchase_service.process_purchase(user_id=user_id, product_id=bp.id, client_token=token)


def test_sec_04_prevent_unauthorized_zero_or_negative_funds_addition(wallet_service):
    """Regra 4: Impedir adição de valores nulos ou negativos na carteira."""
    user_id = 1
    with pytest.raises(InvalidAmountError):
        wallet_service.add_funds(user_id, -500)
    with pytest.raises(InvalidAmountError):
        wallet_service.add_funds(user_id, 0)


def test_sec_05_approved_purchase_strictly_recorded_in_history(purchase_service, wallet_service, catalog_service):
    """Regra 5: Garantir que uma compra aprovada seja registrada no histórico."""
    user_id = 1
    wallet_service.add_funds(user_id, 2000)
    item = catalog_service.list_products(search_query="Battle Pass")[0]

    result = purchase_service.process_purchase(user_id=user_id, product_id=item.id)
    assert result["success"] is True

    # Verifica histórico
    purchases = purchase_service.get_user_purchases(user_id)
    found = [p for p in purchases if p.transaction_id == result["transaction_id"]]
    assert len(found) == 1
    assert found[0].product_name == item.name
    assert found[0].price_gc == item.price_gc


def test_sec_07_prevent_catalog_skin_price_manipulation(catalog_service):
    """Regra 7: Garantir que a criação/atualização de uma skin não permita preço <= 0."""
    with pytest.raises(ValueError):
        catalog_service.create_or_update_product(
            name="Skin Zero",
            game="Gamecraft",
            category="Skins",
            description="Skin sem custo",
            price_gc=0,
        )
    with pytest.raises(ValueError):
        catalog_service.create_or_update_product(
            name="Skin Negativa",
            game="Gamecraft",
            category="Skins",
            description="Skin com preço negativo",
            price_gc=-1000,
        )


def test_sec_08_prevent_type_coercion_balance_manipulation(wallet_service):
    """Regra 8: Impedir manipulação de saldo via coerção de tipos (booleanos/strings/None)."""
    user_id = 1
    # Booleanos em Python herdam de int: True == 1. Devem ser estritamente bloqueados.
    with pytest.raises(InvalidAmountError):
        wallet_service.add_funds(user_id, True)
    with pytest.raises(InvalidAmountError):
        wallet_service.add_funds(user_id, False)

    # Verificação de saldo suficiente também deve rejeitar booleanos e tipos inválidos
    assert wallet_service.has_sufficient_balance(user_id, True) is False
    assert wallet_service.has_sufficient_balance(user_id, False) is False
    assert wallet_service.has_sufficient_balance(user_id, -100) is False


def test_sec_09_prevent_batch_purchase_duplicate_token(purchase_service, wallet_service, catalog_service):
    """Regra 9: Impedir ataque de repetição (replay) em compras múltiplas/carrinho."""
    user_id = 1
    wallet_service.add_funds(user_id, 5000)
    bp = catalog_service.list_products(search_query="Battle Pass")[0]
    token = "sec-batch-token-anti-replay-001"

    # Primeira compra em lote
    res = purchase_service.process_purchase_batch(
        user_id=user_id,
        items={bp.id: 1},
        client_token=token,
    )
    assert res["success"] is True

    # Segunda tentativa imediata com o mesmo token DEVE ser bloqueada
    with pytest.raises(DuplicateTransactionError):
        purchase_service.process_purchase_batch(
            user_id=user_id,
            items={bp.id: 1},
            client_token=token,
        )


def test_sec_10_transactional_integrity_and_complete_rollback(purchase_service, wallet_service, catalog_service, temp_db):
    """Regra 10: Garantir atomicidade estrita: falha no registro desfaz integralmente o débito financeiro."""
    from src.database.database import get_connection
    user_id = 1
    wallet_service.add_funds(user_id, 2000)
    initial_balance = wallet_service.get_balance(user_id)

    item = catalog_service.list_products(search_query="Battle Pass")[0]

    # Simula falha na tabela purchases via Trigger temporário no SQLite
    conn = get_connection(temp_db)
    try:
        conn.execute(
            """
            CREATE TRIGGER force_sec_purchase_abort
            BEFORE INSERT ON purchases
            BEGIN
                SELECT RAISE(ABORT, 'Simulação de falha catastrófica de integridade');
            END;
            """
        )
        conn.commit()
    finally:
        conn.close()

    # Tentativa de compra deve falhar
    with pytest.raises(Exception):
        purchase_service.process_purchase(user_id=user_id, product_id=item.id)

    # Saldo DEVE permanecer rigorosamente idêntico ao valor inicial (rollback total)
    assert wallet_service.get_balance(user_id) == initial_balance

    # Nenhuma transação de débito órfã pode ter permanecido
    conn = get_connection(temp_db)
    try:
        debit_count = conn.execute(
            "SELECT COUNT(*) FROM wallet_transactions WHERE user_id = ? AND type = 'DEBIT'",
            (user_id,),
        ).fetchone()[0]
        assert debit_count == 0
    finally:
        conn.close()

