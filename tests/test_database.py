"""
Testes de verificação do banco de dados SQLite, integridade referencial e seed demonstrativo.
"""
import sqlite3
import pytest

from src.database.database import get_connection, init_db, seed_demo_data


def _get_demo_user_id(cursor) -> int:
    """Helper de teste: obtém o ID do usuário demonstrativo dinamicamente pelo username."""
    cursor.execute("SELECT id FROM users WHERE username = 'saintpablo333'")
    row = cursor.fetchone()
    assert row is not None, "Usuário demonstrativo 'saintpablo333' não encontrado no banco."
    return row["id"]


def test_init_db_in_memory():
    """Valida se o schema e as tabelas são criados sem erros."""
    conn = get_connection(":memory:")

    with open("src/database/schema.sql", "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn.executescript(schema_sql)
    conn.commit()

    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row["name"] for row in cursor.fetchall()]

    assert "users" in tables
    assert "products" in tables
    assert "wallets" in tables
    assert "wallet_transactions" in tables
    assert "purchases" in tables

    conn.close()


def test_foreign_key_and_negative_balance_constraint():
    """Valida se o SQLite rejeita saldo negativo através da constraint CHECK."""
    conn = get_connection(":memory:")

    with open("src/database/schema.sql", "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    conn.commit()

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO users (username, email, password_hash, full_name)
        VALUES ('teste', 'teste@vectra.gg', 'hash', 'Teste')
        """
    )

    user_id = cursor.lastrowid

    # Saldo válido
    cursor.execute(
        "INSERT INTO wallets (user_id, balance_gc) VALUES (?, ?)",
        (user_id, 100),
    )
    conn.commit()

    # Tentativa de saldo negativo deve falhar
    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute(
            "UPDATE wallets SET balance_gc = -10 WHERE user_id = ?",
            (user_id,),
        )
        conn.commit()

    conn.close()


def test_seed_preserves_demo_password_hash(tmp_path):
    """
    BUG-05:
    Verifica se a inicialização repetida do banco preserva
    o hash da senha do usuário demonstrativo.
    """
    db_path = str(tmp_path / "vectra_test.db")

    # Primeira inicialização: cria o usuário demonstrativo.
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT password_hash
            FROM users
            WHERE LOWER(email) = LOWER(?)
            """,
            ("Saintpablo333@gmail.com",),
        )
        user = cursor.fetchone()
        assert user is not None
        original_hash = user["password_hash"]
    finally:
        conn.close()

    # Segunda inicialização: não deve gerar outro hash.
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT password_hash
            FROM users
            WHERE LOWER(email) = LOWER(?)
            """,
            ("Saintpablo333@gmail.com",),
        )
        user = cursor.fetchone()
        assert user is not None
        updated_hash = user["password_hash"]

        assert updated_hash == original_hash, (
            "BUG-05: o hash da senha foi alterado durante "
            "a segunda inicialização do banco."
        )
    finally:
        conn.close()


# =========================================================================
# TESTES DO RSK-09: Idempotência, Integridade e Recuperação da Carteira no Seed
# =========================================================================

def test_seed_preserves_existing_wallet_and_balance(tmp_path):
    """
    [RSK-09] Cenário 1: Preservação de carteira existente.
    Ao reexecutar o seed com um saldo já modificado (ex: 2.500 GC),
    o seed deve preservar integralmente a carteira e o saldo existente.
    """
    db_path = str(tmp_path / "seed_preserve.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        # Simula alteração legítima de saldo (usuário adicionou fundos)
        cursor.execute("UPDATE wallets SET balance_gc = 2500 WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    # Reexecuta o seed
    conn = get_connection(db_path)
    try:
        seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT balance_gc FROM wallets WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        assert row["balance_gc"] == 2500, "O seed sobrescreveu o saldo de uma carteira existente!"
    finally:
        conn.close()


def test_seed_restores_missing_wallet_with_zero_when_no_transactions(tmp_path):
    """
    [RSK-09] Cenário 2: Usuário demonstrativo existe, carteira apagada, SEM movimentações.
    O seed deve recriar a carteira com saldo 0 GC (sem injetar 800 GC artificiais).
    """
    db_path = str(tmp_path / "seed_no_tx.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("DELETE FROM wallet_transactions WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT balance_gc FROM wallets WHERE user_id = ?", (user_id,))
        wallet = cursor.fetchone()
        assert wallet is not None, "A carteira ausente não foi recriada!"
        assert wallet["balance_gc"] == 0, "Carteira sem histórico deve ser recriada com saldo 0 GC!"

        cursor.execute("SELECT COUNT(*) AS total FROM wallet_transactions WHERE user_id = ?", (user_id,))
        assert cursor.fetchone()["total"] == 0
    finally:
        conn.close()


def test_seed_restores_missing_wallet_with_arbitrary_first_credit(tmp_path):
    """
    [RSK-09] Cenário 3: Primeira movimentação com valor diferente dos 800 GC iniciais.
    Exemplo: Conta com crédito inicial de 350 GC seguido de débito de 150 GC.
    O saldo final deve ser exatamente 200 GC, provando que o seed não presume o valor 800.
    """
    db_path = str(tmp_path / "seed_arbitrary_first.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        cursor.execute("DELETE FROM wallet_transactions WHERE user_id = ?", (user_id,))
        cursor.execute(
            """
            INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'CREDIT', 350, 350, 'Crédito inicial personalizado')
            """,
            (user_id,),
        )
        cursor.execute(
            """
            INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'DEBIT', 150, 200, 'Débito subsequente')
            """,
            (user_id,),
        )
        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT balance_gc FROM wallets WHERE user_id = ?", (user_id,))
        wallet = cursor.fetchone()
        assert wallet is not None
        assert wallet["balance_gc"] == 200, "O saldo restaurado não considerou o crédito inicial arbitrário!"
    finally:
        conn.close()


def test_seed_restores_wallet_multi_step_credits_and_debits(tmp_path):
    """
    [RSK-09] Cenário 4: Continuidade matemática com múltiplos créditos e débitos.
    Fluxo sobre o crédito inicial de 800:
    +500  -> 1300
    -800  -> 500
    +1000 -> 1500
    -250  -> 1250
    -750  -> 500
    Saldo final esperado: 500 GC.
    """
    db_path = str(tmp_path / "seed_multi_step.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        steps = [
            ("CREDIT", 500, 1300, "Recarga 1"),
            ("DEBIT", 800, 500, "Compra 1"),
            ("CREDIT", 1000, 1500, "Recarga 2"),
            ("DEBIT", 250, 1250, "Compra 2"),
            ("DEBIT", 750, 500, "Compra 3"),
        ]
        for op, val, after, desc in steps:
            cursor.execute(
                """
                INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, op, val, after, desc),
            )

        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT balance_gc FROM wallets WHERE user_id = ?", (user_id,))
        wallet = cursor.fetchone()
        assert wallet is not None
        assert wallet["balance_gc"] == 500, f"Saldo incorreto: {wallet['balance_gc']} != 500"

        cursor.execute("SELECT COUNT(*) AS total FROM wallet_transactions WHERE user_id = ?", (user_id,))
        assert cursor.fetchone()["total"] == 6
    finally:
        conn.close()


def test_seed_aborts_on_arithmetic_divergence_in_intermediate_transaction(tmp_path):
    """
    [RSK-09] Cenário 5: Detecção de divergência em movimentação intermediária.
    Saldo anterior: 800. Crédito: 200. Esperado: 1000. Registrado fraudulento: 9999.
    O seed deve detectar a divergência e abortar com ValueError específico.
    """
    db_path = str(tmp_path / "seed_divergence.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        cursor.execute(
            """
            INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'CREDIT', 200, 9999, 'Transação fraudulenta adulterada')
            """,
            (user_id,),
        )
        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        with pytest.raises(ValueError, match="Histórico financeiro inconsistente.*divergência aritmética"):
            seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT * FROM wallets WHERE user_id = ?", (user_id,))
        assert cursor.fetchone() is None, "A carteira não deveria ter sido criada com histórico divergente!"
    finally:
        conn.close()


def test_seed_aborts_if_first_transaction_is_debit(tmp_path):
    """
    [RSK-09] Cenário 6: Rejeição de primeira movimentação DEBIT que gere saldo negativo.
    """
    db_path = str(tmp_path / "seed_debit_first.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        cursor.execute("DELETE FROM wallet_transactions WHERE user_id = ?", (user_id,))
        cursor.execute(
            """
            INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'DEBIT', 100, 0, 'Débito impossível como primeira transação')
            """,
            (user_id,),
        )
        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        with pytest.raises(ValueError, match="Histórico financeiro inconsistente.*primeira transação não pode ser um débito"):
            seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT * FROM wallets WHERE user_id = ?", (user_id,))
        assert cursor.fetchone() is None
    finally:
        conn.close()


def test_seed_aborts_on_invalid_transaction_amount(tmp_path):
    """
    [RSK-09] Cenário 7: Rejeição de quantias inválidas (amount_gc <= 0 ou booleanos).
    """
    db_path = str(tmp_path / "seed_invalid_amount.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        # Desativa triggers/checks temporariamente para simular corrupção bruta de banco
        cursor.execute("PRAGMA ignore_check_constraints = ON")
        cursor.execute(
            """
            INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'CREDIT', 0, 800, 'Quantia zero inválida')
            """,
            (user_id,),
        )
        cursor.execute("PRAGMA ignore_check_constraints = OFF")
        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        with pytest.raises(ValueError, match="Histórico financeiro inconsistente.*valor de transação inválido"):
            seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT * FROM wallets WHERE user_id = ?", (user_id,))
        assert cursor.fetchone() is None
    finally:
        conn.close()


def test_seed_aborts_on_invalid_transaction_type(tmp_path):
    """
    [RSK-09] Cenário 8: Rejeição de tipos inválidos (diferentes de 'CREDIT' e 'DEBIT').
    """
    db_path = str(tmp_path / "seed_invalid_type.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        cursor.execute("PRAGMA ignore_check_constraints = ON")
        cursor.execute(
            """
            INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'TRANSFERENCIA', 500, 1300, 'Tipo desconhecido')
            """,
            (user_id,),
        )
        cursor.execute("PRAGMA ignore_check_constraints = OFF")
        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        with pytest.raises(ValueError, match="Histórico financeiro inconsistente.*tipo de transação desconhecido"):
            seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT * FROM wallets WHERE user_id = ?", (user_id,))
        assert cursor.fetchone() is None
    finally:
        conn.close()


def test_seed_aborts_and_rolls_back_completely_on_inconsistent_history(tmp_path):
    """
    [RSK-09] Cenário 9: Garantia de Rollback Completo em falhas de integridade.
    Verifica que nenhuma alteração parcial é persistida e nenhuma carteira é criada.
    """
    db_path = str(tmp_path / "seed_rollback.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        cursor.execute(
            """
            INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'CREDIT', 200, 9999, 'Transação fraudulenta adulterada')
            """,
            (user_id,),
        )
        cursor.execute("DELETE FROM wallets WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    conn = get_connection(db_path)
    try:
        with pytest.raises(ValueError, match="Histórico financeiro inconsistente"):
            seed_demo_data(conn)

        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        # 1. Nenhuma carteira pode ter sido persistida
        cursor.execute("SELECT * FROM wallets WHERE user_id = ?", (user_id,))
        assert cursor.fetchone() is None, "Rollback falhou: carteira foi criada mesmo com histórico inconsistente!"

        # 2. O total de transações permanece exatamente o mesmo
        cursor.execute("SELECT COUNT(*) AS total FROM wallet_transactions WHERE user_id = ?", (user_id,))
        assert cursor.fetchone()["total"] == 2
    finally:
        conn.close()


def test_seed_is_strictly_idempotent(tmp_path):
    """
    [RSK-09] Cenário 10: Execuções consecutivas do seed.
    Garante que chamar o seed 3 vezes seguidas não duplica produtos, compras nem movimentações.
    """
    db_path = str(tmp_path / "seed_idempotent.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        # Executa mais duas vezes consecutivas
        seed_demo_data(conn)
        seed_demo_data(conn)

        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) AS total FROM users")
        assert cursor.fetchone()["total"] == 1

        cursor.execute("SELECT COUNT(*) AS total FROM wallets")
        assert cursor.fetchone()["total"] == 1

        cursor.execute("SELECT COUNT(*) AS total FROM products")
        assert cursor.fetchone()["total"] == 10

        user_id = _get_demo_user_id(cursor)
        cursor.execute("SELECT COUNT(*) AS total FROM wallet_transactions WHERE user_id = ?", (user_id,))
        assert cursor.fetchone()["total"] == 1

        cursor.execute("SELECT COUNT(*) AS total FROM purchases WHERE user_id = ?", (user_id,))
        assert cursor.fetchone()["total"] == 3
    finally:
        conn.close()


def test_seed_strictly_preserves_demo_password_hash_and_user_data(tmp_path):
    """
    [RSK-09] Cenário 11: Preservação estrita das credenciais e do hash da conta demonstrativa.
    """
    db_path = str(tmp_path / "seed_user_data.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT username, email, password_hash, full_name FROM users WHERE username = 'saintpablo333'")
        u1 = cursor.fetchone()

        seed_demo_data(conn)

        cursor.execute("SELECT username, email, password_hash, full_name FROM users WHERE username = 'saintpablo333'")
        u2 = cursor.fetchone()

        assert u1["username"] == u2["username"] == "saintpablo333"
        assert u1["email"] == u2["email"] == "Saintpablo333@gmail.com"
        assert u1["password_hash"] == u2["password_hash"]
        assert u1["full_name"] == u2["full_name"] == "Saint pablo"
    finally:
        conn.close()


def test_seed_rolls_back_changes_after_real_failure(tmp_path):
    """
    [RSK-09] Rollback após alteração real:
    a carteira é reconstruída, mas a inserção de produtos falha.
    Toda alteração feita pelo seed deve ser revertida.
    """
    db_path = str(tmp_path / "seed_real_rollback.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        # Remove dados que fariam o seed ignorar a criação de produtos.
        cursor.execute("DELETE FROM purchases")
        cursor.execute("DELETE FROM products")

        # Remove a carteira, mas preserva o histórico financeiro.
        cursor.execute(
            "DELETE FROM wallets WHERE user_id = ?",
            (user_id,),
        )

        # Força uma falha depois da reconstrução da carteira.
        cursor.execute(
            """
            CREATE TRIGGER force_product_insert_failure
            BEFORE INSERT ON products
            BEGIN
                SELECT RAISE(ABORT, 'Falha simulada no seed');
            END;
            """
        )
        conn.commit()

        with pytest.raises(
            sqlite3.IntegrityError,
            match="Falha simulada no seed",
        ):
            seed_demo_data(conn)

        # A carteira reconstruída pelo seed deve ter sido revertida.
        cursor.execute(
            "SELECT id FROM wallets WHERE user_id = ?",
            (user_id,),
        )
        assert cursor.fetchone() is None

        # Os produtos e compras também devem continuar ausentes.
        cursor.execute("SELECT COUNT(*) AS total FROM products")
        assert cursor.fetchone()["total"] == 0

        cursor.execute("SELECT COUNT(*) AS total FROM purchases")
        assert cursor.fetchone()["total"] == 0

        # O histórico financeiro original deve permanecer intacto.
        cursor.execute(
            "SELECT COUNT(*) AS total FROM wallet_transactions WHERE user_id = ?",
            (user_id,),
        )
        assert cursor.fetchone()["total"] == 1

    finally:
        conn.close()


def test_seed_does_not_commit_external_transaction(tmp_path):
    """
    [RSK-09] O seed não pode confirmar nem reverter
    uma transação que pertence ao chamador.
    """
    db_path = str(tmp_path / "seed_external_transaction.db")
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        user_id = _get_demo_user_id(cursor)

        # Inicia uma transação pertencente ao chamador.
        conn.execute("BEGIN")

        cursor.execute(
            "UPDATE users SET full_name = ? WHERE id = ?",
            ("Alteração externa temporária", user_id),
        )

        assert conn.in_transaction

        # Executa o seed dentro da transação externa.
        seed_demo_data(conn)

        # O seed não pode confirmar a transação externa.
        assert conn.in_transaction

        cursor.execute(
            "SELECT full_name FROM users WHERE id = ?",
            (user_id,),
        )
        assert cursor.fetchone()["full_name"] == "Alteração externa temporária"

        # O chamador continua controlando a transação.
        conn.rollback()

        assert not conn.in_transaction

    finally:
        if conn.in_transaction:
            conn.rollback()
        conn.close()

    # Confirma que a alteração externa não foi persistida.
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT full_name FROM users WHERE username = ?",
            ("saintpablo333",),
        )
        assert cursor.fetchone()["full_name"] == "Saint pablo"
    finally:
        conn.close()
