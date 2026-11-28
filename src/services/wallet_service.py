"""
Serviço 2: Carteira / Moedas do Jogador (WalletService)
Responsável por consultar saldo, adicionar moedas GC demonstrativas,
validar limites e registrar movimentações financeiras com auditoria.
Garante que o saldo NUNCA fique negativo e impede manipulações indevidas.
"""
from typing import List, Optional
import sqlite3

from src.database.database import get_connection, DEFAULT_DB_PATH
from src.models.models import Wallet, WalletTransaction


class InsufficientFundsError(Exception):
    """Lançada quando a carteira não possui saldo GC suficiente para o débito."""
    pass


class InvalidAmountError(Exception):
    """Lançada quando o valor solicitado para movimentação é inválido."""
    pass


class WalletService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_DB_PATH


    def get_wallet(self, user_id: int) -> Wallet:
        """
        Retorna a carteira do usuário com criação protegida contra concorrência.
        """
        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError(
                "O ID do usu\u00e1rio deve ser um n\u00famero inteiro estritamente positivo."
            )

        conn = get_connection(self.db_path)

        try:
            cursor = conn.cursor()

            # Reserva a escrita antes de consultar ou criar a carteira.
            cursor.execute("BEGIN IMMEDIATE")

            cursor.execute(
                "SELECT * FROM wallets WHERE user_id = ?",
                (user_id,),
            )
            row = cursor.fetchone()

            if not row:
                cursor.execute(
                    "SELECT id FROM users WHERE id = ?",
                    (user_id,),
                )

                if not cursor.fetchone():
                    raise LookupError(
                        f"Usu\u00e1rio com ID {user_id} n\u00e3o encontrado."
                    )

                cursor.execute(
                    "INSERT INTO wallets (user_id, balance_gc) VALUES (?, 0)",
                    (user_id,),
                )

                cursor.execute(
                    "SELECT * FROM wallets WHERE user_id = ?",
                    (user_id,),
                )
                row = cursor.fetchone()

            wallet = Wallet(
                id=row["id"],
                user_id=row["user_id"],
                balance_gc=row["balance_gc"],
                updated_at=str(row["updated_at"]),
            )

            conn.commit()
            return wallet

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def get_balance(self, user_id: int) -> int:
        """Retorna o saldo real em GC do usuário."""
        wallet = self.get_wallet(user_id)
        return wallet.balance_gc

    def has_sufficient_balance(self, user_id: int, amount_gc: int) -> bool:
        """Verifica se o usuário possui saldo suficiente sem realizar débito."""
        if (
            isinstance(amount_gc, bool)
            or not isinstance(amount_gc, int)
            or amount_gc <= 0
        ):
            return False

        try:
            return self.get_balance(user_id) >= amount_gc
        except (LookupError, ValueError):
            return False

    def add_funds(
        self,
        user_id: int,
        amount_gc: int,
        description: str = "Recarga demonstrativa de GC",
    ) -> int:
        """
        Adiciona créditos demonstrativos de GC à carteira.
        Operação atômica que audita na tabela wallet_transactions.
        """
        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError(
                "O ID do usuário deve ser um número inteiro estritamente positivo."
            )

        if (
            isinstance(amount_gc, bool)
            or not isinstance(amount_gc, int)
            or amount_gc <= 0
        ):
            raise InvalidAmountError(
                "O valor a adicionar deve ser um número inteiro maior que zero."
            )

        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN IMMEDIATE")

            # Garante que a carteira existe.
            cursor.execute(
                "SELECT balance_gc FROM wallets WHERE user_id = ?",
                (user_id,),
            )
            row = cursor.fetchone()

            if not row:
                # Verifica se o usuário existe
                cursor.execute(
                    "SELECT id FROM users WHERE id = ?",
                    (user_id,),
                )
                if not cursor.fetchone():
                    raise LookupError(
                        f"Usuário com ID {user_id} não encontrado."
                    )
                current_balance = 0
            else:
                current_balance = row["balance_gc"]

            new_balance = current_balance + amount_gc

            if row:
                cursor.execute(
                    """
                    UPDATE wallets
                    SET balance_gc = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                    """,
                    (new_balance, user_id),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO wallets (user_id, balance_gc)
                    VALUES (?, ?)
                    """,
                    (user_id, new_balance),
                )

            # Registro de auditoria.
            cursor.execute(
                """
                INSERT INTO wallet_transactions
                    (user_id, type, amount_gc, balance_after, description)
                VALUES (?, 'CREDIT', ?, ?, ?)
                """,
                (user_id, amount_gc, new_balance, description),
            )

            conn.commit()
            return new_balance

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def debit_funds_atomic(
        self,
        conn: sqlite3.Connection,
        user_id: int,
        amount_gc: int,
        description: str,
    ) -> int:
        """
        Executa o débito de forma atômica dentro de uma transação aberta externa.
        Garante que o saldo não fique negativo.
        """
        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError(
                "O ID do usuário deve ser um número inteiro estritamente positivo."
            )

        if (
            isinstance(amount_gc, bool)
            or not isinstance(amount_gc, int)
            or amount_gc <= 0
        ):
            raise InvalidAmountError(
                "O valor para débito deve ser um número inteiro maior que zero."
            )

        cursor = conn.cursor()
        cursor.execute(
            "SELECT balance_gc FROM wallets WHERE user_id = ?",
            (user_id,),
        )
        row = cursor.fetchone()

        if not row:
            raise InsufficientFundsError(
                "Carteira do usuário não encontrada."
            )

        current_balance = row["balance_gc"]

        if current_balance < amount_gc:
            raise InsufficientFundsError(
                f"Saldo insuficiente: Saldo atual de {current_balance} GC "
                f"é menor que o valor do débito de {amount_gc} GC."
            )

        new_balance = current_balance - amount_gc

        cursor.execute(
            """
            UPDATE wallets
            SET balance_gc = ?, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
            """,
            (new_balance, user_id),
        )

        cursor.execute(
            """
            INSERT INTO wallet_transactions
                (user_id, type, amount_gc, balance_after, description)
            VALUES (?, 'DEBIT', ?, ?, ?)
            """,
            (user_id, amount_gc, new_balance, description),
        )

        return new_balance

    def get_transactions(
        self,
        user_id: int,
        limit: int = 50,
    ) -> List[WalletTransaction]:
        """Retorna as movimentações recentes da carteira."""
        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError(
                "O ID do usuário deve ser um número inteiro estritamente positivo."
            )

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit <= 0
        ):
            raise ValueError(
                "O limite de transações deve ser um número inteiro estritamente positivo."
            )

        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT *
                FROM wallet_transactions
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, limit),
            )

            rows = cursor.fetchall()

            return [
                WalletTransaction(
                    id=row["id"],
                    user_id=row["user_id"],
                    transaction_type=row["type"],
                    amount_gc=row["amount_gc"],
                    balance_after=row["balance_after"],
                    description=row["description"],
                    created_at=str(row["created_at"]),
                )
                for row in rows
            ]
        finally:
            conn.close()
