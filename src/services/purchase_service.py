
"""
Serviço 3: Histórico de Compras e Orquestração de Compras Seguras (PurchaseService)
Responsável por orquestrar o fluxo transacional completo de compras,
garantir a atomicidade entre débito e registro, proteger contra fraudes/duplicações
e consultar o histórico de compras com persistência no SQLite.
"""
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional
import sqlite3

from src.database.database import get_connection, DEFAULT_DB_PATH
from src.models.models import Purchase
from src.services.catalog_service import CatalogService
from src.services.wallet_service import WalletService, InsufficientFundsError


class ProductNotFoundError(Exception):
    """Lançada quando o item solicitado não existe no catálogo da vitrine."""
    pass


class DuplicateTransactionError(Exception):
    """Lançada quando uma requisição duplicada (replay) é detectada."""
    pass


class PurchaseService:
    def __init__(
        self,
        db_path: Optional[str] = None,
        catalog_service: Optional[CatalogService] = None,
        wallet_service: Optional[WalletService] = None,
    ):
        self.db_path = db_path or DEFAULT_DB_PATH
        self.catalog_service = catalog_service or CatalogService(self.db_path)
        self.wallet_service = wallet_service or WalletService(self.db_path)

    def process_purchase(
        self,
        user_id: int,
        product_id: int,
        client_token: Optional[str] = None,
    ) -> Dict:
        """
        Executa o fluxo integrado de compra com garantia ACID.

        REGRAS DE SEGURANÇA ESTRITAS:
        1. Preço certificado: O preço é obtido DIRETAMENTE da Vitrine de Itens.
        2. Idempotência: Proteção contra requisições repetidas via client_token.
        3. Transação atômica: Qualquer falha provoca rollback completo.
        4. O débito e o registro no histórico ocorrem na MESMA transação.
        5. Datas de compras são registradas em UTC, seguindo o padrão do SQLite.
        """
        # 1. Consulta o item e preço oficial na Vitrine
        transaction_id = (
            client_token.strip()
            if client_token and client_token.strip()
            else f"tx-{uuid.uuid4().hex[:12]}"
        )

        conn = get_connection(self.db_path)

        try:
            cursor = conn.cursor()

            # Bloqueio imediato para evitar concorrência e race condition
            cursor.execute("BEGIN IMMEDIATE")

            # Consulta o produto dentro da mesma transacao da compra.
            cursor.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,),
            )
            product_row = cursor.fetchone()

            if product_row is None:
                raise ProductNotFoundError(
                    f"Produto ID {product_id} nao encontrado na vitrine oficial."
                )

            product = self.catalog_service._map_row_to_product(product_row)



            # 3. Proteção contra transação duplicada (Anti-Replay)
            cursor.execute(
                "SELECT id FROM purchases WHERE transaction_id = ?",
                (transaction_id,),
            )

            if cursor.fetchone():
                raise DuplicateTransactionError(
                    f"Transação duplicada detectada com o token: {transaction_id}"
                )

            # 4. Debita atomicamente da carteira
            new_balance = self.wallet_service.debit_funds_atomic(
                conn=conn,
                user_id=user_id,
                amount_gc=product.price_gc,
                description=f"Compra VECTRA: {product.name} ({product.game})",
            )

            # 5. Registra a compra usando UTC, em conformidade com SQLite CURRENT_TIMESTAMP
            now_str = datetime.now(timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            cursor.execute(
                """
                INSERT INTO purchases (
                    transaction_id,
                    user_id,
                    product_id,
                    product_name,
                    game,
                    price_gc,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    transaction_id,
                    user_id,
                    product.id,
                    product.name,
                    product.game,
                    product.price_gc,
                    now_str,
                ),
            )

            purchase_id = cursor.lastrowid

            # 6. Confirma todas as operações juntas
            conn.commit()

            return {
                "success": True,
                "purchase_id": purchase_id,
                "transaction_id": transaction_id,
                "product_id": product.id,
                "product_name": product.name,
                "game": product.game,
                "price_gc": product.price_gc,
                "new_balance": new_balance,
                "created_at": now_str,
                "message": f"Compra de {product.name} realizada com sucesso!",
            }

        except Exception:
            # Qualquer falha garante que NENHUM GC seja debitado
            conn.rollback()
            raise

        finally:
            conn.close()

    def get_user_purchases(
        self,
        user_id: int,
        limit: int = 50,
    ) -> List[Purchase]:
        """
        Retorna o histórico de compras de um usuário,
        ordenado das mais recentes para as mais antigas.
        """
        conn = get_connection(self.db_path)

        try:
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT * FROM purchases
                WHERE user_id = ?
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (user_id, limit),
            )

            rows = cursor.fetchall()

            return [
                Purchase(
                    id=row["id"],
                    transaction_id=row["transaction_id"],
                    user_id=row["user_id"],
                    product_id=row["product_id"],
                    product_name=row["product_name"],
                    game=row["game"],
                    price_gc=row["price_gc"],
                    created_at=str(row["created_at"]),
                )
                for row in rows
            ]

        finally:
            conn.close()
