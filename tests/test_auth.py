
"""
Testes de Autenticação e Segurança de Credenciais (AuthService)
Valida login por e-mail e username, rejeição de credenciais antigas e proteção de senhas.
"""

from src.services.auth_service import AuthService


def test_auth_success_with_demo_credentials(auth_service):
    """Valida login utilizando o e-mail oficial e a senha correta."""
    user = auth_service.authenticate(
        "Saintpablo333@gmail.com",
        "Vectra777",
    )

    assert user is not None
    assert user.username == "saintpablo333"
    assert user.email.lower() == "saintpablo333@gmail.com"


def test_auth_success_with_demo_username(auth_service):
    """Valida login utilizando o username e a senha correta."""
    user = auth_service.authenticate(
        "saintpablo333",
        "Vectra777",
    )

    assert user is not None
    assert user.username == "saintpablo333"
    assert user.email.lower() == "saintpablo333@gmail.com"


def test_auth_failure_with_wrong_password(auth_service):
    """Valida rejeição de senha incorreta para usuário existente."""
    user = auth_service.authenticate(
        "Saintpablo333@gmail.com",
        "senha_errada",
    )

    assert user is None


def test_auth_failure_with_nonexistent_user(auth_service):
    """Valida rejeição quando o identificador não existe no banco."""
    user = auth_service.authenticate(
        "usuario_fantasma@gmail.com",
        "Vectra777",
    )

    assert user is None


def test_auth_failure_with_old_credentials(auth_service):
    """Valida rejeição da senha antiga pelo username."""
    user = auth_service.authenticate(
        "saintpablo333",
        "vectra123",
    )

    assert user is None


def test_auth_failure_with_old_password_via_email(auth_service):
    """Valida rejeição da senha antiga pelo e-mail oficial."""
    user = auth_service.authenticate(
        "Saintpablo333@gmail.com",
        "vectra123",
    )

    assert user is None


def test_auth_failure_with_empty_credentials(auth_service):
    """Valida rejeição de campos vazios."""
    assert auth_service.authenticate("", "Vectra777") is None
    assert auth_service.authenticate(
        "Saintpablo333@gmail.com",
        "",
    ) is None
