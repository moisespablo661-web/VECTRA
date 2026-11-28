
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

    def process_purchase_batch(
        self,
        user_id: int,
        items: Dict[int, int],
        client_token: Optional[str] = None,
    ) -> Dict:
        """
        Finaliza um carrinho inteiro em uma única transação SQLite.

        items deve ser um dicionário no formato:
        {product_id: quantity}

        O preço é sempre consultado no banco. O débito agregado e
        todos os registros do histórico são confirmados juntos.
        """
        if not isinstance(items, dict) or not items:
            raise ValueError("O carrinho precisa conter pelo menos um produto.")

        normalized_items = {}

        for product_id, quantity in items.items():
            if type(product_id) is not int or product_id <= 0:
                raise ValueError("ID de produto inválido.")

            if type(quantity) is not int or quantity <= 0:
                raise ValueError(
                    f"Quantidade inválida para o produto {product_id}."
                )

            normalized_items[product_id] = quantity

        if client_token is not None:
            if not isinstance(client_token, str) or not client_token.strip():
                raise ValueError("Token do carrinho inválido.")
            batch_token = client_token.strip()
        else:
            batch_token = uuid.uuid4().hex

        conn = get_connection(self.db_path)

        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN IMMEDIATE")

            products = []
            total_gc = 0
            item_count = sum(normalized_items.values())

            # Consulta os produtos e seus preços oficiais dentro da transação.
            for product_id, quantity in sorted(normalized_items.items()):
                cursor.execute(
                    "SELECT * FROM products WHERE id = ?",
                    (product_id,),
                )
                product_row = cursor.fetchone()

                if product_row is None:
                    raise ProductNotFoundError(
                        f"Produto ID {product_id} não encontrado na vitrine oficial."
                    )

                product = self.catalog_service._map_row_to_product(
                    product_row
                )

                if type(product.price_gc) is not int or product.price_gc <= 0:
                    raise ValueError(
                        f"Preço inválido para o produto {product.name}."
                    )

                total_gc += product.price_gc * quantity
                products.append((product, quantity))

            # Cada unidade terá um transaction_id próprio.
            purchase_records = []
            unit_index = 0

            for product, quantity in products:
                for _ in range(quantity):
                    transaction_id = (
                        f"batch-{batch_token}-{unit_index}"
                    )
                    unit_index += 1

                    cursor.execute(
                        "SELECT id FROM purchases WHERE transaction_id = ?",
                        (transaction_id,),
                    )

                    if cursor.fetchone():
                        raise DuplicateTransactionError(
                            "Carrinho duplicado: "
                            f"transação {transaction_id} já registrada."
                        )

                    purchase_records.append(
                        (transaction_id, product)
                    )

            # Um único débito para o valor total do carrinho.
            new_balance = self.wallet_service.debit_funds_atomic(
                conn=conn,
                user_id=user_id,
                amount_gc=total_gc,
                description=(
                    f"Compra VECTRA: carrinho com {item_count} unidade(s)"
                ),
            )

            now_str = datetime.now(timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            purchase_ids = []
            transaction_ids = []

            # Registra uma linha por unidade comprada.
            for transaction_id, product in purchase_records:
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

                purchase_ids.append(cursor.lastrowid)
                transaction_ids.append(transaction_id)

            conn.commit()

            return {
                "success": True,
                "purchase_ids": purchase_ids,
                "transaction_ids": transaction_ids,
                "total_gc": total_gc,
                "item_count": item_count,
                "new_balance": new_balance,
                "created_at": now_str,
                "items": [
                    {
                        "product_id": product.id,
                        "product_name": product.name,
                        "game": product.game,
                        "price_gc": product.price_gc,
                        "quantity": quantity,
                        "subtotal_gc": product.price_gc * quantity,
                    }
                    for product, quantity in products
                ],
                "message": (
                    f"Compra do carrinho realizada com sucesso: "
                    f"{item_count} unidade(s)."
                ),
            }

        except Exception:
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
