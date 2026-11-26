
"""
Testes de Integração do Fluxo de Compra e Serviço 3 (PurchaseService)
"""

import pytest
from datetime import datetime

from src.services.purchase_service import (
    PurchaseService,
    InsufficientFundsError,
    ProductNotFoundError,
    DuplicateTransactionError,
)

from src.database.database import get_connection


def test_purchase_success_when_sufficient_balance(
    purchase_service,
    wallet_service,
    catalog_service,
):
    """
    Cenário: Usuário tem 800 GC e compra Battle Pass (800 GC).
    Resultado: Compra aprovada, saldo vai para 0 GC, registrada no histórico.
    """
    user_id = 1

    products = catalog_service.list_products(search_query="Battle Pass")
    bp = products[0]

    result = purchase_service.process_purchase(
        user_id=user_id,
        product_id=bp.id,
    )

    assert result["success"] is True
    assert result["price_gc"] == 800
    assert result["new_balance"] == 0

    # Verifica saldo atualizado na carteira
    assert wallet_service.get_balance(user_id) == 0

    # Verifica se apareceu no histórico de compras
    purchases = purchase_service.get_user_purchases(user_id)
    latest = purchases[0]

    assert latest.product_name == bp.name
    assert latest.price_gc == 800


def test_purchase_refused_when_insufficient_balance(
    purchase_service,
    wallet_service,
    catalog_service,
):
    """
    Cenário: Usuário tem 800 GC e tenta comprar Vandal Prime (1.775 GC).
    Resultado: Recusado, saldo intocado e sem registro novo.
    """
    user_id = 1

    initial_balance = wallet_service.get_balance(user_id)
    initial_purchases_count = len(
        purchase_service.get_user_purchases(user_id)
    )

    vandal = catalog_service.list_products(
        search_query="Vandal Prime"
    )[0]

    assert vandal.price_gc > initial_balance

    with pytest.raises(InsufficientFundsError):
        purchase_service.process_purchase(
            user_id=user_id,
            product_id=vandal.id,
        )

    assert wallet_service.get_balance(user_id) == initial_balance

    assert len(
        purchase_service.get_user_purchases(user_id)
    ) == initial_purchases_count


def test_purchase_rejects_nonexistent_product(purchase_service):
    """Garante que tentar comprar um ID inexistente lança ProductNotFoundError."""
    with pytest.raises(ProductNotFoundError):
        purchase_service.process_purchase(
            user_id=1,
            product_id=99999,
        )


def test_purchase_rejects_duplicate_transaction(
    purchase_service,
    catalog_service,
    wallet_service,
):
    """Proteção contra requisições repetidas (replay attack / clique duplo)."""
    user_id = 1

    wallet_service.add_funds(user_id, 3000)

    bp = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]

    token = "token-unico-12345"

    res1 = purchase_service.process_purchase(
        user_id=user_id,
        product_id=bp.id,
        client_token=token,
    )

    assert res1["success"] is True

    with pytest.raises(DuplicateTransactionError):
        purchase_service.process_purchase(
            user_id=user_id,
            product_id=bp.id,
            client_token=token,
        )


def test_purchase_rollback_when_purchase_record_fails(
    purchase_service,
    wallet_service,
    catalog_service,
    temp_db,
):
    """
    Simula uma falha ao registrar a compra após o débito.

    Resultado esperado:
    - O saldo permanece inalterado.
    - O débito é desfeito.
    - Nenhuma compra é registrada.
    """
    user_id = 1

    initial_balance = wallet_service.get_balance(user_id)

    initial_purchases = len(
        purchase_service.get_user_purchases(user_id)
    )

    product = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]

    conn = get_connection(temp_db)

    try:
        conn.execute(
            """
            CREATE TRIGGER force_purchase_failure
            BEFORE INSERT ON purchases
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Falha simulada no registro da compra'
                );
            END;
            """
        )

        conn.commit()

    finally:
        conn.close()

    with pytest.raises(Exception):
        purchase_service.process_purchase(
            user_id=user_id,
            product_id=product.id,
        )

    assert wallet_service.get_balance(user_id) == initial_balance

    assert len(
        purchase_service.get_user_purchases(user_id)
    ) == initial_purchases

    conn = get_connection(temp_db)

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM wallet_transactions
            WHERE user_id = ?
              AND type = 'DEBIT'
            """,
            (user_id,),
        )

        debit_count = cursor.fetchone()[0]

        assert debit_count == 0

    finally:
        conn.close()


def test_purchase_and_wallet_debit_use_consistent_utc_timestamps(
    purchase_service,
    catalog_service,
    temp_db,
):
    """
    Garante que a compra e o débito correspondente utilizem UTC.

    A diferença máxima de cinco segundos considera a precisão
    de segundos do SQLite e uma possível mudança de segundo
    durante a execução da transação.
    """
    user_id = 1

    product = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]

    result = purchase_service.process_purchase(
        user_id=user_id,
        product_id=product.id,
    )

    conn = get_connection(temp_db)

    try:
        cursor = conn.cursor()

        # Recupera o horário persistido da compra
        cursor.execute(
            """
            SELECT created_at
            FROM purchases
            WHERE transaction_id = ?
            """,
            (result["transaction_id"],),
        )

        purchase_row = cursor.fetchone()

        assert purchase_row is not None

        purchase_timestamp = purchase_row["created_at"]

        # Confirma que a resposta corresponde ao registro persistido
        assert result["created_at"] == purchase_timestamp

        # Recupera o débito correspondente à compra
        cursor.execute(
            """
            SELECT created_at
            FROM wallet_transactions
            WHERE user_id = ?
              AND type = 'DEBIT'
              AND description = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (
                user_id,
                f"Compra VECTRA: {product.name} ({product.game})",
            ),
        )

        debit_row = cursor.fetchone()

        assert debit_row is not None

        debit_timestamp = debit_row["created_at"]

        # Converte as strings para datetime para comparar os horários
        purchase_time = datetime.strptime(
            purchase_timestamp,
            "%Y-%m-%d %H:%M:%S",
        )

        debit_time = datetime.strptime(
            debit_timestamp,
            "%Y-%m-%d %H:%M:%S",
        )

        difference = abs(
            (purchase_time - debit_time).total_seconds()
        )

        assert difference <= 5, (
            "Divergência temporal entre compra e débito: "
            f"{difference} segundos. "
            f"Compra: {purchase_timestamp}; "
            f"Débito: {debit_timestamp}"
        )

    finally:
        conn.close()

def test_concurrent_purchases_cannot_overdraw_wallet(
    purchase_service,
    wallet_service,
    catalog_service,
    temp_db,
):
    """
    [RSK-10] Duas compras simultâneas disputam um saldo de 800 GC.

    Apenas uma compra de 800 GC pode ser concluída.
    A outra deve ser recusada por saldo insuficiente.
    """
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    user_id = 1
    initial_balance = wallet_service.get_balance(user_id)

    product = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]

    assert initial_balance == 800
    assert product.price_gc == 800

    conn = get_connection(temp_db)

    try:
        initial_purchases = conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]

        initial_debits = conn.execute(
            """
            SELECT COUNT(*)
            FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    barrier = Barrier(2)

    def attempt_purchase(token):
        barrier.wait()

        try:
            result = purchase_service.process_purchase(
                user_id=user_id,
                product_id=product.id,
                client_token=token,
            )
            return ("success", result)

        except InsufficientFundsError:
            return ("insufficient_funds", None)

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_1 = executor.submit(
            attempt_purchase,
            "RSK10-CONCURRENT-001",
        )
        future_2 = executor.submit(
            attempt_purchase,
            "RSK10-CONCURRENT-002",
        )

        results = [future_1.result(), future_2.result()]

    outcomes = [result[0] for result in results]

    assert outcomes.count("success") == 1
    assert outcomes.count("insufficient_funds") == 1

    assert wallet_service.get_balance(user_id) == 0

    conn = get_connection(temp_db)

    try:
        final_purchases = conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]

        final_debits = conn.execute(
            """
            SELECT COUNT(*)
            FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    assert final_purchases == initial_purchases + 1
    assert final_debits == initial_debits + 1

def test_concurrent_purchases_reject_duplicate_transaction(
    purchase_service,
    wallet_service,
    catalog_service,
    temp_db,
):
    """
    [RSK-10] Duas compras simultaneas usam o mesmo client_token.

    Apenas uma compra deve ser registrada e debitada.
    """
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    user_id = 1
    client_token = "RSK10-DUPLICATE-CONCURRENT"

    product = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]

    assert wallet_service.get_balance(user_id) == 800
    assert product.price_gc == 800

    barrier = Barrier(2)

    def attempt_purchase():
        barrier.wait()

        try:
            result = purchase_service.process_purchase(
                user_id=user_id,
                product_id=product.id,
                client_token=client_token,
            )
            return ("success", result)

        except DuplicateTransactionError:
            return ("duplicate", None)

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(attempt_purchase)
            for _ in range(2)
        ]

        results = [future.result() for future in futures]

    outcomes = [result[0] for result in results]

    assert outcomes.count("success") == 1
    assert outcomes.count("duplicate") == 1

    assert wallet_service.get_balance(user_id) == 0

    conn = get_connection(temp_db)

    try:
        purchases = conn.execute(
            """
            SELECT COUNT(*)
            FROM purchases
            WHERE user_id = ? AND transaction_id = ?
            """,
            (user_id, client_token),
        ).fetchone()[0]

        debits = conn.execute(
            """
            SELECT COUNT(*)
            FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    assert purchases == 1
    assert debits == 1

def test_purchase_batch_success_multiple_products_and_quantities(
    purchase_service,
    wallet_service,
    catalog_service,
    temp_db,
):
    """Compra v?rios produtos e unidades com apenas um d?bito."""
    user_id = 1
    wallet_service.add_funds(user_id, 5000)

    battle_pass = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]
    vandal = catalog_service.list_products(
        search_query="Vandal Prime"
    )[0]

    conn = get_connection(temp_db)
    try:
        initial_purchases = conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]

        initial_debits = conn.execute(
            """
            SELECT COUNT(*) FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    result = purchase_service.process_purchase_batch(
        user_id=user_id,
        items={
            battle_pass.id: 2,
            vandal.id: 1,
        },
        client_token="BATCH-MULTIPLE-001",
    )

    expected_total = battle_pass.price_gc * 2 + vandal.price_gc

    assert result["success"] is True
    assert result["item_count"] == 3
    assert result["total_gc"] == expected_total
    assert result["new_balance"] == 5800 - expected_total
    assert wallet_service.get_balance(user_id) == 5800 - expected_total
    assert len(result["purchase_ids"]) == 3
    assert len(set(result["transaction_ids"])) == 3

    conn = get_connection(temp_db)
    try:
        final_purchases = conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]

        final_debits = conn.execute(
            """
            SELECT COUNT(*) FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]

        registered_units = conn.execute(
            """
            SELECT COUNT(*) FROM purchases
            WHERE user_id = ? AND transaction_id LIKE 'batch-BATCH-MULTIPLE-001-%'
            """,
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    assert final_purchases == initial_purchases + 3
    assert final_debits == initial_debits + 1
    assert registered_units == 3


def test_purchase_batch_rejects_insufficient_balance(
    purchase_service,
    wallet_service,
    catalog_service,
    temp_db,
):
    """Saldo insuficiente n?o pode gerar d?bito nem hist?rico."""
    user_id = 1
    vandal = catalog_service.list_products(
        search_query="Vandal Prime"
    )[0]

    initial_balance = wallet_service.get_balance(user_id)

    conn = get_connection(temp_db)
    try:
        initial_purchases = conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]
        initial_debits = conn.execute(
            """
            SELECT COUNT(*) FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    with pytest.raises(InsufficientFundsError):
        purchase_service.process_purchase_batch(
            user_id=user_id,
            items={vandal.id: 1},
        )

    assert wallet_service.get_balance(user_id) == initial_balance

    conn = get_connection(temp_db)
    try:
        assert conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0] == initial_purchases

        assert conn.execute(
            """
            SELECT COUNT(*) FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0] == initial_debits
    finally:
        conn.close()


def test_purchase_batch_rejects_nonexistent_product(purchase_service):
    with pytest.raises(ProductNotFoundError):
        purchase_service.process_purchase_batch(
            user_id=1,
            items={99999: 1},
        )


def test_purchase_batch_rejects_duplicate_token(
    purchase_service,
    wallet_service,
    catalog_service,
    temp_db,
):
    """Repetir o mesmo token n?o pode cobrar o carrinho novamente."""
    user_id = 1
    wallet_service.add_funds(user_id, 2000)

    battle_pass = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]

    token = "BATCH-DUPLICATE-001"
    initial_balance = wallet_service.get_balance(user_id)

    first_result = purchase_service.process_purchase_batch(
        user_id=user_id,
        items={battle_pass.id: 1},
        client_token=token,
    )

    with pytest.raises(DuplicateTransactionError):
        purchase_service.process_purchase_batch(
            user_id=user_id,
            items={battle_pass.id: 1},
            client_token=token,
        )

    assert wallet_service.get_balance(user_id) == (
        initial_balance - battle_pass.price_gc
    )

    conn = get_connection(temp_db)
    try:
        purchases = conn.execute(
            """
            SELECT COUNT(*) FROM purchases
            WHERE user_id = ? AND transaction_id LIKE ?
            """,
            (user_id, f"batch-{token}-%"),
        ).fetchone()[0]

        assert purchases == 1
    finally:
        conn.close()


def test_purchase_batch_rollback_when_record_fails(
    purchase_service,
    wallet_service,
    catalog_service,
    temp_db,
):
    """Falha em qualquer registro deve desfazer o d?bito agregado."""
    user_id = 1
    wallet_service.add_funds(user_id, 2000)

    battle_pass = catalog_service.list_products(
        search_query="Battle Pass"
    )[0]

    initial_balance = wallet_service.get_balance(user_id)

    conn = get_connection(temp_db)
    try:
        initial_purchases = conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]

        initial_debits = conn.execute(
            """
            SELECT COUNT(*) FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]

        conn.execute(
            """
            CREATE TRIGGER force_batch_purchase_failure
            BEFORE INSERT ON purchases
            BEGIN
                SELECT RAISE(ABORT, 'Falha simulada no carrinho');
            END;
            """
        )
        conn.commit()
    finally:
        conn.close()

    with pytest.raises(Exception):
        purchase_service.process_purchase_batch(
            user_id=user_id,
            items={battle_pass.id: 2},
        )

    assert wallet_service.get_balance(user_id) == initial_balance

    conn = get_connection(temp_db)
    try:
        final_purchases = conn.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]

        final_debits = conn.execute(
            """
            SELECT COUNT(*) FROM wallet_transactions
            WHERE user_id = ? AND type = 'DEBIT'
            """,
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    assert final_purchases == initial_purchases
    assert final_debits == initial_debits
