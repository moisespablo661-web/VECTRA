"""
Tela Principal da Aplicação (MainAppScreen)
Integra as três telas oficiais dos mockups Figma:
1. Feed / Início (node-id=8-11)
2. Loja (node-id=250-57)
3. Carteira (node-id=185-23)
Totalmente compatível com Flet 1.1.2.
"""
from typing import Callable, Optional
import flet as ft
from src.models.models import User, Product
from src.services.catalog_service import CatalogService
from src.services.wallet_service import WalletService, InsufficientFundsError
from src.services.purchase_service import PurchaseService


# Helpers universais de espaçamento compatíveis com Flet 1.1.2
def pad_sym(horizontal: float = 0, vertical: float = 0) -> ft.Padding:
    """Retorna espaçamento simétrico compatível com Flet 1.1.2."""
    return ft.Padding(
        left=horizontal,
        right=horizontal,
        top=vertical,
        bottom=vertical,
    )

def mar_sym(horizontal: float = 0, vertical: float = 0) -> ft.Margin:
    """Retorna margin simétrica compatível com todas as versões do Flet."""
    if hasattr(ft, "Margin") and hasattr(ft.Margin, "symmetric"):
        try:
            return ft.Margin.symmetric(horizontal=horizontal, vertical=vertical)
        except Exception:
            pass
    return ft.Margin(horizontal, vertical, horizontal, vertical)


def create_dropdown_option(text: str):
    """Cria opção de Dropdown compatível com Flet 1.1.2 (DropdownOption ou dropdown.Option)."""
    if hasattr(ft, "DropdownOption"):
        return ft.DropdownOption(key=text, text=text)
    elif hasattr(ft, "dropdown") and hasattr(ft.dropdown, "Option"):
        return ft.dropdown.Option(text)
    return ft.dropdown.Option(text)


def MainAppScreen(
    page: ft.Page,
    user: User,
    catalog_service: CatalogService,
    wallet_service: WalletService,
    purchase_service: PurchaseService,
    on_logout: Optional[Callable] = None,
) -> ft.Container:
    """Componente raiz da loja com navegação inferior entre Início, Loja e Carteira."""
    current_tab = "home"  # 'home', 'store', 'wallet'
    search_query = ""
    selected_category = "Todos"

    # Container de conteúdo dinâmico
    content_area = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=0)

    # Banner do Feed (CoD Mobile - Figma Feed)
    feed_banner_data = [
        {"title": "Call of Duty mobile", "sub": "Operadores, skins e equipamento para combate!"},
        {"title": "Gamecraft Universe", "sub": "Descubra novas armas lendárias na vitrine!"},
        {"title": "Valorant Champions", "sub": "Skins exclusivas com efeitos especiais!"},
    ]
    feed_slide_idx = [0]

    # Banner da Loja (Roblox - Figma Loja)
    store_banner_data = [
        {"title": "Roblox", "sub": "Avatares, Roupas e Acessórios para personalizar seu personagem!"},
        {"title": "League of Legends", "sub": "Mantos de campeões e skins épicas!"},
        {"title": "Free Fire Evolução", "sub": "Armas lendárias com poder máximo!"},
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
        """Executa a compra via PurchaseService com diálogo de confirmação."""
        def confirm_purchase(e):
            if hasattr(page, "close"):
                page.close(dialog)
            else:
                dialog.open = False
                page.update()

            try:
                purchase_service.process_purchase(user_id=user.id, product_id=product.id)
                show_alert(f"Compra confirmada! {product.name} adicionado ao seu inventário.")
                render_current_view()
            except InsufficientFundsError:
                show_alert("Saldo insuficiente em GC! Acesse sua carteira para recarregar.", is_error=True)
            except Exception as err:
                show_alert(f"Erro na transação: {err}", is_error=True)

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
                            ft.Text("Preço:", size=14, color="#9CA3AF"),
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
            new_bal = wallet_service.add_funds(user.id, amount, "Recarga demonstrativa rápida")
            show_alert(f"+{amount} GC adicionados com sucesso! Saldo atual: {new_bal:,} GC.")
            render_current_view()
        except Exception as err:
            show_alert(f"Erro na recarga: {err}", is_error=True)

    # Cabeçalho VECTRA com foto de perfil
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
    # Cabeçalho exclusivo da tela Início
    def build_home_header(search_field: ft.Control) -> ft.Container:
        return ft.Container(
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
            bgcolor="#0B1428",
        )
    # View 1: Início / Feed (Design Figma 8-11)
    def build_home_view() -> ft.Control:
        idx = feed_slide_idx[0]
        banner_info = feed_banner_data[idx]

        def on_home_search_change(e):
            nonlocal search_query
            search_query = e.control.value or ""
            render_current_view()

        def next_feed_slide(e):
            feed_slide_idx[0] = (feed_slide_idx[0] + 1) % len(feed_banner_data)
            render_current_view()

        # Banner promocional Call of Duty mobile
        banner_card = ft.Container(
            content=ft.Column(
                [
                    ft.Text(banner_info["title"], size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    ft.Text(banner_info["sub"], size=12, color="#9CA3AF"),
                    ft.Container(height=8),
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Ver Catálogo",
                                bgcolor="#FFD600",
                                color="#0B0F19",
                                height=36,
                                on_click=lambda e: switch_tab("store"),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CHEVRON_RIGHT,
                                icon_color="#FFD600",
                                on_click=next_feed_slide,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ]
            ),
            padding=16,
            border_radius=12,
            bgcolor="#161922",
            border=ft.Border.all(1, "#262A36"),
            margin=mar_sym(horizontal=16, vertical=8),
        )

        # Categorias
        cat_row = ft.Row(
            [
                ft.Container(
                    content=ft.Text("Skins", size=13, weight=ft.FontWeight.BOLD, color="#0B0F19"),
                    bgcolor="#FFD600",
                    padding=pad_sym(horizontal=16, vertical=10),
                    border_radius=8,
                    on_click=lambda e: switch_tab("store", cat="Skins"),
                ),
                ft.Container(
                    content=ft.Text("Roupas", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    bgcolor="#1E293B",
                    padding=pad_sym(horizontal=16, vertical=10),
                    border_radius=8,
                    on_click=lambda e: switch_tab("store", cat="Roupas"),
                ),
                ft.Container(
                    content=ft.Text("Avatares", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    bgcolor="#1E293B",
                    padding=pad_sym(horizontal=16, vertical=10),
                    border_radius=8,
                    on_click=lambda e: switch_tab("store", cat="Avatares"),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
        )

        # Itens Mais Populares
        popular_items = (
            catalog_service.list_products(search_query=search_query)
            if search_query.strip()
            else catalog_service.list_products(only_popular=True)
        )

        search_field = ft.TextField(
            hint_text="Buscar jogos e itens...",
            value=search_query,
            bgcolor="#161922",
            border_color="#262A36",
            focused_border_color="#FFD600",
            color="#FFFFFF",
            prefix_icon=ft.Icons.SEARCH,
            height=44,
            text_size=13,
            on_change=on_home_search_change,
        )
        pop_cards = []
        for p in popular_items:
            pop_cards.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(p.name, size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF", no_wrap=True),
                            ft.Text(p.game, size=11, color="#9CA3AF"),
                            ft.Container(height=4),
                            ft.Row(
                                [
                                    ft.Text(f"{p.price_gc:,} GC", size=13, weight=ft.FontWeight.BOLD, color="#FFD600"),
                                    ft.FilledButton(
                                        "Comprar",
                                        bgcolor="#FFD600",
                                        color="#0B0F19",
                                        height=28,
                                        on_click=lambda e, prod=p: handle_buy_product(prod),
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                        ]
                    ),
                    padding=12,
                    bgcolor="#161922",
                    border_radius=10,
                    border=ft.Border.all(1, "#262A36"),
                    margin=mar_sym(horizontal=16, vertical=4),
                )
            )

        if search_query.strip() and not pop_cards:
            pop_cards.append(
                ft.Container(
                    content=ft.Text(
                        "Nenhum produto encontrado.",
                        size=13,
                        color="#9CA3AF",
                    ),
                    padding=16,
                    margin=mar_sym(horizontal=16, vertical=4),
                )
            )

        return ft.Column(
            [
                build_home_header(search_field),
                banner_card,
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Text("Categorias", size=16, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                            ft.TextButton(
                                "Ver todos ?",
                                style=ft.ButtonStyle(color="#FFD600"),
                                on_click=lambda e: switch_tab("store"),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=pad_sym(horizontal=16, vertical=8),
                ),
                cat_row,
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Text("Resultados da pesquisa" if search_query.strip() else "Mais populares", size=16, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                            ft.TextButton(
                                "Ver todos ?",
                                style=ft.ButtonStyle(color="#FFD600"),
                                on_click=lambda e: switch_tab("store"),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=pad_sym(horizontal=16, vertical=8),
                ),
                ft.Column(pop_cards, spacing=4),
                ft.Container(height=80),
            ],
            scroll=ft.ScrollMode.AUTO,
        )

    # View 2: Loja (Design Figma 250-57)
    def build_store_view() -> ft.Control:
        idx = store_slide_idx[0]
        banner_info = store_banner_data[idx]

        def next_store_slide(e):
            store_slide_idx[0] = (store_slide_idx[0] + 1) % len(store_banner_data)
            render_current_view()

        def on_search_change(e):
            nonlocal search_query
            search_query = e.control.value
            render_current_view()

        # Banner da Loja (Roblox - synthwave)
        banner_card = ft.Container(
            content=ft.Column(
                [
                    ft.Text(banner_info["title"], size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    ft.Text(banner_info["sub"], size=12, color="#9CA3AF"),
                    ft.Container(height=6),
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Explorar",
                                bgcolor="#FFD600",
                                color="#0B0F19",
                                height=32,
                                on_click=next_store_slide,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CHEVRON_RIGHT,
                                icon_color="#FFD600",
                                on_click=next_store_slide,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ]
            ),
            padding=14,
            border_radius=12,
            bgcolor="#2E1065",
            margin=mar_sym(horizontal=16, vertical=6),
        )

        # Barra de Pesquisa
        search_field = ft.TextField(
            hint_text="Buscar jogos e itens...",
            value=search_query,
            bgcolor="#161922",
            border_color="#262A36",
            focused_border_color="#FFD600",
            color="#FFFFFF",
            prefix_icon=ft.Icons.SEARCH,
            height=44,
            text_size=13,
            on_change=on_search_change,
        )

        # Filtro de Produtos
        cat_filter = None if selected_category == "Todos" else selected_category
        products = catalog_service.list_products(category=cat_filter, search_query=search_query)

        # Grid em 2 Colunas para Layout Mobile
        grid_items = []
        for p in products:
            grid_items.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(p.name, size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF", no_wrap=True),
                            ft.Text(p.game, size=11, color="#9CA3AF", no_wrap=True),
                            ft.Text(f"{p.price_gc:,} GC", size=14, weight=ft.FontWeight.BOLD, color="#FFD600"),
                            ft.FilledButton(
                                "Comprar",
                                bgcolor="#FFD600",
                                color="#0B0F19",
                                height=30,
                                on_click=lambda e, prod=p: handle_buy_product(prod),
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.START,
                        spacing=3,
                    ),
                    padding=10,
                    bgcolor="#161922",
                    border_radius=10,
                    border=ft.Border.all(1, "#262A36"),
                )
            )

        grid_view = ft.GridView(
            runs_count=2,
            spacing=8,
            run_spacing=8,
            controls=grid_items,
            padding=pad_sym(horizontal=16),
            height=400,
        )

        # Dropdown com opções compatíveis
        category_options = [
            create_dropdown_option("Todos"),
            create_dropdown_option("Skins"),
            create_dropdown_option("Roupas"),
            create_dropdown_option("Avatares"),
            create_dropdown_option("Moedas"),
        ]

        return ft.Column(
            [
                build_header(title_override="Loja VECTRA"),
                ft.Container(content=search_field, padding=pad_sym(horizontal=16, vertical=4)),
                banner_card,
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Text(f"Itens ({len(products)})", size=15, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                            ft.Dropdown(
                                options=category_options,
                                value=selected_category,
                                width=120,
                                height=40,
                                text_size=12,
                                bgcolor="#161922",
                                color="#FFFFFF",
                                border_color="#262A36",
                                on_select=lambda e: filter_category(e.control.value),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=pad_sym(horizontal=16, vertical=4),
                ),
                grid_view,
                ft.Container(height=80),
            ],
            scroll=ft.ScrollMode.AUTO,
        )

    # View 3: Carteira (Design Figma 185-23)
    def build_wallet_view() -> ft.Control:
        balance = wallet_service.get_balance(user.id)
        purchases = purchase_service.get_user_purchases(user.id)

        # Card de Saldo
        balance_card = ft.Container(
            content=ft.Column(
                [
                    ft.Text("Saldo em conta", size=13, color="#9CA3AF"),
                    ft.Text(f"{balance:,} GC", size=32, weight=ft.FontWeight.BOLD, color="#FFD600"),
                    ft.Container(height=6),
                    ft.Row(
                        [
                            ft.FilledButton(
                                "+ 500 GC",
                                bgcolor="#FFD600",
                                color="#0B0F19",
                                on_click=lambda e: handle_add_demo_funds(500),
                            ),
                            ft.FilledButton(
                                "+ 1.000 GC",
                                bgcolor="#FFD600",
                                color="#0B0F19",
                                on_click=lambda e: handle_add_demo_funds(1000),
                            ),
                        ],
                        spacing=10,
                    ),
                ]
            ),
            padding=20,
            border_radius=14,
            bgcolor="#161922",
            border=ft.Border.all(1, "#262A36"),
            margin=mar_sym(horizontal=16, vertical=10),
        )

        # Histórico de Compras
        hist_rows = []
        for p in purchases:
            hist_rows.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(f"{p.product_name} • {p.game}", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                    ft.Text(str(p.created_at), size=11, color="#6B7280"),
                                ],
                                expand=True,
                            ),
                            ft.Text(f"- {p.price_gc:,} GC", size=13, weight=ft.FontWeight.BOLD, color="#EF4444"),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=pad_sym(horizontal=12, vertical=10),
                    bgcolor="#161922",
                    border_radius=8,
                    border=ft.Border.all(1, "#1F2937"),
                    margin=mar_sym(horizontal=16, vertical=3),
                )
            )

        if not hist_rows:
            hist_rows.append(
                ft.Container(
                    content=ft.Text("Nenhuma compra registrada ainda.", color="#9CA3AF", size=13),
                    padding=16,
                )
            )

        return ft.Column(
            [
                build_header(title_override=f"Olá, {user.full_name}"),
                balance_card,
                ft.Container(
                    content=ft.Text("Histórico de Compras", size=16, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    padding=pad_sym(horizontal=16, vertical=6),
                ),
                ft.Column(hist_rows, spacing=4),
                ft.Container(height=80),
            ],
            scroll=ft.ScrollMode.AUTO,
        )

    def filter_category(cat: str):
        nonlocal selected_category
        selected_category = cat if cat else "Todos"
        render_current_view()

    def switch_tab(tab_name: str, cat: Optional[str] = None):
        nonlocal current_tab, selected_category
        current_tab = tab_name
        if cat:
            selected_category = cat
        update_nav_colors()
        render_current_view()


    def render_current_view():
        content_area.controls.clear()
        if current_tab == "home":
            content_area.controls.append(build_home_view())
        elif current_tab == "store":
            content_area.controls.append(build_store_view())
        elif current_tab == "wallet":
            content_area.controls.append(build_wallet_view())
        page.update()

    # Barra Inferior de Navegação
    home_icon = ft.Icon(ft.Icons.HOME, size=17)
    store_icon = ft.Icon(ft.Icons.SHOPPING_BAG, size=17)
    wallet_icon = ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET, size=17)

    home_label = ft.Text(
        "Início", size=9, font_family="MontserratSemiBold"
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
        expand=True,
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
        expand=True,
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
        expand=True,
        on_click=lambda e: switch_tab("wallet"),
    )

    nav_bar = ft.Container(
        content=ft.Row(
            [home_button, store_button, wallet_button],
            alignment=ft.MainAxisAlignment.SPACE_AROUND,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0,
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

    # Define as cores iniciais da navegação
    update_nav_colors()

    # Renderiza visão inicial
    render_current_view()

    return ft.Container(
        content=ft.Stack(
            [
                content_area,
                ft.Container(content=nav_bar, alignment=ft.Alignment(0, 1)),
            ],
            expand=True,
        ),
        bgcolor="#000000",
        expand=True,
    )



















