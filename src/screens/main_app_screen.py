"""
Tela Principal da AplicaÃ§Ã£o (MainAppScreen)
Integra as trÃªs telas oficiais dos mockups Figma:
1. Feed / Inicio (node-id=8-11)
2. Loja (node-id=250-57)
3. Carteira (node-id=185-23)
Totalmente compativel com Flet 1.1.2.
"""
from typing import Callable, Optional
from datetime import datetime
import asyncio
import flet as ft
import io
from PIL import Image, ImageDraw
from src.models.models import User, Product
from src.services.catalog_service import CatalogService
from src.services.wallet_service import WalletService, InsufficientFundsError
from src.services.purchase_service import PurchaseService


# Helpers universais de espaÃ§amento compatÃ­veis com Flet 1.1.2
def pad_sym(horizontal: float = 0, vertical: float = 0) -> ft.Padding:
    """Retorna espaÃ§amento simÃ©trico compatÃ­vel com Flet 1.1.2."""
    return ft.Padding(
        left=horizontal,
        right=horizontal,
        top=vertical,
        bottom=vertical,
    )

def mar_sym(horizontal: float = 0, vertical: float = 0) -> ft.Margin:
    """Retorna margin simÃ©trica compatÃ­vel com todas as versÃµes do Flet."""
    if hasattr(ft, "Margin") and hasattr(ft.Margin, "symmetric"):
        try:
            return ft.Margin.symmetric(horizontal=horizontal, vertical=vertical)
        except Exception:
            pass
    return ft.Margin(horizontal, vertical, horizontal, vertical)


def create_dropdown_option(text: str):
    """Cria opÃ§Ã£o de Dropdown compatÃ­vel com Flet 1.1.2 (DropdownOption ou dropdown.Option)."""
    if hasattr(ft, "DropdownOption"):
        return ft.DropdownOption(key=text, text=text)
    elif hasattr(ft, "dropdown") and hasattr(ft.dropdown, "Option"):
        return ft.dropdown.Option(text)
    return ft.dropdown.Option(text)



def create_category_icon(category: str) -> bytes:
    """Gera ilustra??es pixel art detalhadas em mem?ria."""
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    dark = "#11121A"

    def polygon(points, fill, outline=dark, width=2):
        draw.polygon(points, fill=fill)
        if outline:
            draw.line(points + [points[0]], fill=outline, width=width, joint="curve")

    if category == "Skins":
        # Duas l?minas douradas cruzadas.
        polygon(
            [(7, 7), (13, 8), (57, 50), (51, 57)],
            "#F5A900",
        )
        polygon(
            [(57, 7), (51, 8), (7, 50), (13, 57)],
            "#FFC21C",
        )

        # Reflexos nas l?minas.
        draw.line([(10, 9), (51, 49)], fill="#FFF18A", width=3)
        draw.line([(54, 9), (13, 49)], fill="#FFF18A", width=3)
        draw.line([(17, 18), (43, 43)], fill="#FFDA48", width=2)
        draw.line([(47, 18), (21, 43)], fill="#FFDA48", width=2)

        # Guardas das espadas.
        polygon([(19, 37), (25, 32), (34, 41), (29, 47)], "#F6B51D")
        polygon([(45, 37), (39, 32), (30, 41), (35, 47)], "#F6B51D")

        # Cabos e pomos.
        draw.line([(8, 48), (17, 57)], fill=dark, width=8)
        draw.line([(8, 48), (17, 57)], fill="#A85C16", width=5)
        draw.line([(56, 48), (47, 57)], fill=dark, width=8)
        draw.line([(56, 48), (47, 57)], fill="#A85C16", width=5)
        draw.rectangle((4, 44, 11, 51), fill="#F7A51B", outline=dark, width=2)
        draw.rectangle((53, 44, 60, 51), fill="#F7A51B", outline=dark, width=2)

    elif category == "Avatares":
        # Cabelo espetado, com volume e sombras.
        polygon([(10, 23), (7, 14), (17, 17), (18, 6),
                 (27, 14), (34, 4), (39, 15), (50, 9),
                 (48, 20), (56, 19), (53, 34), (11, 36)], "#28232D")
        polygon([(12, 20), (17, 10), (25, 18), (34, 8),
                 (39, 18), (49, 13), (46, 25), (16, 29)], "#51414A",
                outline="#17131D")
        draw.line([(19, 17), (25, 21), (31, 13)], fill="#88717A", width=2)
        draw.line([(37, 17), (43, 21), (49, 17)], fill="#75616C", width=2)

        # Rosto.
        polygon([(15, 23), (49, 23), (47, 43), (39, 51),
                 (25, 51), (17, 43)], "#F0C29D")
        draw.rectangle((13, 27, 17, 39), fill="#D99B78")
        draw.rectangle((47, 27, 51, 39), fill="#D99B78")

        # Faixa vermelha.
        polygon([(13, 23), (49, 23), (48, 30), (15, 30)], "#D51E2B")
        draw.line([(18, 25), (44, 25)], fill="#FF5961", width=2)

        # Olhos, sobrancelhas e boca.
        draw.rectangle((22, 34, 26, 39), fill="#171923")
        draw.rectangle((38, 34, 42, 39), fill="#171923")
        draw.rectangle((21, 32, 27, 33), fill="#30232B")
        draw.rectangle((37, 32, 43, 33), fill="#30232B")
        draw.rectangle((29, 42, 35, 44), fill="#B65D59")
        draw.rectangle((29, 47, 35, 48), fill="#8D4544")

        # Pesco?o e roupa.
        draw.rectangle((27, 49, 37, 55), fill="#C88D6C")
        polygon([(10, 63), (13, 53), (25, 49), (32, 57),
                 (40, 49), (52, 54), (56, 63)], "#C91D2B")
        polygon([(23, 52), (32, 59), (41, 52), (37, 63),
                 (27, 63)], "#29232B")
        draw.line([(15, 56), (24, 53)], fill="#FF5157", width=3)
        draw.line([(49, 56), (40, 53)], fill="#FF5157", width=3)

    elif category == "Itens":
        # Faces do cubo isom?trico.
        polygon([(32, 4), (59, 17), (32, 31), (5, 17)], "#8B35D8")
        polygon([(5, 17), (32, 31), (32, 60), (5, 45)], "#39315D")
        polygon([(32, 31), (59, 17), (59, 45), (32, 60)], "#5421A0")

        # Superf?cie superior e reflexos.
        polygon([(32, 9), (49, 18), (32, 27), (15, 18)], "#54317E",
                outline="#D28AFF")
        polygon([(32, 12), (43, 18), (32, 23), (21, 18)], "#302344",
                outline="#A45AE8", width=1)
        draw.line([(9, 19), (9, 43), (31, 56)], fill="#8E6CE2", width=2)
        draw.line([(55, 19), (55, 43), (34, 57)], fill="#B36AFF", width=2)
        draw.line([(32, 5), (32, 28)], fill="#E7B7FF", width=2)

        # Painel frontal esquerdo.
        polygon([(12, 25), (27, 33), (27, 49), (12, 41)],
                "#25283F", outline="#17131F")
        draw.line([(16, 29), (23, 33)], fill="#9D49F1", width=3)
        draw.rectangle((17, 36, 23, 39), fill="#A84AFF")

        # Painel frontal direito.
        polygon([(37, 33), (53, 25), (53, 41), (37, 49)],
                "#30204C", outline="#17131F")
        draw.line([(41, 36), (49, 32)], fill="#D45CFF", width=3)
        draw.rectangle((42, 40, 49, 43), fill="#9D36E8")

        # Brilhos nas arestas.
        draw.line([(32, 5), (38, 8)], fill="#F0C5FF", width=3)
        draw.line([(51, 17), (57, 19)], fill="#DFA1FF", width=3)
        draw.line([(32, 56), (32, 59)], fill="#B48AFF", width=2)

    else:
        raise ValueError(f"Categoria desconhecida: {category}")

    # Amplia??o sem suaviza??o para preservar os pixels.
    image = image.resize((128, 128), Image.Resampling.NEAREST)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()



def MainAppScreen(
    page: ft.Page,
    user: User,
    catalog_service: CatalogService,
    wallet_service: WalletService,
    purchase_service: PurchaseService,
    on_logout: Optional[Callable] = None,
) -> ft.Container:
    """Componente raiz da loja com navegaÃ§Ã£o inferior entre InÃ­cio, Loja e Carteira."""
    page.fonts.update({"PressStart2P": "fonts/press-start-2p/PressStart2P-Regular.ttf"})
    current_tab = "home"  # 'home', 'store', 'wallet'
    search_query = ""
    selected_category = "Todos"
    store_filters_visible = False

    # Carrinho tempor?rio da sess?o: product_id -> produto e quantidade.
    cart_items = {}
    cart_count_text = ft.Text(
        "0",
        color="#0B0F19",
        size=11,
        weight=ft.FontWeight.BOLD,
    )

    # Container de conteÃºdo dinÃ¢mico
    content_area = ft.Column(
        expand=True,
        spacing=0,
        scroll=ft.ScrollMode.AUTO,
    )
    header_area = ft.Container()


    # ==========================================
    # CARROSSEL PROMOCIONAL DO FEED
    # ==========================================

    feed_slides = [
        {
            'image': 'Carrosel 1/WhatsApp Image 2026-11-06 at 19.21.56.jpeg',
            'title': 'CALL OF DUTY MOBILE',
            'description': 'Operadores, skins, equipamento e base para combate!',
        },
        {
            'image': 'Carrosel 1/WhatsApp Image 2026-11-06 at 19.21.57.jpeg',
            'title': 'FORTNITE',
            'description': 'Skins, roupas e acessÃ³rios para personalizar seu estilo de jogo.',
        },
        {
            'image': 'Carrosel 1/Agentes Sob a Lua Neon.png',
            'title': 'VALORANT',
            'description': 'Agentes, habilidades especiais e armas para garantir a vitÃ³ria.',
        },
        {
            'image': 'Carrosel 1/6a6bc9bb-b0b7-462a-b0e2-0a24a0039888.png',
            'title': 'MINECRAFT',
            'description': 'Blocos, ferramentas e itens para suas aventuras.',
        },
    ]

    feed_slide_idx = [0]

    feed_image_control = ft.Image(
        src=feed_slides[0]["image"],
        expand=True,
        height=200,
        fit=ft.BoxFit.COVER,
    )

    feed_title = ft.Text(
        value=feed_slides[0]["title"],
        font_family="PressStart2P",
        size=9,
        color="#FFFFFF",
        weight=ft.FontWeight.BOLD,
    )

    feed_description = ft.Text(
        value=feed_slides[0]["description"],
        font_family="PressStart2P",
        size=7,
        color="#B0B0B0",
    )

    feed_button_control = ft.Container(
        width=240,
        height=46,
        alignment=ft.Alignment(0, 0),
        image=ft.DecorationImage(
            src='Botão/botao_pixelado.png',
            fit=ft.BoxFit.FILL,
        ),
        content=ft.Text(
            "VER CATÁLOGO",
            font_family="PressStart2P",
            size=16,
            color="#1B1B1B",
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
            no_wrap=True,
        ),
    )
    feed_overlay = ft.Container(
        expand=True,
        height=200,
        padding=12,
        bgcolor="#99000000",
        alignment=ft.Alignment(-1, 1),
        content=ft.Column(
            controls=[
                ft.Container(content=feed_title),
                ft.Container(height=20),
                ft.Container(content=feed_description),
                ft.Container(height=20),
                ft.Container(
                    content=feed_button_control,
                    alignment=ft.Alignment(-1, 0),
                ),
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            alignment=ft.MainAxisAlignment.END,
        ),
    )

    feed_dots = [
        ft.Container(
            width=9,
            height=9,
            border_radius=50,
            bgcolor="#FFD43B" if i == 0 else "#888888",
        )
        for i in range(len(feed_slides))
    ]

    feed_dots_row = ft.Row(
        controls=feed_dots,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=8,
    )

    feed_banner_frame = ft.Container(
        expand=True,
        height=200,
        border_radius=12,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        content=ft.Stack(
            controls=[
                feed_image_control,
                ft.Container(
                    content=feed_dots_row,
                    alignment=ft.Alignment(0, 1),
                    padding=pad_sym(vertical=12),
                    expand=True,
                ),
                feed_overlay,
            ],
            fit=ft.StackFit.EXPAND,
            expand=True,
            height=200,
        ),
    )

    feed_banner_card = ft.Container(
        margin=mar_sym(horizontal=16, vertical=4),
        content=feed_banner_frame,
    )

    def update_feed_slide():
        idx = feed_slide_idx[0]
        slide = feed_slides[idx]

        feed_image_control.src = slide["image"]
        feed_title.value = slide["title"]
        feed_description.value = slide["description"]

        for i, dot in enumerate(feed_dots):
            dot.bgcolor = "#FFD43B" if i == idx else "#888888"

        page.update()

    async def rotate_feed_carousel():
        while True:
            await asyncio.sleep(5)
            feed_slide_idx[0] = (
                feed_slide_idx[0] + 1
            ) % len(feed_slides)
            update_feed_slide()

    page.run_task(rotate_feed_carousel)

    # Banner da Loja (Roblox - Figma Loja)
    store_banner_data = [
        {"title": "Roblox", "sub": "Avatares e itens digitais para personalizar sua experiÃªncia!"},
        {"title": "League of Legends", "sub": "Mantos de campeÃµes e skins Ã©picas!"},
        {"title": "Free Fire EvoluÃ§Ã£o", "sub": "Armas lendÃ¡rias com poder mÃ¡ximo!"},
    ]
    store_slide_idx = [0]

    def show_alert(message: str, is_error: bool = False):
        snack = ft.SnackBar(
            content=ft.Text(message, color="#0B0F19" if not is_error else "#FFFFFF"),
            bgcolor="#FFD600" if not is_error else "#EF4444",
        )
        if hasattr(page, "open"):
            page.open(snack)
        else:
            page.snack_bar = snack
            snack.open = True
            page.update()

    def handle_buy_product(product: Product):
        """Executa a compra via PurchaseService com diÃ¡logo de confirmaÃ§Ã£o."""
        def confirm_purchase(e):
            if hasattr(page, "close"):
                page.close(dialog)
            else:
                dialog.open = False
                page.update()

            try:
                purchase_service.process_purchase(user_id=user.id, product_id=product.id)
                show_alert(f"Compra confirmada! {product.name} adicionado ao seu inventÃ¡rio.")
                render_current_view()
            except InsufficientFundsError:
                show_alert("Saldo insuficiente em GC! Acesse sua carteira para recarregar.", is_error=True)
            except Exception as err:
                show_alert(f"Erro na transaÃ§Ã£o: {err}", is_error=True)

        def cancel_purchase(e):
            if hasattr(page, "close"):
                page.close(dialog)
            else:
                dialog.open = False
                page.update()

        dialog = ft.AlertDialog(
            title=ft.Text("Confirmar Compra", weight=ft.FontWeight.BOLD, color="#FFFFFF"),
            content=ft.Column(
                [
                    ft.Text(f"Deseja adquirir {product.name}?", size=15, color="#D1D5DB"),
                    ft.Text(f"Jogo: {product.game}", size=13, color="#9CA3AF"),
                    ft.Container(height=10),
                    ft.Row(
                        [
                            ft.Text("PreÃ§o:", size=14, color="#9CA3AF"),
                            ft.Text(f"{product.price_gc:,} GC", size=18, weight=ft.FontWeight.BOLD, color="#FFD600"),
                        ]
                    ),
                ],
                tight=True,
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=cancel_purchase),
                ft.FilledButton(
                    "Confirmar Compra",
                    bgcolor="#FFD600",
                    color="#0B0F19",
                    on_click=confirm_purchase,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor="#161922",
        )

        if hasattr(page, "open"):
            page.open(dialog)
        else:
            page.dialog = dialog
            dialog.open = True
            page.update()

    def handle_add_demo_funds(amount: int):
        """Adiciona moedas GC demonstrativas."""
        try:
            new_bal = wallet_service.add_funds(user.id, amount, "Recarga demonstrativa rÃ¡pida")
            show_alert(f"+{amount} GC adicionados com sucesso! Saldo atual: {new_bal:,} GC.")
            render_current_view()
        except Exception as err:
            show_alert(f"Erro na recarga: {err}", is_error=True)

    # CabeÃ§alho VECTRA com foto de perfil
    def build_header(title_override: Optional[str] = None) -> ft.Container:
        return ft.Container(
            content=ft.Row(
                [
                    ft.Image(
                        src="Tipografia/image.png",
                        width=150,
                        height=50,
                        fit=ft.BoxFit.CONTAIN,
                    ),
                    ft.Container(width=100),
                    ft.Container(
                        content=ft.Image(
                            src="Mais populares/download.png",
                            width=40,
                            height=40,
                            fit=ft.BoxFit.COVER,
                        ),
                        width=40,
                        height=40,
                        border_radius=20,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=pad_sym(horizontal=16, vertical=12),
            bgcolor="#000000",
        )
    # CabeÃ§alho exclusivo da tela InÃ­cio
    def build_home_header(search_field: ft.Control) -> ft.Container:
        return ft.Container(
            content=ft.Container(
                width=1100,
                content=ft.Row(
                    [
                        ft.Image(
                            src="Tipografia/image.png",
                            width=150,
                            height=50,
                            fit=ft.BoxFit.CONTAIN,
                        ),
                        ft.Container(width=10),
                        ft.Container(
                            content=search_field,
                            expand=True,
                        ),
                    ],
                    spacing=0,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=pad_sym(horizontal=16, vertical=12),
            ),
            alignment=ft.Alignment(0, 0),
            bgcolor="#0B1428",
            expand=True,
        )
    # View 1: InÃ­cio / Feed (Design Figma 8-11)
    def build_home_view() -> ft.Control:

        def on_home_search_change(e):
            nonlocal search_query
            search_query = e.control.value or ""
            update_home_search_results(search_query)
            page.update()

        def on_home_search_submit(e):
            update_home_search_results(search_query)
            page.update()

        search_field = ft.TextField(
            hint_text="Buscar jogos e itens...",
            value=search_query,
            bgcolor="#161922",
            border=ft.InputBorder.NONE,
            cursor_color="#FFD600",
            color="#FFFFFF",
            prefix_icon=ft.Icons.SEARCH,
            height=44,
            text_size=13,
            on_change=on_home_search_change,
            on_submit=on_home_search_submit,
        )

        # Área independente dos resultados para preservar o foco da pesquisa.
        search_results = ft.Column(spacing=4, visible=False)

        def open_home_product_details(product):
            if product.image_url:
                detail_image = ft.Image(
                    src=product.image_url,
                    width=320,
                    height=210,
                    fit=ft.BoxFit.CONTAIN,
                )
            else:
                detail_image = ft.Container(
                    content=ft.Icon(
                        ft.Icons.IMAGE_NOT_SUPPORTED,
                        color="#7D8BA5",
                        size=48,
                    ),
                    width=320,
                    height=210,
                    bgcolor="#1B2435",
                    alignment=ft.Alignment(0, 0),
                    border_radius=10,
                )

            formatted_price = f"{product.price_gc:,}".replace(",", ".")

            def back_to_home_view(e=None):
                nav_bar.visible = True
                render_current_view()

            details_view = ft.Container(
                expand=True,
                bgcolor="#0B0F19",
                padding=24,
                content=ft.Column(
                    [
                        ft.TextButton(
                            "← Voltar",
                            on_click=back_to_home_view,
                        ),
                        detail_image,
                        ft.Text(
                            product.name,
                            font_family="MontserratBold",
                            color="#FFFFFF",
                            size=24,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Text(
                            f"{product.game} • {product.category}",
                            color="#9AA8C0",
                            size=13,
                        ),
                        ft.Text(
                            f"{formatted_price} GC",
                            color="#FFD600",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Text(
                            product.description or "Descrição não disponível.",
                            color="#FFFFFF",
                            size=14,
                        ),
                        ft.Row(
                            [
                                ft.FilledButton(
                                    "Adicionar ao carrinho",
                                    bgcolor="#1F2937",
                                    color="#FFFFFF",
                                    style=ft.ButtonStyle(
                                        text_style=ft.TextStyle(
                                            font_family="MontserratBold",
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                    ),
                                    on_click=lambda e, selected=product: add_to_cart(selected),
                                ),
                                ft.FilledButton(
                                    "Comprar agora",
                                    bgcolor="#FFD600",
                                    color="#0B0F19",
                                    on_click=lambda e, selected=product: handle_buy_product(selected),
                                ),
                            ],
                            spacing=12,
                        ),
                    ],
                    spacing=16,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.START,
                ),
            )

            header_area.content = None
            nav_bar.visible = False
            content_area.controls.clear()
            content_area.controls.append(details_view)
            page.update()

        def update_home_search_results(query: str):
            search_results.controls.clear()
            search_results.visible = bool(query.strip())

            if not query.strip():
                return

            products = catalog_service.list_products(search_query=query)

            if not products:
                search_results.controls.append(
                    ft.Container(
                        content=ft.Text(
                            "Nenhum produto encontrado.",
                            size=13,
                            color="#9CA3AF",
                        ),
                        padding=16,
                    )
                )
                return

            for product in products:
                result_image = (
                    ft.Image(
                        src=product.image_url,
                        width=220,
                        height=130,
                        fit=ft.BoxFit.CONTAIN,
                    )
                    if product.image_url
                    else ft.Container(
                        content=ft.Icon(
                            ft.Icons.IMAGE_NOT_SUPPORTED,
                            color="#7D8BA5",
                            size=32,
                        ),
                        width=220,
                        height=130,
                        bgcolor="#1B2435",
                        alignment=ft.Alignment(0, 0),
                        border_radius=8,
                    )
                )

                search_results.controls.append(
                    ft.Container(
                        content=ft.Column(
                            [
                                result_image,
                                ft.Text(
                                    product.name,
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color="#FFFFFF",
                                ),
                                ft.Text(
                                    product.game,
                                    size=11,
                                    color="#9CA3AF",
                                ),
                                ft.Row(
                                    [
                                        ft.Text(
                                            f"{product.price_gc:,} GC",
                                            size=13,
                                            weight=ft.FontWeight.BOLD,
                                            color="#FFD600",
                                        ),
                                        ft.FilledButton(
                                            "Adicionar ao carrinho",
                                            bgcolor="#FFD600",
                                            color="#0B0F19",
                                            height=32,
                                            style=ft.ButtonStyle(
                                                text_style=ft.TextStyle(
                                                    font_family="MontserratBold",
                                                    weight=ft.FontWeight.BOLD,
                                                ),
                                            ),
                                            on_click=lambda e, prod=product: add_to_cart(prod),
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                            ],
                            spacing=8,
                        ),
                        padding=12,
                        bgcolor="#161922",
                        border_radius=10,
                        margin=mar_sym(horizontal=16, vertical=4),
                        ink=True,
                        on_click=lambda e, selected=product: (
                            open_home_product_details(selected)
                        ),
                    )
                )

        # Vitrine de itens populares

        def open_featured_product(product_name: str):
            products = catalog_service.list_products()
            product = next(
                (item for item in products if item.name == product_name),
                None,
            )

            if product:
                open_home_product_details(product)
            else:
                show_alert(
                    f"Produto {product_name} não encontrado.",
                    is_error=True,
                )

        popular_visuals = [
            {
                "image": "Mais populares/Rifle Dourado em Pixel Art.png",
                "background": "#FFFFFF",
                "name": "Vandal Prime",
                "search": "Vandal Prime",
                "price": "1.775",
            },
            {
                "image": "Mais populares/download (2).png",
                "background": "#651B24",
                "name": "MP40 Cobra",
                "search": "MP40 Cobra",
                "price": "1.500",
            },
            {
                "image": "Mais populares/download.png",
                "background": "#183B68",
                "name": "Battle Pass",
                "search": "Battle Pass Temporada 5",
                "price": "800",
            },
        ]

        # Moeda dourada em pixel art, inspirada no Figma
        coin_pattern = [
            "0001111111000",
            "0012222222100",
            "0122000002210",
            "1220000000221",
            "1200000000021",
            "1200000000021",
            "1200000000021",
            "1200000000021",
            "1200000000021",
            "1220000000221",
            "0122000002210",
            "0012222222100",
            "0001111111000",
        ]

        def build_pixel_coin():
            colors = {
                "0": None,
                "1": "#A87900",
                "2": "#FFD600",
            }

            coin_rows = []

            for row in coin_pattern:
                pixels = [
                    ft.Container(
                        width=1,
                        height=1,
                        bgcolor=colors[pixel],
                    )
                    for pixel in row
                ]
                coin_rows.append(ft.Row(pixels, spacing=0))

            coin_pixels = ft.Column(coin_rows, spacing=0)

            return ft.Stack(
                controls=[
                    coin_pixels,
                    ft.Text(
                        "$",
                        size=8,
                        weight=ft.FontWeight.BOLD,
                        color="#FFF2A6",
                    ),
                ],
                width=14,
                height=14,
                alignment=ft.Alignment(0, 0),
            )

        popular_cards = []
        for item in popular_visuals:
            popular_cards.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Image(
                                    src=item["image"],
                                    width=144,
                                    height=84,
                                    fit=ft.BoxFit.CONTAIN,
                                ),
                                width=144,
                                height=84,
                                bgcolor=item["background"],
                                alignment=ft.Alignment(0, 0),
                            ),
                            ft.Text(
                                item["name"],
                                font_family="PressStart2P",
                                size=10,
                                color="#FFFFFF",
                                text_align=ft.TextAlign.CENTER,
                                no_wrap=True,
                            ),
                            ft.Row(
                                [
                                    build_pixel_coin(),
                                    ft.Text(
                                        item["price"],
                                        font_family="PressStart2P",
                                        size=11,
                                        color="#FFFFFF",
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=6,
                            ),
                        ],
                        spacing=5,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    width=144,
                    on_click=lambda e, name=item["name"]: open_featured_product(name),
                )
            )

        popular_showcase = ft.Row(
            popular_cards,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=16,
            expand=True,
        )

        # Categorias da tela inicial

        def open_home_category(category: str):
            nonlocal search_query, current_tab

            search_query = ""
            current_tab = "category"

            products = catalog_service.list_products(category=category)
            category_cards = []

            for product in products:
                if product.image_url:
                    product_image = ft.Image(
                        src=product.image_url,
                        width=220,
                        height=130,
                        fit=(
                            ft.BoxFit.CONTAIN
                            if product.name == "Midas"
                            else ft.BoxFit.COVER
                        ),
                    )
                else:
                    product_image = ft.Container(
                        content=ft.Icon(
                            ft.Icons.IMAGE_NOT_SUPPORTED,
                            color="#7D8BA5",
                            size=38,
                        ),
                        width=220,
                        height=130,
                        bgcolor="#1B2435",
                        alignment=ft.Alignment(0, 0),
                        border_radius=8,
                    )

                formatted_price = f"{product.price_gc:,}".replace(",", ".")

                def handle_category_buy(e, prod=product):
                    handle_buy_product(prod)

                def handle_category_cart(e, prod=product):
                    add_to_cart(prod)

                category_cards.append(
                    ft.Container(
                        content=ft.Stack(
                            controls=[
                                ft.Container(
                                    content=ft.Column(
                                        [
                                            product_image,
                                            ft.Text(
                                                product.name,
                                                font_family="MontserratBold",
                                                color="#FFFFFF",
                                                size=15,
                                                weight=ft.FontWeight.BOLD,
                                            ),
                                            ft.Text(
                                                f"{product.game} • {product.category}",
                                                color="#9AA8C0",
                                                size=11,
                                            ),
                                            ft.Text(
                                                product.description or "Descrição não disponível.",
                                                color="#D1D5DB",
                                                size=11,
                                                max_lines=2,
                                                overflow=ft.TextOverflow.ELLIPSIS,
                                            ),
                                            ft.Row(
                                                [
                                                    ft.Text(
                                                        f"{formatted_price} GC",
                                                        color="#FFD600",
                                                        size=14,
                                                        weight=ft.FontWeight.BOLD,
                                                    ),
                                                    ft.FilledButton(
                                                        "Comprar",
                                                        bgcolor="#FFD600",
                                                        color="#0B0F19",
                                                        style=ft.ButtonStyle(
                                                            padding=pad_sym(horizontal=12, vertical=6),
                                                        ),
                                                        on_click=handle_category_buy,
                                                    ),
                                                ],
                                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                            ),
                                        ],
                                        spacing=8,
                                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                    ),
                                ),
                                ft.Container(
                                    content=ft.IconButton(
                                        icon=ft.Icons.ADD_SHOPPING_CART,
                                        icon_color="#FFD600",
                                        icon_size=20,
                                        bgcolor="#1B2435",
                                        tooltip="Adicionar ao carrinho",
                                        on_click=handle_category_cart,
                                    ),
                                    top=4,
                                    right=4,
                                ),
                            ],
                        ),
                        width=250,
                        bgcolor="#111827",
                        padding=14,
                        border_radius=12,
                    )
                )

            category_content = (
                ft.Row(category_cards, spacing=18, wrap=True)
                if category_cards
                else ft.Text(
                    "Nenhum produto encontrado nesta categoria.",
                    color="#9AA8C0",
                    size=13,
                )
            )

            def back_to_categories(e=None):
                nonlocal current_tab
                current_tab = "home"
                nav_bar.visible = True
                update_nav_colors()
                render_current_view()

            category_view = ft.Container(
                expand=True,
                bgcolor="#0B0F19",
                padding=24,
                content=ft.Column(
                    [
                        ft.TextButton(
                            "← Voltar",
                            on_click=back_to_categories,
                        ),
                        ft.Text(
                            category,
                            font_family="MontserratBold",
                            color="#FFFFFF",
                            size=24,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Text(
                            f"{len(products)} produto(s) disponível(is)",
                            color="#9AA8C0",
                            size=12,
                        ),
                        category_content,
                    ],
                    spacing=18,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
            )

            header_area.content = None
            nav_bar.visible = False
            content_area.controls.clear()
            content_area.controls.append(category_view)
            page.update()

        category_visuals = [
            {"name": "Skins", "background": "#0B1428"},
            {"name": "Itens", "background": "#0B1428"},
            {"name": "Avatares", "background": "#0B1428"},
        ]

        category_cards = []
        for item in category_visuals:
            category_cards.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Image(
                                    src=create_category_icon(item["name"]),
                                    width=72,
                                    height=72,
                                    fit=ft.BoxFit.CONTAIN,
                                ),
                                width=144,
                                height=84,
                                bgcolor=item["background"],
                                alignment=ft.Alignment(0, 0),
                            ),
                            ft.Container(
                                content=ft.Text(
                                    item["name"],
                                    font_family="PressStart2P",
                                    size=9,
                                    color="#FFFFFF",
                                    text_align=ft.TextAlign.CENTER,
                                    no_wrap=True,
                                ),
                                width=144,
                                height=30,
                                bgcolor="#0B1428",
                                alignment=ft.Alignment(0, 0),
                            ),
                        ],
                        spacing=0,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    width=144,
                    on_click=lambda e, cat=item["name"]: open_home_category(cat),
                )
            )

        category_showcase = ft.Row(
            category_cards,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=16,
            expand=True,
        )

        update_home_search_results(search_query)

        header_area.content = ft.Column(
            [
                build_home_header(search_field),
                search_results,
            ],
            spacing=0,
        )

        return ft.Column(
            [
                ft.Container(height=20),
                feed_banner_card,

                # Categorias primeiro
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Text(
                                "Categorias",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color="#FFFFFF",
                            ),
                            ft.Row(
                                [
                                    ft.Text(
                                        "Ver todos",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color="#FFD52E",
                                    ),
                                    ft.Icon(
                                        ft.Icons.ARROW_RIGHT_ALT,
                                        size=24,
                                        color="#FFD52E",
                                    ),
                                ],
                                spacing=4,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.START,
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=pad_sym(horizontal=16, vertical=8),
                ),
                ft.Container(height=16),
                ft.Container(
                    content=category_showcase,
                    padding=pad_sym(horizontal=16),
                ),
                ft.Container(height=16),

                # Mais populares abaixo das categorias
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Text(
                                "Mais populares",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color="#FFFFFF",
                            ),
                            ft.Row(
                                [
                                    ft.Text(
                                        "Ver todos",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color="#FFD52E",
                                    ),
                                    ft.Icon(
                                        ft.Icons.ARROW_RIGHT_ALT,
                                        size=24,
                                        color="#FFD52E",
                                    ),
                                ],
                                spacing=4,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.START,
                        spacing=20,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=pad_sym(horizontal=16, vertical=8),
                ),
                popular_showcase,
                ft.Container(height=12),
                ft.Container(height=80),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    # View 2: Loja
    store_carousel_generation = [0]

    def build_store_view() -> ft.Control:
        store_generation = store_carousel_generation[0]
        def open_search_product_details(product):
            if product.image_url:
                detail_image = ft.Image(
                    src=product.image_url,
                    width=320,
                    height=210,
                    fit=ft.BoxFit.CONTAIN,
                )
            else:
                detail_image = ft.Container(
                    content=ft.Icon(
                        ft.Icons.IMAGE_NOT_SUPPORTED,
                        color="#7D8BA5",
                        size=48,
                    ),
                    width=320,
                    height=210,
                    bgcolor="#1B2435",
                    alignment=ft.Alignment(0, 0),
                    border_radius=10,
                )

            formatted_price = f"{product.price_gc:,}".replace(",", ".")

            def back_to_store_view(e=None):
                nav_bar.visible = True
                render_current_view()

            details_view = ft.Container(
                expand=True,
                bgcolor="#0B0F19",
                padding=24,
                content=ft.Column(
                    [
                        ft.TextButton(
                            "← Voltar",
                            on_click=back_to_store_view,
                        ),
                        detail_image,
                        ft.Text(
                            product.name,
                            font_family="MontserratBold",
                            color="#FFFFFF",
                            size=24,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Text(
                            f"{product.game} • {product.category}",
                            color="#9AA8C0",
                            size=13,
                        ),
                        ft.Text(
                            f"{formatted_price} GC",
                            color="#FFD600",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Text(
                            product.description or "Descrição não disponível.",
                            color="#FFFFFF",
                            size=14,
                        ),
                        ft.Row(
                            [
                                ft.FilledButton(
                                    "Adicionar ao carrinho",
                                    bgcolor="#1F2937",
                                    color="#FFFFFF",
                                    style=ft.ButtonStyle(
                                        text_style=ft.TextStyle(
                                            font_family="MontserratBold",
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                    ),
                                    on_click=lambda e, selected=product: add_to_cart(selected),
                                ),
                                ft.FilledButton(
                                    "Comprar agora",
                                    bgcolor="#FFD600",
                                    color="#0B0F19",
                                    on_click=lambda e, selected=product: handle_buy_product(selected),
                                ),
                            ],
                            spacing=12,
                        ),
                    ],
                    spacing=16,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.START,
                ),
            )

            nav_bar.visible = False
            content_area.controls.clear()
            content_area.controls.append(details_view)
            page.update()

        def update_store_search_results(refresh=True):
            query = search_query.strip()
            search_results_section.controls.clear()
            search_results_section.visible = bool(query)

            if query:
                search_results_section.controls.append(
                    ft.Text(
                        "Resultados da pesquisa",
                        color="#FFFFFF",
                        size=19,
                        weight=ft.FontWeight.BOLD,
                    )
                )

                try:
                    matching_products = catalog_service.list_products(
                        search_query=query
                    )
                except Exception:
                    matching_products = None

                if matching_products is None:
                    search_results_section.controls.append(
                        ft.Text(
                            "N?o foi poss?vel consultar o cat?logo.",
                            color="#F87171",
                            size=13,
                        )
                    )
                elif not matching_products:
                    search_results_section.controls.append(
                        ft.Text(
                            "Nenhum produto encontrado.",
                            color="#9AA8C0",
                            size=13,
                        )
                    )
                else:
                    result_cards = []

                    for product in matching_products:
                        if product.image_url:
                            result_image = ft.Image(
                                src=product.image_url,
                                width=160,
                                height=100,
                                fit=ft.BoxFit.CONTAIN,
                            )
                        else:
                            result_image = ft.Container(
                                content=ft.Icon(
                                    ft.Icons.IMAGE_NOT_SUPPORTED,
                                    color="#7D8BA5",
                                    size=32,
                                ),
                                width=160,
                                height=100,
                                bgcolor="#1B2435",
                                alignment=ft.Alignment(0, 0),
                                border_radius=8,
                            )

                        formatted_price = f"{product.price_gc:,}".replace(",", ".")

                        result_cards.append(
                            ft.Container(
                                content=ft.Column(
                                    [
                                        result_image,
                                        ft.Text(
                                            product.name,
                                            color="#FFFFFF",
                                            size=13,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                        ft.Text(
                                            f"{formatted_price} GC",
                                            color="#FFD600",
                                            size=13,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                    ],
                                    spacing=8,
                                    horizontal_alignment=ft.CrossAxisAlignment.START,
                                ),
                                width=184,
                                padding=10,
                                bgcolor="#111827",
                                border_radius=10,
                                ink=True,
                                on_click=lambda e, selected=product: (
                                    open_search_product_details(selected)
                                ),
                            )
                        )

                    search_results_section.controls.append(
                        ft.Row(result_cards, spacing=14, wrap=True)
                    )

            if refresh:
                page.update()

        def on_store_search_change(e):
            nonlocal search_query
            search_query = e.control.value or ""
            update_store_search_results()

        def on_store_search_submit(e):
            update_store_search_results()

        def toggle_store_filters(e):
            nonlocal store_filters_visible
            store_filters_visible = not store_filters_visible
            filter_panel.visible = store_filters_visible
            catalog_section.visible = (
                store_filters_visible and not bool(search_query.strip())
            )
            page.update()

        search_field = ft.TextField(
            hint_text="Buscar jogos e itens...",
            value=search_query,
            bgcolor="#161922",
            border=ft.InputBorder.NONE,
            cursor_color="#FFD600",
            color="#FFFFFF",
            prefix_icon=ft.Icons.SEARCH,
            height=44,
            text_size=13,
            on_change=on_store_search_change,
            on_submit=on_store_search_submit,
        )

        search_results_section = ft.Column(
            [],
            spacing=12,
            visible=bool(search_query.strip()),
        )

        header_area.content = ft.Container(
            content=ft.Container(
                width=1100,
                content=ft.Row(
                    [
                        ft.Image(
                            src="Tipografia/image.png",
                            width=150,
                            height=50,
                            fit=ft.BoxFit.CONTAIN,
                        ),
                        ft.Container(width=10),
                        ft.Container(content=search_field, expand=True),
                        ft.Container(
                            content=ft.Stack(
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.SHOPPING_CART,
                                        icon_color="#FFD600",
                                        icon_size=26,
                                        tooltip="Abrir carrinho",
                                        on_click=lambda e: open_cart_view(),
                                    ),
                                    ft.Container(
                                        content=cart_count_text,
                                        width=18,
                                        height=18,
                                        bgcolor="#FFD600",
                                        border_radius=20,
                                        alignment=ft.Alignment(0, 0),
                                        right=0,
                                        top=0,
                                    ),
                                ],
                                width=42,
                                height=42,
                            ),
                        ),
                    ],
                    spacing=16,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=pad_sym(horizontal=16, vertical=12),
            ),
            alignment=ft.Alignment(0, 0),
            bgcolor="#0B1428",
            expand=True,
        )

        category_options = ["Skins", "Avatares", "Itens"]

        category_filter_controls = []

        for category in category_options:
            category_filter_controls.append(
                ft.Container(
                    content=ft.Text(
                        category,
                        color="#FFFFFF",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                    ),
                    bgcolor=(
                        "#2457A6"
                        if selected_category == category
                        else "#18243A"
                    ),
                    padding=pad_sym(horizontal=14, vertical=9),
                    border_radius=20,
                    ink=True,
                    on_click=lambda e, cat=category: filter_category(cat),
                )
            )

        filter_panel = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        "Categorias",
                        font_family="MontserratBold",
                        color="#FFFFFF",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Row(
                        category_filter_controls,
                        spacing=8,
                        wrap=True,
                    ),
                ],
                spacing=12,
            ),
            bgcolor="#0B1428",
            padding=pad_sym(horizontal=16, vertical=14),
            border_radius=8,
            visible=store_filters_visible,
        )

        filter_button = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.TUNE, color="#FFFFFF", size=20),
                    ft.Text(
                        "Filtros",
                        color="#FFFFFF",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        font_family="MontserratBold",
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=pad_sym(horizontal=16, vertical=10),
            on_click=toggle_store_filters,
            ink=True,
        )

        store_slides = [
            {
                "image": "Carrosel 2/Paisagem Neon Pixelada de Roblox.png",
                "title": "ROBLOX",
                "description": "Avatares, roupas e acessorios para personalizar seu personagem!",
            },
            {
                "image": "Carrosel 1/WhatsApp Image 2026-11-06 at 19.21.56.jpeg",
                "title": "CALL OF DUTY MOBILE",
                "description": "Operadores, skins, equipamento e base para combate!",
            },
            {
                "image": "Carrosel 1/Agentes Sob a Lua Neon.png",
                "title": "VALORANT",
                "description": "Agentes, habilidades especiais e armas para garantir a sua vitÃ³ria.",
            },
            {
                "image": "Carrosel 1/WhatsApp Image 2026-11-06 at 19.21.57.jpeg",
                "title": "FORTNITE",
                "description": "Skins, roupas e acess?rios para personalizar seu estilo de jogo.",
            },
        ]

        store_slide_idx = [0]

        store_image = ft.Image(
            src=store_slides[0]["image"],
            expand=True,
            height=200,
            fit=ft.BoxFit.COVER,
        )

        store_title = ft.Text(
            value=store_slides[0]["title"],
            font_family="MontserratBold",
            size=9,
            color="#FFFFFF",
            weight=ft.FontWeight.BOLD,
        )

        store_description = ft.Text(
            value=store_slides[0]["description"],
            font_family="PressStart2P",
            size=7,
            color="#B0B0B0",
        )

        store_button = ft.Container(
            width=240,
            height=46,
            alignment=ft.Alignment(0, 0),
            image=ft.DecorationImage(
                src="Botão/botao_pixelado.png",
                fit=ft.BoxFit.FILL,
            ),
            content=ft.Text(
                "VER CATÃLOGO",
                font_family="PressStart2P",
                size=16,
                color="#1B1B1B",
                weight=ft.FontWeight.BOLD,
                text_align=ft.TextAlign.CENTER,
                no_wrap=True,
            ),
        )

        store_overlay = ft.Container(
            expand=True,
            height=200,
            padding=12,
            bgcolor="#99000000",
            alignment=ft.Alignment(-1, 1),
            content=ft.Column(
                controls=[
                    ft.Container(content=store_title),
                    ft.Container(height=20),
                    ft.Container(content=store_description),
                    ft.Container(height=20),
                    ft.Container(
                        content=store_button,
                        alignment=ft.Alignment(-1, 0),
                    ),
                ],
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                alignment=ft.MainAxisAlignment.END,
            ),
        )

        store_dots = [
            ft.Container(
                width=9,
                height=9,
                border_radius=50,
                bgcolor="#FFD43B" if i == 0 else "#888888",
            )
            for i in range(len(store_slides))
        ]

        def update_store_slide():
            idx = store_slide_idx[0]
            slide = store_slides[idx]
            store_image.src = slide["image"]
            store_title.value = slide["title"]
            store_description.value = slide["description"]

            for i, dot in enumerate(store_dots):
                dot.bgcolor = "#FFD43B" if i == idx else "#888888"

            page.update()

        async def rotate_store_carousel():
            while (
                store_carousel_generation[0] == store_generation
                and current_tab == "store"
            ):
                await asyncio.sleep(5)

                if (
                    store_carousel_generation[0] != store_generation
                    or current_tab != "store"
                ):
                    break

                store_slide_idx[0] = (
                    store_slide_idx[0] + 1
                ) % len(store_slides)
                update_store_slide()

        page.run_task(rotate_store_carousel)

        def change_store_slide(direction):
            store_slide_idx[0] = (
                store_slide_idx[0] + direction
            ) % len(store_slides)
            update_store_slide()

        store_dots_row = ft.Row(
            controls=store_dots,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
        )

        store_banner = ft.Container(
            margin=mar_sym(horizontal=16, vertical=4),
            content=ft.Container(
                expand=True,
                height=200,
                border_radius=12,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                content=ft.Stack(
                    controls=[
                        store_image,
                        ft.Container(
                            content=store_dots_row,
                            alignment=ft.Alignment(0, 1),
                            padding=pad_sym(vertical=12),
                            expand=True,
                        ),
                        store_overlay,
                    ],
                    fit=ft.StackFit.EXPAND,
                    expand=True,
                    height=200,
                ),
            ),
        )

        # Quatro destaques oficiais obtidos diretamente do CatalogService pelo nome
        featured_names = ["Vandal Prime", "MP40 Cobra", "Ye", "Midas"]
        all_store_products = catalog_service.list_products()
        featured_product_map = {p.name: p for p in all_store_products if p.name in featured_names}

        featured_backgrounds = {
            "Vandal Prime": "#FFFFFF",
            "MP40 Cobra": "#651B24",
            "Ye": "#242424",
            "Midas": "#A9D8F5",
        }

        store_product_cards = []

        for name in featured_names:
            prod = featured_product_map.get(name)
            if not prod:
                continue

            bg_color = featured_backgrounds.get(prod.name, "#111827")
            formatted_feat_price = f"{prod.price_gc:,}".replace(",", ".")

            store_product_cards.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Image(
                                    src=prod.image_url,
                                    width=270,
                                    height=158,
                                    fit=ft.BoxFit.CONTAIN,
                                ),
                                width=270,
                                height=158,
                                bgcolor=bg_color,
                                alignment=ft.Alignment(0, 0),
                            ),
                            ft.Container(
                                content=ft.Text(
                                    prod.name,
                                    font_family="MontserratBold",
                                    size=16,
                                    color="#FFFFFF",
                                    text_align=ft.TextAlign.CENTER,
                                    no_wrap=True,
                                ),
                                width=270,
                                alignment=ft.Alignment(0, 0),
                            ),
                            ft.Row(
                                [
                                    ft.Text(
                                        "GC",
                                        font_family="PressStart2P",
                                        size=16,
                                        color="#FFFFFF",
                                    ),
                                    ft.Text(
                                        formatted_feat_price,
                                        font_family="PressStart2P",
                                        size=15,
                                        color="#FFFFFF",
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=16,
                            ),
                        ],
                        spacing=16,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    width=270,
                    ink=True,
                    on_click=lambda e, selected_prod=prod: open_search_product_details(selected_prod),
                )
            )

        def handle_see_all_highlights(e=None):
            nonlocal store_filters_visible, selected_category
            selected_category = "Todos"
            store_filters_visible = True
            filter_panel.visible = True
            catalog_section.visible = True
            render_current_view()

        store_highlight_header = ft.Row(
            [
                ft.Text(
                    "Destaque",
                    font_family="MontserratBold",
                    size=20,
                    color="#FFFFFF",
                ),
                ft.TextButton(
                    content=ft.Row(
                        [
                            ft.Text(
                                "Ver todos",
                                font_family="MontserratBold",
                                size=20,
                                color="#FFD43B",
                            ),
                            ft.Icon(
                                ft.Icons.ARROW_FORWARD,
                                size=20,
                                color="#FFD43B",
                            ),
                        ],
                        spacing=4,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    on_click=handle_see_all_highlights,
                    style=ft.ButtonStyle(
                        padding=6,
                        shape=ft.RoundedRectangleBorder(radius=8),
                    ),
                ),
            ],
            spacing=10,
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        store_products_grid = ft.Column(
            [
                ft.Row(
                    store_product_cards[0:2],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=32,
                ),
                ft.Row(
                    store_product_cards[2:4],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=32,
                ),
            ],
            spacing=32,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )

        # Catálogo completo: produtos carregados diretamente do banco.
        catalog_category = (
            None if selected_category == "Todos"
            else selected_category
        )

        catalog_products = catalog_service.list_products(
            category=catalog_category
        )

        catalog_cards = []

        for product in catalog_products:
            if product.image_url:
                product_image = ft.Image(
                    src=product.image_url,
                    width=220,
                    height=130,
                    fit=(
                        ft.BoxFit.CONTAIN
                        if product.name == "Midas"
                        else ft.BoxFit.COVER
                    ),
                )
            else:
                product_image = ft.Container(
                    content=ft.Icon(
                        ft.Icons.IMAGE_NOT_SUPPORTED,
                        color="#7D8BA5",
                        size=38,
                    ),
                    width=220,
                    height=130,
                    bgcolor="#1B2435",
                    alignment=ft.Alignment(0, 0),
                    border_radius=8,
                )

            formatted_price = f"{product.price_gc:,}".replace(",", ".")

            def handle_buy_click(e, prod=product):
                if hasattr(e, "control") and hasattr(e.control, "page"):
                    pass
                handle_buy_product(prod)

            def handle_cart_click(e, prod=product):
                add_to_cart(prod)

            catalog_cards.append(
                ft.Container(
                    content=ft.Stack(
                        controls=[
                            ft.Container(
                                content=ft.Column(
                                    [
                                        product_image,
                                        ft.Text(
                                            product.name,
                                            font_family="MontserratBold",
                                            color="#FFFFFF",
                                            size=15,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                        ft.Text(
                                            f"{product.game} • {product.category}",
                                            color="#9AA8C0",
                                            size=11,
                                        ),
                                        ft.Text(
                                            product.description or "Descrição não disponível.",
                                            color="#D1D5DB",
                                            size=11,
                                            max_lines=2,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                        ),
                                        ft.Row(
                                            [
                                                ft.Text(
                                                    f"{formatted_price} GC",
                                                    color="#FFD600",
                                                    size=14,
                                                    weight=ft.FontWeight.BOLD,
                                                ),
                                                ft.FilledButton(
                                                    "Comprar",
                                                    bgcolor="#FFD600",
                                                    color="#0B0F19",
                                                    style=ft.ButtonStyle(
                                                        padding=pad_sym(horizontal=12, vertical=6),
                                                    ),
                                                    on_click=handle_buy_click,
                                                ),
                                            ],
                                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        ),
                                    ],
                                    spacing=8,
                                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                ),
                                on_click=lambda e, prod=product: open_search_product_details(prod),
                            ),
                            ft.Container(
                                content=ft.IconButton(
                                    icon=ft.Icons.ADD_SHOPPING_CART,
                                    icon_color="#FFD600",
                                    icon_size=20,
                                    bgcolor="#1B2435",
                                    tooltip="Adicionar ao carrinho",
                                    on_click=handle_cart_click,
                                ),
                                top=4,
                                right=4,
                            ),
                        ],
                    ),
                    width=250,
                    bgcolor="#111827",
                    padding=14,
                    border_radius=12,
                )
            )

        if catalog_cards:
            catalog_content = ft.Row(
                catalog_cards,
                spacing=18,
                wrap=True,
            )
        else:
            catalog_content = ft.Text(
                "Nenhum produto encontrado nesta categoria.",
                color="#9AA8C0",
                size=13,
            )

        catalog_section = ft.Column(
            [
                ft.Text(
                    "Catálogo completo" if selected_category == "Todos" else selected_category,
                    font_family="MontserratBold",
                    color="#FFFFFF",
                    size=21,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(
                    f"{len(catalog_products)} produto(s) dispon?vel(is)",
                    color="#9AA8C0",
                    size=12,
                ),
                catalog_content,
            ],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            visible=store_filters_visible and not bool(search_query.strip()),
        )

        update_store_search_results(refresh=False)

        return ft.Container(
            content=ft.Column(
                [
                    search_results_section,
                    ft.Row(
                        [filter_button],
                        alignment=ft.MainAxisAlignment.END,
                    ),
                    filter_panel,
                    catalog_section,
                    store_banner,
                    store_highlight_header,
                    store_products_grid,
                ],
                spacing=24,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            expand=True,
        )

    def update_cart_counter():
        total_quantity = sum(
            item["quantity"] for item in cart_items.values()
        )
        cart_count_text.value = str(total_quantity)
        page.update()

    def add_to_cart(product: Product):
        if not isinstance(product, Product):
            show_alert("N?o foi poss?vel adicionar este produto.", is_error=True)
            return

        if product.id in cart_items:
            cart_items[product.id]["quantity"] += 1
        else:
            cart_items[product.id] = {
                "product": product,
                "quantity": 1,
            }

        update_cart_counter()
        show_alert(f"{product.name} adicionado ao carrinho!")

    def remove_from_cart(product_id: int):
        if product_id in cart_items:
            removed = cart_items.pop(product_id)
            update_cart_counter()
            show_alert(
                f"{removed['product'].name} removido do carrinho."
            )
            render_cart_view()

    def change_cart_quantity(product_id: int, delta: int):
        if product_id not in cart_items:
            return

        new_quantity = cart_items[product_id]["quantity"] + delta

        if new_quantity <= 0:
            remove_from_cart(product_id)
            return

        cart_items[product_id]["quantity"] = new_quantity
        update_cart_counter()
        render_cart_view()

    def finalize_cart_purchase():
        if not cart_items:
            show_alert("Seu carrinho est? vazio.", is_error=True)
            return

        items_to_purchase = {
            product_id: item["quantity"]
            for product_id, item in cart_items.items()
        }

        total_gc = sum(
            item["product"].price_gc * item["quantity"]
            for item in cart_items.values()
        )

        item_count = sum(items_to_purchase.values())

        def confirm_cart_purchase(e):
            page.pop_dialog()

            try:
                result = purchase_service.process_purchase_batch(
                    user_id=user.id,
                    items=items_to_purchase,
                    client_token=(
                        f"cart-{user.id}-{datetime.now().timestamp()}"
                    ),
                )

                cart_items.clear()
                update_cart_counter()

                show_alert(
                    f"Compra realizada! {result['item_count']} unidade(s) "
                    f"adquiridas por {result['total_gc']:,} GC. "
                    f"Saldo restante: {result['new_balance']:,} GC."
                )

                render_cart_view()

            except InsufficientFundsError:
                show_alert(
                    "Saldo insuficiente em GC! "
                    "Acesse sua carteira para recarregar.",
                    is_error=True,
                )
            except Exception as err:
                show_alert(
                    f"N?o foi poss?vel finalizar a compra: {err}",
                    is_error=True,
                )

        def cancel_cart_purchase(e):
            page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Confirmar compra do carrinho",
                color="#FFFFFF",
                weight=ft.FontWeight.BOLD,
            ),
            content=ft.Column(
                [
                    ft.Text(
                        f"Voc? est? prestes a adquirir {item_count} unidade(s).",
                        color="#D1D5DB",
                        size=14,
                    ),
                    ft.Text(
                        f"Total: {total_gc:,} GC",
                        color="#FFD600",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Text(
                        "O valor ser? debitado de uma s? vez.",
                        color="#9CA3AF",
                        size=12,
                    ),
                ],
                tight=True,
                spacing=12,
            ),
            actions=[
                ft.TextButton(
                    "Continuar comprando",
                    on_click=cancel_cart_purchase,
                ),
                ft.FilledButton(
                    "Confirmar compra",
                    bgcolor="#FFD600",
                    color="#0B0F19",
                    on_click=confirm_cart_purchase,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor="#161922",
        )

        page.show_dialog(dialog)

    def render_cart_view():
        cart_rows = []
        total_gc = 0

        for product_id, item in cart_items.items():
            product = item["product"]
            quantity = item["quantity"]
            subtotal = product.price_gc * quantity
            total_gc += subtotal

            product_image = (
                ft.Image(
                    src=product.image_url,
                    width=84,
                    height=84,
                    fit=ft.BoxFit.CONTAIN,
                )
                if product.image_url
                else ft.Icon(
                    ft.Icons.IMAGE_NOT_SUPPORTED,
                    size=40,
                    color="#9CA3AF",
                )
            )

            cart_rows.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                content=product_image,
                                width=90,
                                height=90,
                                bgcolor="#242424",
                                border_radius=8,
                                alignment=ft.Alignment(0, 0),
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        product.name,
                                        font_family="MontserratBold",
                                        color="#FFFFFF",
                                        weight=ft.FontWeight.BOLD,
                                        size=14,
                                    ),
                                    ft.Text(
                                        f"{product.price_gc:,} GC cada",
                                        color="#9CA3AF",
                                        size=12,
                                    ),
                                    ft.Text(
                                        f"Subtotal: {subtotal:,} GC",
                                        color="#FFD600",
                                        weight=ft.FontWeight.BOLD,
                                        size=13,
                                    ),
                                    ft.Row(
                                        [
                                            ft.IconButton(
                                                icon=ft.Icons.REMOVE,
                                                icon_color="#FFFFFF",
                                                on_click=lambda e, pid=product_id: change_cart_quantity(pid, -1),
                                                tooltip="Diminuir",
                                            ),
                                            ft.Text(
                                                str(quantity),
                                                color="#FFFFFF",
                                                weight=ft.FontWeight.BOLD,
                                            ),
                                            ft.IconButton(
                                                icon=ft.Icons.ADD,
                                                icon_color="#FFFFFF",
                                                on_click=lambda e, pid=product_id: change_cart_quantity(pid, 1),
                                                tooltip="Aumentar",
                                            ),
                                            ft.IconButton(
                                                icon=ft.Icons.DELETE_OUTLINE,
                                                icon_color="#EF4444",
                                                on_click=lambda e, pid=product_id: remove_from_cart(pid),
                                                tooltip="Remover produto",
                                            ),
                                        ],
                                        spacing=2,
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    ),
                                ],
                                spacing=5,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    bgcolor="#161922",
                    padding=12,
                    border_radius=10,
                    margin=ft.Margin(0, 0, 10, 0),
                )
            )

        if not cart_rows:
            cart_content = ft.Column(
                [
                    ft.Icon(
                        ft.Icons.SHOPPING_CART_OUTLINED,
                        size=64,
                        color="#6B7280",
                    ),
                    ft.Text(
                        "Seu carrinho est? vazio.",
                        color="#FFFFFF",
                        size=17,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Text(
                        "Adicione produtos da Loja para continuar.",
                        color="#9CA3AF",
                        size=13,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=12,
                expand=True,
            )
        else:
            cart_content = ft.Column(
                [
                    *cart_rows,
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Text(
                                    "TOTAL",
                                    color="#FFFFFF",
                                    size=17,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Text(
                                    f"{total_gc:,} GC",
                                    color="#FFD600",
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        padding=16,
                        bgcolor="#0B1428",
                        border_radius=10,
                    ),
                    ft.FilledButton(
                        "Finalizar compra",
                        bgcolor="#FFD600",
                        color="#0B0F19",
                        height=48,
                        on_click=lambda e: finalize_cart_purchase(),
                    ),
                ],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )

        cart_view = ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.IconButton(
                                icon=ft.Icons.ARROW_BACK,
                                icon_color="#FFD600",
                                tooltip="Voltar ? Loja",
                                on_click=lambda e: back_from_cart(),
                            ),
                            ft.Text(
                                "Meu Carrinho",
                                font_family="MontserratBold",
                                color="#FFFFFF",
                                size=21,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    cart_content,
                ],
                spacing=20,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            width=1068,
            padding=20,
            expand=True,
            bgcolor="#000000",
        )

        header_area.content = None
        nav_bar.visible = False
        content_area.controls.clear()
        content_area.controls.append(cart_view)
        page.update()

    def open_cart_view():
        render_cart_view()

    def back_from_cart():
        nav_bar.visible = True
        render_current_view()

    def build_wallet_view() -> ft.Control:
        # Dados reais do usuário e da carteira.
        avatar_src = "Foto de perfil/download (3).png"

        try:
            balance = wallet_service.get_balance(user.id)
            balance_text = f"{balance:,} GC"
        except Exception as err:
            balance_text = "IndisponÃ­vel"
            show_alert(f"NÃ£o foi possÃ­vel carregar o saldo: {err}", is_error=True)

        try:
            purchases = purchase_service.get_user_purchases(user.id, limit=50)
        except Exception as err:
            purchases = []
            show_alert(f"NÃ£o foi possÃ­vel carregar o histÃ³rico: {err}", is_error=True)

        # Imagens dos produtos identificados nos assets do projeto.
        def get_purchase_image(product_name: str):
            name = (product_name or "").lower()

            if "vandal" in name:
                return "Mais populares/Rifle Dourado em Pixel Art.png"
            if "mp40" in name:
                return "Mais populares/download (2).png"
            if "midas" in name:
                return "Historico de compras/image.png"
            if "drag" in name:
                return "download (4).png"

            return None

        def format_purchase_date(value: str):
            raw = str(value or "").strip()

            if not raw:
                return "Data nÃ£o disponÃ­vel", ""

            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                return parsed.strftime("%d/%m/%Y"), parsed.strftime("%H:%M")
            except (ValueError, TypeError):
                normalized = raw.replace("T", " ")
                parts = normalized.split(" ", 1)
                date_part = parts[0]
                time_part = parts[1][:5] if len(parts) > 1 else ""
                return date_part, time_part

        def close_dialog(dialog):
            if hasattr(page, "close"):
                page.close(dialog)
            else:
                dialog.open = False
                page.update()

        def open_add_funds_dialog(e=None):
            amount_field = ft.TextField(
                label="Quantidade em GC",
                hint_text="Digite o valor da recarga",
                bgcolor="#161922",
                border_color="#343946",
                focused_border_color="#FFD600",
                cursor_color="#FFD600",
                color="#FFFFFF",
                label_style=ft.TextStyle(color="#9CA3AF"),
            )

            def cancel_add_funds(e):
                close_dialog(dialog)

            def confirm_add_funds(e):
                raw_amount = (amount_field.value or "").strip()

                try:
                    amount = int(raw_amount)
                    if amount <= 0:
                        raise ValueError
                except ValueError:
                    show_alert("Digite uma quantidade inteira maior que zero.", is_error=True)
                    return

                close_dialog(dialog)
                handle_add_demo_funds(amount)

            dialog = ft.AlertDialog(
                title=ft.Text(
                    "Adicionar saldo",
                    color="#FFFFFF",
                    weight=ft.FontWeight.BOLD,
                ),
                content=ft.Column(
                    [
                        ft.Text(
                            "Informe quantos GC deseja adicionar à carteira.",
                            color="#D1D5DB",
                            size=13,
                        ),
                        amount_field,
                    ],
                    tight=True,
                    spacing=10,
                ),
                actions=[
                    ft.TextButton("Cancelar", on_click=cancel_add_funds),
                    ft.FilledButton(
                        "Adicionar",
                        bgcolor="#FFD600",
                        color="#0B0F19",
                        on_click=confirm_add_funds,
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
                bgcolor="#161922",
            )

            if hasattr(page, "open"):
                page.open(dialog)
            else:
                page.dialog = dialog
                dialog.open = True
                page.update()

        # Cabeçalho da Carteira: saudação, notificações e identificação.
        profile_content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(
                            "Olá, Saint Pablo",
                            font_family="MontserratBold",
                            size=16,
                            color="#FFFFFF",
                        ),
                        ft.Icon(
                            ft.Icons.NOTIFICATIONS_OUTLINED,
                            color="#FFD600",
                            size=22,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Image(
                                src=avatar_src,
                                width=68,
                                height=68,
                                fit=ft.BoxFit.COVER,
                            ),
                            width=68,
                            height=68,
                            border_radius=34,
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        ),
                        ft.Column(
                            [
                                ft.Text(
                                    user.full_name or user.username,
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                    color="#FFFFFF",
                                ),
                                ft.Text(
                                    f"@{user.username}",
                                    size=13,
                                    color="#9CA3AF",
                                ),
                            ],
                            spacing=10,
                            tight=True,
                        ),
                    ],
                    spacing=16,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=20,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        profile_section = ft.Container(
            content=profile_content,
            bgcolor="#0B1428",
            padding=20,
            border_radius=ft.BorderRadius.only(top_left=12, top_right=12),
        )

        # Cartão de saldo com opção de ocultar o valor.
        balance_visible = [True]

        balance_value = ft.Text(
            balance_text,
            font_family="PressStart2P",
            size=30,
            weight=ft.FontWeight.BOLD,
            color="#FFFFFF",
        )

        def toggle_balance_visibility(e):
            balance_visible[0] = not balance_visible[0]

            if balance_visible[0]:
                balance_value.value = balance_text
                visibility_button.icon = ft.Icons.VISIBILITY_OUTLINED
                visibility_button.tooltip = "Ocultar saldo"
            else:
                balance_value.value = chr(0x2022) * 6
                visibility_button.icon = ft.Icons.VISIBILITY_OFF_OUTLINED
                visibility_button.tooltip = "Mostrar saldo"

            page.update()

        visibility_button = ft.IconButton(
            icon=ft.Icons.VISIBILITY_OUTLINED,
            icon_color="#D1D5DB",
            icon_size=22,
            padding=0,
            width=32,
            height=32,
            tooltip="Ocultar saldo",
            on_click=toggle_balance_visibility,
        )

        balance_amount_row = ft.Row(
            [
                balance_value,
                visibility_button,
            ],
            spacing=10,
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            width=860,
        )

        balance_section = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        "Saldo disponível",
                        font_family="MontserratBold",
                        size=14,
                        color="#FFFFFF",
                        width=860,
                        text_align=ft.TextAlign.LEFT,
                    ),
                    balance_amount_row,
                    ft.FilledButton(
                        "+ Adicionar saldo",
                        bgcolor="#FFD600",
                        color="#0B0F19",
                        on_click=open_add_funds_dialog,
                        width=200,
                        height=50,
                        style=ft.ButtonStyle(
                            text_style=ft.TextStyle(
                                font_family="MontserratBold",
                                size=16,
                            ),
                        ),
                    ),
                ],
                spacing=10,
                tight=True,
                width=860,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            ),
            alignment=ft.Alignment(-1, 0),
            gradient=ft.LinearGradient(
                begin=ft.Alignment(-1, 0),
                end=ft.Alignment(1, 0),
                colors=["#000000", "#0B1428"],
            ),
            border_radius=12,
            padding=20,
            width=900,
            height=180,
        )

        # Histórico de compras reais do usuário.
        purchase_rows = []

        for purchase in purchases:
            image_src = get_purchase_image(purchase.product_name)
            date_text, time_text = format_purchase_date(purchase.created_at)

            if image_src:
                product_image = ft.Container(
                    content=ft.Image(
                        src=image_src,
                        width=68,
                        height=68,
                        fit=ft.BoxFit.CONTAIN,
                    ),
                    width=68,
                    height=68,
                    bgcolor="#161922",
                    border_radius=8,
                    alignment=ft.Alignment(0, 0),
                )
            else:
                product_image = ft.Container(
                    content=ft.Text(
                        "GC",
                        color="#FFD600",
                        weight=ft.FontWeight.BOLD,
                    ),
                    width=68,
                    height=68,
                    bgcolor="#161922",
                    border_radius=8,
                    alignment=ft.Alignment(0, 0),
                )

            purchase_rows.append(
                ft.Container(
                    content=ft.Row(
                        [
                            product_image,
                            ft.Column(
                                [
                                    ft.Text(
                                        purchase.product_name,
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                        color="#FFFFFF",
                                    ),
                                    ft.Text(
                                        purchase.game,
                                        size=12,
                                        color="#AAB2C0",
                                    ),
                                    ft.Column(
                                        [
                                            ft.Text(
                                                date_text,
                                                size=11,
                                                color="#858D9B",
                                            ),
                                            ft.Text(
                                                time_text,
                                                size=10,
                                                color="#858D9B",
                                            ),
                                        ],
                                        spacing=5,
                                        tight=True,
                                    ),
                                ],
                                spacing=10,
                                tight=True,
                                expand=True,
                            ),
                            ft.Text(
                                f"{purchase.price_gc:,} GC",
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                color="#FFD600",
                            ),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    bgcolor="#11131B",
                    border_radius=10,
                    padding=10,
                )
            )

        if purchase_rows:
            history_content = ft.Column(
                purchase_rows,
                spacing=20,
                tight=True,
            )
        else:
            history_content = ft.Container(
                content=ft.Text(
                    "VocÃª ainda nÃ£o realizou compras.",
                    size=13,
                    color="#9CA3AF",
                ),
                bgcolor="#11131B",
                border_radius=10,
                padding=20,
            )

        history_section = ft.Column(
            [
                ft.Text(
                    "Histórico de compras",
                    font_family="MontserratBold",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color="#FFFFFF",
                ),
                history_content,
            ],
            spacing=20,
            tight=True,
            width=900,
        )

        return ft.Container(
            content=ft.Column(
                [
                    profile_section,
                    ft.Container(
                        content=balance_section,
                        width=1068,
                        alignment=ft.Alignment(0, 0),
                    ),
                    ft.Container(
                        content=history_section,
                        width=1068,
                        alignment=ft.Alignment(0, 0),
                    ),
                ],
                spacing=24,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            width=1100,
            padding=pad_sym(horizontal=16, vertical=20),
        )

    def open_catalog_view():
        nonlocal current_tab, store_filters_visible, selected_category
        current_tab = "store"
        selected_category = "Todos"
        store_filters_visible = True
        update_nav_colors()
        render_current_view()

    def filter_category(cat: str):
        nonlocal selected_category
        selected_category = cat if cat else "Todos"
        render_current_view()

    def switch_tab(tab_name: str, cat: Optional[str] = None):
        nonlocal current_tab, selected_category, store_filters_visible
        current_tab = tab_name
        if cat:
            selected_category = cat
            store_filters_visible = True
        update_nav_colors()
        render_current_view()


    def render_current_view():
        store_carousel_generation[0] += 1
        content_area.controls.clear()
        header_area.content = None

        if current_tab == "home":
            content_area.controls.append(build_home_view())
        elif current_tab == "store":
            content_area.controls.append(build_store_view())
        elif current_tab == "wallet":
            content_area.controls.append(build_wallet_view())

        page.update()

    # Barra Inferior de NavegaÃ§Ã£o
    home_icon = ft.Icon(ft.Icons.HOME, size=17)
    store_icon = ft.Icon(ft.Icons.SHOPPING_BAG, size=17)
    wallet_icon = ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET, size=17)

    home_label = ft.Text(
        "InÃ­cio", size=9, font_family="MontserratSemiBold"
    )
    store_label = ft.Text(
        "Loja", size=9, font_family="MontserratSemiBold"
    )
    wallet_label = ft.Text(
        "Carteira", size=9, font_family="MontserratSemiBold"
    )

    home_indicator = ft.Container(width=18, height=3, border_radius=16)
    store_indicator = ft.Container(width=18, height=3, border_radius=16)
    wallet_indicator = ft.Container(width=18, height=3, border_radius=16)

    home_button = ft.Container(
        content=ft.Column(
            [home_icon, home_label, ft.Container(height=4), home_indicator],
            spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        alignment=ft.Alignment(0, 0),
        width=90,
        on_click=lambda e: switch_tab("home"),
    )

    store_button = ft.Container(
        content=ft.Column(
            [store_icon, store_label, ft.Container(height=4), store_indicator],
            spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        alignment=ft.Alignment(0, 0),
        width=90,
        on_click=lambda e: switch_tab("store"),
    )

    wallet_button = ft.Container(
        content=ft.Column(
            [wallet_icon, wallet_label, ft.Container(height=4), wallet_indicator],
            spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        alignment=ft.Alignment(0, 0),
        width=90,
        on_click=lambda e: switch_tab("wallet"),
    )

    nav_bar = ft.Container(
        content=ft.Row(
            [home_button, store_button, wallet_button],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
        ),
        bgcolor="#11131B",
        width=353,
        height=73,
        padding=pad_sym(horizontal=12, vertical=6),
        border_radius=12,
    )

    def update_nav_colors():
        active_color = "#FFD600"
        inactive_color = "#9CA3AF"

        home_active = current_tab == "home"
        store_active = current_tab == "store"
        wallet_active = current_tab == "wallet"

        home_icon.color = active_color if home_active else inactive_color
        home_label.color = active_color if home_active else inactive_color
        home_label.font_family = "MontserratBold" if home_active else "MontserratSemiBold"
        home_indicator.bgcolor = active_color if home_active else None

        store_icon.color = active_color if store_active else inactive_color
        store_label.color = active_color if store_active else inactive_color
        store_label.font_family = "MontserratBold" if store_active else "MontserratSemiBold"
        store_indicator.bgcolor = active_color if store_active else None

        wallet_icon.color = active_color if wallet_active else inactive_color
        wallet_label.color = active_color if wallet_active else inactive_color
        wallet_label.font_family = "MontserratBold" if wallet_active else "MontserratSemiBold"
        wallet_indicator.bgcolor = active_color if wallet_active else None

    # Define as cores iniciais da navegaÃ§Ã£o
    update_nav_colors()

    # Renderiza visÃ£o inicial
    render_current_view()

    return ft.Container(
        content=ft.Column(
            [
                header_area,
                ft.Row(
                    [
                        ft.Container(
                            width=1100,
                            content=ft.Column(
                                [
                                    content_area,
                                    ft.Container(
                                        content=nav_bar,
                                        alignment=ft.Alignment(0, 0),
                                        margin=mar_sym(vertical=8),
                                    ),
                                ],
                                expand=True,
                                spacing=0,
                            ),
                        ),
                    ],
                    expand=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        bgcolor="#000000",
        expand=True,
    )