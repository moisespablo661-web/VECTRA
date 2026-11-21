"""
Modelos de dados (entidades) do sistema VECTRA.
Representam as tabelas e objetos de domínio com tipagem estrita.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    id: int
    username: str
    email: str
    password_hash: str
    full_name: str
    avatar_url: str = ""
    created_at: str = ""


@dataclass
class Product:
    id: int
    name: str
    game: str
    category: str
    description: str
    price_gc: int
    image_url: str = ""
    is_popular: bool = False
    is_featured: bool = False
    created_at: str = ""


@dataclass
class Wallet:
    id: int
    user_id: int
    balance_gc: int
    updated_at: str = ""


@dataclass
class WalletTransaction:
    id: int
    user_id: int
    transaction_type: str  # 'CREDIT' ou 'DEBIT'
    amount_gc: int
    balance_after: int
    description: str
    created_at: str = ""


@dataclass
class Purchase:
    id: int
    transaction_id: str
    user_id: int
    product_id: int
    product_name: str
    game: str
    price_gc: int
    created_at: str = ""
