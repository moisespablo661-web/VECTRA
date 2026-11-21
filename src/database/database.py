"""
Gerenciador do Banco de Dados SQLite do VECTRA.
Fornece conexões com integridade referencial ativa (PRAGMA foreign_keys = ON),
inicialização de tabelas e injeção de dados demonstrativos consistentes.
Segurança: Hashing de senhas com bcrypt / Argon2id (nunca texto puro ou SHA-256 simples).
"""
import hashlib
import hmac
import os
import sqlite3
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_DB_PATH = str(BASE_DIR / "vectra.db")
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def hash_password(password: str) -> str:
    """
    Gera hash seguro usando bcrypt (ou Argon2id / scrypt).
    NUNCA armazena em texto puro ou SHA-256 simples.
    """
    if not password:
        raise ValueError("A senha não pode ser vazia.")

    # 1. Tentativa de bcrypt (prioridade padrão da indústria)
    try:
        import bcrypt
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")
    except ImportError:
        pass

    # 2. Tentativa de Argon2id
    try:
        from argon2 import PasswordHasher
        return PasswordHasher().hash(password)
    except ImportError:
        pass

    # 3. KDF de alta segurança do Python stdlib (scrypt, memory-hard)
    salt = os.urandom(16)
    kdf = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return f"$scrypt$16384$8$1${salt.hex()}${kdf.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Verifica se a senha em texto puro confere com o hash armazenado (bcrypt, argon2id ou scrypt)."""
    if not password or not hashed:
        return False

    # bcrypt hash format ($2b$, $2a$, $2y$)
    if hashed.startswith("$2b$") or hashed.startswith("$2a$") or hashed.startswith("$2y$"):
        try:
            import bcrypt
            return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
        except ImportError:
            pass

    # Argon2id hash format ($argon2)
    if hashed.startswith("$argon2"):
        try:
            from argon2 import PasswordHasher
            PasswordHasher().verify(hashed, password)
            return True
        except Exception:
            return False

    # scrypt hash format
    if hashed.startswith("$scrypt$"):
        parts = hashed.split("$")
        if len(parts) == 7:
            salt = bytes.fromhex(parts[5])
            expected = bytes.fromhex(parts[6])
            calc = hashlib.scrypt(
                password.encode("utf-8"),
                salt=salt,
                n=int(parts[2]),
                r=int(parts[3]),
                p=int(parts[4]),
            )
            return hmac.compare_digest(calc, expected)

    return False


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """
    Retorna uma conexão com o SQLite com:
    - row_factory = sqlite3.Row para acesso por nome de coluna
    - PRAGMA foreign_keys = ON para garantir integridade referencial
    """
    path = db_path if db_path is not None else DEFAULT_DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    """Cria o esquema do banco se não existir e popula com dados demonstrativos."""
    conn = get_connection(db_path)
    try:
        if SCHEMA_PATH.exists():
            with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
                schema_sql = f.read()
        else:
            raise FileNotFoundError(f"Arquivo schema.sql não encontrado em: {SCHEMA_PATH}")

        # Executa o schema
        conn.executescript(schema_sql)
        conn.commit()

        # Popula se estiver vazio e confirma transação do inicializador
        seed_demo_data(conn)
        conn.commit()
    finally:
        conn.close()


def seed_demo_data(conn: sqlite3.Connection) -> None:
    """
    Popula o banco com os dados demonstrativos oficiais dos mockups Figma.
    Gerenciamento transacional com SAVEPOINT:
    - Isola as alterações do seed sem comitar prematuramente transações ativas do chamador.
    - Em caso de falha, reverte estritamente as alterações desta rotina via ROLLBACK TO SAVEPOINT.
    """
    cursor = conn.cursor()
    cursor.execute("SAVEPOINT seed_demo_savepoint")
    try:
        # Verifica se o usuário demonstrativo já existe (por username ou email)
        cursor.execute(
            "SELECT id FROM users WHERE username = ? OR LOWER(email) = ?",
            ("saintpablo333", "saintpablo333@gmail.com"),
        )
        user_row = cursor.fetchone()

        # Credenciais demonstrativas oficiais solicitadas:
        # E-mail: Saintpablo333@gmail.com
        # Senha: Vectra777 (hash seguro bcrypt/argon2id)
        if user_row is None:
            # 1. Usuário Demonstrativo (Design Figma: Saint pablo / @saintpablo333)
            cursor.execute(
                """
                INSERT INTO users (username, email, password_hash, full_name, avatar_url)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "saintpablo333",
                    "Saintpablo333@gmail.com",
                    hash_password("Vectra777"),
                    "Saint pablo",
                    "avatar_pablo.png",
                ),
            )
            user_id = cursor.lastrowid

            # 2. Carteira com 800 GC (Design Figma: saldo inicial demonstrativo)
            cursor.execute(
                """
                INSERT INTO wallets (user_id, balance_gc)
                VALUES (?, ?)
                """,
                (user_id, 800),
            )

            # Transação inicial de crédito de boas-vindas / saldo demonstrativo
            cursor.execute(
                """
                INSERT INTO wallet_transactions (user_id, type, amount_gc, balance_after, description)
                VALUES (?, 'CREDIT', 800, 800, 'Saldo demonstrativo inicial')
                """,
                (user_id,),
            )
        else:
            # Preserva integralmente o usuário demonstrativo já existente.
            # Não altera e-mail, senha ou hash a cada inicialização.
            user_id = user_row["id"]

            # RSK-09: Verificação e Recuperação Segura da Carteira Demonstrativa
            cursor.execute("SELECT id, balance_gc FROM wallets WHERE user_id = ?", (user_id,))
            wallet_row = cursor.fetchone()

            if wallet_row is None:
                # A carteira está ausente: inspeciona histórico contábil auditado
                cursor.execute(
                    """
                    SELECT id, type, amount_gc, balance_after
                    FROM wallet_transactions
                    WHERE user_id = ?
                    ORDER BY id ASC
                    """,
                    (user_id,),
                )
                tx_rows = cursor.fetchall()

                if not tx_rows:
                    # Caso 3: Ausência de carteira e ausência de movimentações
                    # Cria carteira com 0 GC, sem criar créditos fictícios
                    cursor.execute(
                        "INSERT INTO wallets (user_id, balance_gc) VALUES (?, 0)",
                        (user_id,),
                    )
                else:
                    # Caso 4 & 5: Validação da cadeia contábil antes de qualquer mutação
                    running_balance = 0
                    for idx, tx in enumerate(tx_rows):
                        tx_type = tx["type"]
                        amount = tx["amount_gc"]
                        balance_after = tx["balance_after"]

                        # Restrições de tipo e valor
                        if tx_type not in ("CREDIT", "DEBIT"):
                            raise ValueError(
                                f"Histórico financeiro inconsistente para o usuário ID {user_id}: "
                                f"tipo de transação desconhecido '{tx_type}'."
                            )

                        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
                            raise ValueError(
                                f"Histórico financeiro inconsistente para o usuário ID {user_id}: "
                                f"valor de transação inválido ({amount})."
                            )

                        # Primeira movimentação não pode ser débito sem crédito prévio
                        if idx == 0 and tx_type == "DEBIT":
                            raise ValueError(
                                f"Histórico financeiro inconsistente para o usuário ID {user_id}: "
                                f"primeira transação não pode ser um débito."
                            )

                        if tx_type == "CREDIT":
                            running_balance += amount
                        elif tx_type == "DEBIT":
                            running_balance -= amount

                        if running_balance < 0:
                            raise ValueError(
                                f"Histórico financeiro inconsistente para o usuário ID {user_id}: "
                                f"saldo negativo detectado na transação ID {tx['id']}."
                            )

                        if running_balance != balance_after:
                            raise ValueError(
                                f"Histórico financeiro inconsistente para o usuário ID {user_id}: "
                                f"divergência aritmética na transação ID {tx['id']}. "
                                f"Calculado: {running_balance}, Registrado: {balance_after}."
                            )

                    # Cadeia 100% íntegra: recria a carteira com o saldo auditado
                    cursor.execute(
                        "INSERT INTO wallets (user_id, balance_gc) VALUES (?, ?)",
                        (user_id, running_balance),
                    )

        # Verifica produtos cadastrados
        cursor.execute("SELECT COUNT(*) AS total FROM products")
        if cursor.fetchone()["total"] == 0:
            demo_products = [
                (
                    "Vandal Prime",
                    "Valorant",
                    "Skins",
                    "A skin lendária com finalizador especial e efeitos de recarga de plasma.",
                    1775,
                    "vandal_prime.png",
                    1,  # is_popular
                    1,  # is_featured
                ),
                (
                    "MP40 Cobra",
                    "Free Fire",
                    "Skins",
                    "Arma evolutiva lendária com visual flamejante e alta taxa de disparo.",
                    1500,
                    "mp40_cobra.png",
                    1,
                    1,
                ),
                (
                    "Battle Pass Temporada 5",
                    "Gamecraft",
                    "Avatares",
                    "Passe de batalha completo com mais de 50 níveis e recompensas exclusivas.",
                    800,
                    "battle_pass.png",
                    1,
                    0,
                ),
                (
                    "Redcliff",
                    "Roblox",
                    "Avatares",
                    "Cavaleiro nobre da Ordem dos Cavaleiros de Redcliff pronto para o combate.",
                    900,
                    "redcliff.png",
                    0,
                    1,
                ),
                (
                    "Yasuo Espadachim",
                    "League of Legends",
                    "Roupas",
                    "Vestimenta lendária do imperdoável mestre do vento.",
                    1500,
                    "yasuo.png",
                    0,
                    1,
                ),
                (
                    "Vandal Reaver",
                    "Valorant",
                    "Skins",
                    "Arma mística com temática de trevas e efeitos sonoros de sino espectral.",
                    1775,
                    "vandal_reaver.png",
                    0,
                    0,
                ),
                (
                    "Midas",
                    "Fortnite",
                    "Roupas",
                    "Traje clássico do líder com toque de ouro puro e estilo espião.",
                    1500,
                    "midas.png",
                    0,
                    0,
                ),
                (
                    "Armadura Titã Mágica",
                    "Gamecraft",
                    "Roupas",
                    "Equipamento mítico forjado com obsidiana e runas de proteção elemental.",
                    1200,
                    "armadura_tita.png",
                    0,
                    0,
                ),
                (
                    "Espada Espectral Ancestral",
                    "Gamecraft",
                    "Skins",
                    "Lâmina ancestral imbuída com chamas espirituais celestiais.",
                    1850,
                    "espada_espectral.png",
                    0,
                    0,
                ),
                (
                    "Pacote 1000 GC Moedas",
                    "Gamecraft",
                    "Moedas",
                    "Pacote de recarga bônus com moedas para gastar em qualquer loja parceira.",
                    1000,
                    "moedas_gc.png",
                    0,
                    0,
                ),
            ]

            cursor.executemany(
                """
                INSERT INTO products (name, game, category, description, price_gc, image_url, is_popular, is_featured)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                demo_products,
            )

            # 3. Histórico de Compras demonstrativo (Figma Carteira: Vandal Reaver, MP40 Cobra, Midas)
            cursor.execute("SELECT id, name, game, price_gc FROM products WHERE name = 'Vandal Reaver'")
            p1 = cursor.fetchone()

            cursor.execute("SELECT id, name, game, price_gc FROM products WHERE name = 'MP40 Cobra'")
            p2 = cursor.fetchone()

            cursor.execute("SELECT id, name, game, price_gc FROM products WHERE name = 'Midas'")
            p3 = cursor.fetchone()

            demo_purchases = [
                (
                    "tx-hist-001",
                    user_id,
                    p1["id"] if p1 else 1,
                    "Vandal Reaver",
                    "Valorant",
                    1775,
                    "2026-10-16 20:20:00",
                ),
                (
                    "tx-hist-002",
                    user_id,
                    p2["id"] if p2 else 2,
                    "MP40 Cobra",
                    "Free Fire",
                    500,
                    "2026-10-16 20:20:00",
                ),
                (
                    "tx-hist-003",
                    user_id,
                    p3["id"] if p3 else 3,
                    "Midas",
                    "Fortnite",
                    1500,
                    "2026-10-16 20:20:00",
                ),
            ]

            cursor.executemany(
                """
                INSERT INTO purchases (transaction_id, user_id, product_id, product_name, game, price_gc, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                demo_purchases,
            )

        cursor.execute("RELEASE SAVEPOINT seed_demo_savepoint")

    except BaseException:
        try:
            cursor.execute("ROLLBACK TO SAVEPOINT seed_demo_savepoint")
            cursor.execute("RELEASE SAVEPOINT seed_demo_savepoint")

        except sqlite3.Error as rollback_error:
            raise RuntimeError(
                "Falha ao reverter as altera??es do seed_demo_data."
            ) from rollback_error

        raise
