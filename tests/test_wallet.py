"""
Testes Unitários do Serviço 2: Carteira / Moedas do Jogador (WalletService)
"""

import pytest

from src.services.wallet_service import (
    WalletService,
    InsufficientFundsError,
    InvalidAmountError,
)

from src.database.database import get_connection


def test_get_initial_balance(wallet_service):
    """Valida se o saldo inicial do usuário demonstrativo (id=1) é 800 GC."""
    balance = wallet_service.get_balance(user_id=1)
    assert balance == 800


def test_add_funds_success(wallet_service):
    """Valida a recarga demonstrativa de saldo e registro no extrato."""
    initial = wallet_service.get_balance(user_id=1)

    new_balance = wallet_service.add_funds(
        user_id=1,
        amount_gc=500,
        description="Teste de recarga"
    )

    assert new_balance == initial + 500
    assert wallet_service.get_balance(user_id=1) == new_balance

    # Confirma registro na auditoria
    txs = wallet_service.get_transactions(user_id=1)

    assert len(txs) >= 1
    assert txs[0].transaction_type == "CREDIT"
    assert txs[0].amount_gc == 500


def test_add_funds_rejects_negative_or_zero(wallet_service):
    """Garante que não é possível adicionar valores negativos ou zero."""
    with pytest.raises(InvalidAmountError):
        wallet_service.add_funds(
            user_id=1,
            amount_gc=-100
        )

    with pytest.raises(InvalidAmountError):
        wallet_service.add_funds(
            user_id=1,
            amount_gc=0
        )


def test_has_sufficient_balance(wallet_service):
    """Valida verificação booleana de saldo."""
    # Usuário tem 800 GC
    assert wallet_service.has_sufficient_balance(
        user_id=1,
        amount_gc=500
    ) is True

    assert wallet_service.has_sufficient_balance(
        user_id=1,
        amount_gc=800
    ) is True

    assert wallet_service.has_sufficient_balance(
        user_id=1,
        amount_gc=801
    ) is False


@pytest.mark.parametrize("amount_gc", [True, False])
def test_add_funds_rejects_boolean_values(wallet_service, amount_gc):
    """Garante que valores booleanos não sejam aceitos como quantias."""
    with pytest.raises(InvalidAmountError):
        wallet_service.add_funds(
            user_id=1,
            amount_gc=amount_gc
        )


@pytest.mark.parametrize("amount_gc", [True, False])
def test_debit_funds_atomic_rejects_boolean_values(wallet_service, amount_gc):
    """Garante que valores booleanos não sejam aceitos em débitos."""
    conn = get_connection(wallet_service.db_path)

    try:
        with pytest.raises(InvalidAmountError):
            wallet_service.debit_funds_atomic(
                conn=conn,
                user_id=1,
                amount_gc=amount_gc,
                description="Teste de validação"
            )
    finally:
        conn.close()


@pytest.mark.parametrize(
    "amount_gc",
    [True, False, 1.5, "100", None, 0, -1]
)
def test_has_sufficient_balance_rejects_invalid_amounts(
    wallet_service,
    amount_gc
):
    """Garante que valores inválidos sejam rejeitados na consulta de saldo."""
    assert wallet_service.has_sufficient_balance(
        user_id=1,
        amount_gc=amount_gc
    ) is False


@pytest.mark.parametrize(
    "invalid_limit",
    [-1, 0, -50, True, False, 10.5, "50", None]
)
def test_get_transactions_rejects_invalid_limits(wallet_service, invalid_limit):
    """
    [RSK-07] Garante que limites inválidos (negativos, zero, booleanos, decimais, strings, None)
    sejam rejeitados com ValueError.
    """
    with pytest.raises(ValueError, match="limite.*inteiro estritamente positivo"):
        wallet_service.get_transactions(user_id=1, limit=invalid_limit)


def test_get_transactions_accepts_valid_limits(wallet_service):
    """
    [RSK-07] Valida que limites inteiros estritamente positivos funcionam corretamente.
    """
    # Adiciona 3 recargas para ter múltiplas movimentações
    wallet_service.add_funds(user_id=1, amount_gc=100, description="Recarga 1")
    wallet_service.add_funds(user_id=1, amount_gc=200, description="Recarga 2")
    wallet_service.add_funds(user_id=1, amount_gc=300, description="Recarga 3")

    # Limite 1 deve trazer no máximo 1 transação
    txs_1 = wallet_service.get_transactions(user_id=1, limit=1)
    assert len(txs_1) == 1
    assert txs_1[0].amount_gc == 300  # A mais recente

    # Limite 2 deve trazer exatamente 2 transações
    txs_2 = wallet_service.get_transactions(user_id=1, limit=2)
    assert len(txs_2) == 2

    # Limite padrão (50) deve trazer todas as 4 (1 inicial + 3 novas)
    txs_all = wallet_service.get_transactions(user_id=1)
    assert len(txs_all) == 4


# =========================================================================
# TESTES DO RSK-08: get_wallet(user_id) nos 4 cenários arquiteturais
# =========================================================================

def test_get_wallet_existing_user_with_wallet(wallet_service):
    """
    [RSK-08] Cenário 1: Usuário existente COM carteira.
    Deve retornar a carteira existente com seu saldo correspondente.
    """
    wallet = wallet_service.get_wallet(user_id=1)
    assert wallet is not None
    assert wallet.user_id == 1
    assert wallet.balance_gc == 800


def test_get_wallet_existing_user_without_wallet(wallet_service):
    """
    [RSK-08] Cenário 2: Usuário existente SEM carteira.
    Deve criar a carteira de forma segura com saldo 0 GC e retorná-la.
    """
    conn = get_connection(wallet_service.db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO users (username, email, password_hash, full_name)
            VALUES (?, ?, ?, ?)
            """,
            ("usuario_sem_carteira", "semcarteira@teste.com", "hash_fake", "Sem Carteira"),
        )
        new_user_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    # Chama get_wallet para o novo usuário
    wallet = wallet_service.get_wallet(user_id=new_user_id)
    assert wallet is not None
    assert wallet.user_id == new_user_id
    assert wallet.balance_gc == 0

    # Confirma que o saldo é 0 via get_balance
    assert wallet_service.get_balance(user_id=new_user_id) == 0


def test_get_wallet_nonexistent_user_raises_lookup_error(wallet_service):
    """
    [RSK-08] Cenário 3: Usuário inexistente.
    Deve lançar LookupError de forma semântica em vez de deixar estourar sqlite3.IntegrityError.
    """
    with pytest.raises(LookupError, match="não encontrado"):
        wallet_service.get_wallet(user_id=99999)


@pytest.mark.parametrize(
    "invalid_user_id",
    [True, False, 0, -1, -99, 1.5, "1", None]
)
def test_get_wallet_invalid_user_id_raises_value_error(wallet_service, invalid_user_id):
    """
    [RSK-08] Cenário 4: Identificador inválido de usuário.
    Deve lançar ValueError para booleanos, zero, negativos, decimais, strings ou None.
    """
    with pytest.raises(ValueError, match="ID do usuário.*inteiro estritamente positivo"):
        wallet_service.get_wallet(user_id=invalid_user_id)
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier


def test_add_funds_concurrent_operations_preserve_balance(wallet_service):
    """
    [RSK-10] Duas recargas simultâneas devem preservar todas as atualizações.
    Cada operação utiliza sua própria conexão SQLite.
    """
    initial_balance = wallet_service.get_balance(user_id=1)
    barrier = Barrier(2)

    def perform_deposit(amount, description):
        barrier.wait()
        return wallet_service.add_funds(
            user_id=1,
            amount_gc=amount,
            description=description
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_1 = executor.submit(
            perform_deposit,
            100,
            "RSK-10 Recarga concorrente 1"
        )
        future_2 = executor.submit(
            perform_deposit,
            200,
            "RSK-10 Recarga concorrente 2"
        )

        result_1 = future_1.result()
        result_2 = future_2.result()

    expected_balance = initial_balance + 300

    assert wallet_service.get_balance(user_id=1) == expected_balance
    assert result_1 in (initial_balance + 100, expected_balance)
    assert result_2 in (initial_balance + 200, expected_balance)

    transactions = wallet_service.get_transactions(user_id=1)

    concurrent_transactions = [
        tx for tx in transactions
        if tx.description in (
            "RSK-10 Recarga concorrente 1",
            "RSK-10 Recarga concorrente 2"
        )
    ]

    assert len(concurrent_transactions) == 2
    assert all(
        tx.transaction_type == "CREDIT"
        for tx in concurrent_transactions
    )
    assert sum(tx.amount_gc for tx in concurrent_transactions) == 300
def test_get_wallet_concurrent_creation(wallet_service, temp_db):
    """
    [RSK-10] Duas chamadas simultâneas não devem criar carteiras duplicadas
    nem provocar IntegrityError para o mesmo usuário.
    """
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    conn = get_connection(temp_db)

    try:
        cursor = conn.execute(
            """
            INSERT INTO users (username, email, password_hash, full_name)
            VALUES (?, ?, ?, ?)
            """,
            (
                "usuario_concorrente",
                "concorrente@teste.com",
                "hash_fake",
                "Usuario Concorrente"
            )
        )
        user_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    barrier = Barrier(2)

    def create_wallet():
        barrier.wait()
        return wallet_service.get_wallet(user_id=user_id)

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_1 = executor.submit(create_wallet)
        future_2 = executor.submit(create_wallet)

        wallet_1 = future_1.result()
        wallet_2 = future_2.result()

    assert wallet_1.user_id == user_id
    assert wallet_2.user_id == user_id
    assert wallet_1.balance_gc == 0
    assert wallet_2.balance_gc == 0

    conn = get_connection(temp_db)

    try:
        count = conn.execute(
            "SELECT COUNT(*) FROM wallets WHERE user_id = ?",
            (user_id,)
        ).fetchone()[0]
    finally:
        conn.close()

    assert count == 1
