
import os
import flet as ft
import flet_video as ftv

from src.database.database import init_db, reset_demo_state
from src.services.auth_service import AuthService
from src.services.catalog_service import CatalogService
from src.services.wallet_service import WalletService
from src.services.purchase_service import PurchaseService

from src.screens.welcome_screen import WelcomeScreen
from src.screens.login_screen import LoginScreen
from src.screens.register_screen import RegisterScreen
from src.screens.main_app_screen import MainAppScreen


def main(page: ft.Page):
    init_db()
    reset_demo_state()

    page.title = "Vectra - Sua Loja de Games"
    page.bgcolor = "#000000"
    page.padding = 0

    page.fonts = {
        "MontserratSemiBold": "fonts/montserrat/Montserrat-SemiBold.ttf",
        "MontserratBold": "fonts/montserrat/Montserrat-Bold.ttf",
        "PressStart2P": "fonts/press-start-2p/PressStart2P-Regular.ttf",
    }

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
                on_create_account=lambda: navigate_to("register"),
            )

        elif screen_name == "register":
            view_content = RegisterScreen(
                page=page,
                on_back=lambda: navigate_to("login"),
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

    def show_intro():
        page.controls.clear()

        intro_state = {
            "duration_ms": 0,
            "position_ms": 0,
            "navigated": False
        }

        def finish_intro_if_ready():
            duration = intro_state["duration_ms"]
            position = intro_state["position_ms"]

            if (
                duration > 0
                and position >= duration - 100
                and not intro_state["navigated"]
            ):
                intro_state["navigated"] = True
                print("VECTRA: INTRO CONCLUIDA")
                navigate_to("welcome")

        def handle_position_change(e):
            intro_state["position_ms"] = e.data.in_milliseconds
            print("VECTRA POSICAO:", intro_state["position_ms"])
            finish_intro_if_ready()

        def handle_duration_change(e):
            intro_state["duration_ms"] = e.data.in_milliseconds
            print("VECTRA DURACAO:", intro_state["duration_ms"])
            finish_intro_if_ready()
        def handle_video_load(e):
            print("VECTRA VIDEO: CARREGADO")

        def handle_video_error(e):
            print("VECTRA VIDEO: ERRO:", e.data)

        video = ftv.Video(
            playlist=[
                ftv.VideoMedia(
                    resource="Vectra video/VECTRA_logo_studio_intro_e2251e06.mp4"
                )
            ],
            autoplay=True,
            controls=None,
            fit=ft.BoxFit.CONTAIN,
            fill_color="#000000",
            on_position_change=handle_position_change,
            on_duration_change=handle_duration_change,
            on_load=handle_video_load,
            on_error=handle_video_error,
            expand=True,
        )

        page.add(
            ft.Container(
                content=video,
                bgcolor="#000000",
                expand=True,
                alignment=ft.Alignment(0, 0),
            )
        )
        page.update()

    show_intro()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")





















