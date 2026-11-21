
import os
import flet as ft

from src.database.database import init_db
from src.services.auth_service import AuthService
from src.services.catalog_service import CatalogService
from src.services.wallet_service import WalletService
from src.services.purchase_service import PurchaseService

from src.screens.welcome_screen import WelcomeScreen
from src.screens.login_screen import LoginScreen
from src.screens.main_app_screen import MainAppScreen


def main(page: ft.Page):
    init_db()

    page.title = "Vectra - Sua Loja de Games"
    page.bgcolor = "#050505"
    page.padding = 0

    auth_service = AuthService()
    catalog_service = CatalogService()
    wallet_service = WalletService()

    purchase_service = PurchaseService(
        catalog_service=catalog_service,
        wallet_service=wallet_service,
    )

    def navigate_to(screen_name: str, user=None):
        page.controls.clear()

        if screen_name == "welcome":
            view_content = WelcomeScreen(
                page=page,
                on_get_started=lambda: navigate_to("login"),
            )

        elif screen_name == "login":
            view_content = LoginScreen(
                page=page,
                auth_service=auth_service,
                on_login_success=lambda u: navigate_to("app", user=u),
                on_back=lambda: navigate_to("welcome"),
            )

        elif screen_name == "app" and user is not None:
            view_content = MainAppScreen(
                page=page,
                user=user,
                catalog_service=catalog_service,
                wallet_service=wallet_service,
                purchase_service=purchase_service,
                on_logout=lambda: navigate_to("welcome"),
            )

        else:
            view_content = WelcomeScreen(
                page=page,
                on_get_started=lambda: navigate_to("login"),
            )

        page.controls.append(view_content)
        page.update()

    navigate_to("welcome")


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
