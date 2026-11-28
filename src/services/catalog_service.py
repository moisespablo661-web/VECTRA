"""
Serviço 1: Vitrine de Itens (CatalogService)
Responsável por cadastrar, consultar, filtrar e pesquisar produtos do catálogo.
Garante a integridade dos dados e que os preços certificados pelo backend sejam respeitados.
"""

from typing import List, Optional
import sqlite3
import unicodedata

from src.database.database import get_connection, DEFAULT_DB_PATH
from src.models.models import Product


class CatalogService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_DB_PATH

    @staticmethod
    def _normalize_search_text(value: Optional[str]) -> str:
        normalized = unicodedata.normalize("NFKD", value or "")
        return "".join(
            char for char in normalized
            if not unicodedata.combining(char)
        ).casefold()

    def _map_row_to_product(self, row: sqlite3.Row) -> Product:
        image_url = (row["image_url"] or "").strip()

        # Corrige nomes antigos para arquivos que existem em assets.
        image_aliases = {
            "vandal_prime.png": "Mais populares/Rifle Dourado em Pixel Art.png",
            "vandal_reaver.png": "download (6).png",
            "mp40_cobra.png": "Mais populares/download (2).png",
            "midas.png": "Historico de compras/image.png",
        }
        image_url = image_aliases.get(image_url.casefold(), image_url)

        # O Flet já usa assets_dir="assets".
        # Portanto, os caminhos devem ser relativos à pasta assets,
        # sem repetir o prefixo "assets/".
        if image_url and not image_url.startswith(("http://", "https://")):
            if image_url.startswith("assets/"):
                image_url = image_url[len("assets/"):]

        return Product(
            id=row["id"],
            name=row["name"],
            game=row["game"],
            category=row["category"],
            description=row["description"],
            price_gc=row["price_gc"],
            image_url=image_url,
            is_popular=bool(row["is_popular"]),
            is_featured=bool(row["is_featured"]),
            created_at=str(row["created_at"]),
        )

    def list_products(
        self,
        category: Optional[str] = None,
        search_query: Optional[str] = None,
        only_popular: bool = False,
        only_featured: bool = False,
    ) -> List[Product]:
        """Consulta produtos com filtros combináveis de categoria, busca textual e destaques."""
        conn = get_connection(self.db_path)
        try:
            sql = "SELECT * FROM products WHERE 1=1"
            params = []

            if category and category.lower() != "todos":
                sql += " AND LOWER(category) = LOWER(?)"
                params.append(category)

            if only_popular:
                sql += " AND is_popular = 1"

            if only_featured:
                sql += " AND is_featured = 1"

            sql += " ORDER BY id ASC"

            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()

            products = [self._map_row_to_product(row) for row in rows]

            if search_query and search_query.strip():
                term = self._normalize_search_text(search_query.strip())

                if len(term) == 1:
                    # Uma letra procura pelo início do nome, ignorando acentos.
                    products = [
                        product for product in products
                        if (
                            self._normalize_search_text(product.name).startswith(term)
                            or self._normalize_search_text(product.game).startswith(term)
                        )
                    ]
                else:
                    # Mais caracteres procuram no nome do produto ou do jogo.
                    products = [
                        product for product in products
                        if term in self._normalize_search_text(product.name)
                        or term in self._normalize_search_text(product.game)
                    ]

            return products
        finally:
            conn.close()

    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        """Obtém detalhes do produto pelo ID diretamente do catálogo oficial."""
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,),
            )
            row = cursor.fetchone()

            if row:
                return self._map_row_to_product(row)

            return None
        finally:
            conn.close()

    def get_categories(self) -> List[str]:
        """Retorna lista única de categorias disponíveis no catálogo."""
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT category FROM products ORDER BY category ASC"
            )
            return [row["category"] for row in cursor.fetchall()]
        finally:
            conn.close()

    def create_or_update_product(
        self,
        name: str,
        game: str,
        category: str,
        description: str,
        price_gc: int,
        image_url: str = "",
        is_popular: bool = False,
        is_featured: bool = False,
        product_id: Optional[int] = None,
    ) -> Product:
        """
        Cadastra ou atualiza uma skin/item.
        Impede preços menores ou iguais a zero, tipos incorretos e valores booleanos.
        """

        if not name or not name.strip():
            raise ValueError("O nome do produto é obrigatório.")

        if not game or not game.strip():
            raise ValueError("O jogo associado é obrigatório.")

        if not category or not category.strip():
            raise ValueError("A categoria é obrigatória.")

        if (
            isinstance(price_gc, bool)
            or not isinstance(price_gc, int)
            or price_gc <= 0
        ):
            raise ValueError(
                f"Fraude ou valor inválido detectado: O preço em GC deve ser "
                f"um número inteiro estritamente positivo (recebido: {price_gc})."
            )

        conn = get_connection(self.db_path)

        try:
            cursor = conn.cursor()

            pop_int = 1 if is_popular else 0
            feat_int = 1 if is_featured else 0

            if product_id is not None:
                cursor.execute(
                    """
                    UPDATE products
                    SET name = ?, game = ?, category = ?, description = ?,
                        price_gc = ?, image_url = ?, is_popular = ?, is_featured = ?
                    WHERE id = ?
                    """,
                    (
                        name.strip(),
                        game.strip(),
                        category.strip(),
                        description.strip(),
                        price_gc,
                        image_url,
                        pop_int,
                        feat_int,
                        product_id,
                    ),
                )

                if cursor.rowcount == 0:
                    raise LookupError(
                        f"Produto com ID {product_id} não encontrado."
                    )

                pid = product_id

            else:
                cursor.execute(
                    """
                    INSERT INTO products (
                        name, game, category, description,
                        price_gc, image_url, is_popular, is_featured
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        name.strip(),
                        game.strip(),
                        category.strip(),
                        description.strip(),
                        price_gc,
                        image_url,
                        pop_int,
                        feat_int,
                    ),
                )

                pid = cursor.lastrowid

            conn.commit()

            product = self.get_product_by_id(pid)

            if product is None:
                raise RuntimeError(
                    f"Não foi possível recuperar o produto com ID {pid} após a operação."
                )

            return product

        finally:
            conn.close()
