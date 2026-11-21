import flet as ft


def LoginScreen(page, auth_service, on_login_success, on_back=None):

    # Identidade visual VECTRA
    BLACK = "#050505"
    WHITE = "#FFFFFF"
    GRAY = "#A0A0A0"
    YELLOW = "#FFD600"
    FACEBOOK_BLUE = "#1877F2"

    field_border = ft.UnderlineInputBorder()

    # Campo de e-mail
    email_input = ft.TextField(
        value="Saintpablo333@gmail.com",
        hint_text="Digite seu e-mail",
        width=320,
        height=48,
        color=WHITE,
        hint_style=ft.TextStyle(color="#777777"),
        bgcolor=BLACK,
        border=field_border,
        border_width=2,
        cursor_color=YELLOW,
        text_size=13,
    )

    # Campo de senha
    password_input = ft.TextField(
        value="Vectra777",
        hint_text="Digite sua senha",
        width=320,
        height=48,
        color=WHITE,
        hint_style=ft.TextStyle(color="#777777"),
        bgcolor=BLACK,
        border=field_border,
        border_width=2,
        cursor_color=YELLOW,
        password=True,
        can_reveal_password=True,
        text_size=13,
    )

    error_text = ft.Text(
        "",
        color="#FF5555",
        size=11,
        font_family="PressStart2P",
        text_align=ft.TextAlign.CENTER,
        visible=False,
    )

    status_text = ft.Text(
        "",
        color=GRAY,
        size=10,
        font_family="PressStart2P",
        text_align=ft.TextAlign.CENTER,
        visible=False,
    )

    def set_error(msg):
        error_text.value = msg
        error_text.visible = bool(msg)
        if msg:
            status_text.value = ""
            status_text.visible = False

    def set_status(msg):
        status_text.value = msg
        status_text.visible = bool(msg)
        if msg:
            error_text.value = ""
            error_text.visible = False

    # Autenticação
    def handle_login(e):
        email = email_input.value.strip()
        password = password_input.value.strip()

        if not email or not password:
            set_error("Preencha o e-mail e a senha.")
            page.update()
            return

        user = auth_service.authenticate(email, password)

        if user:
            set_error("")
            on_login_success(user)
        else:
            set_error("E-mail ou senha incorretos.")
            page.update()

    # Login social
    def handle_google(e):
        set_status("Login com Google ainda não configurado.")
        page.update()

    def handle_facebook(e):
        set_status("Login com Facebook ainda não configurado.")
        page.update()

    # Recuperação de senha
    def handle_forgot_password(e):
        set_status("Recuperação de senha ainda não implementada.")
        page.update()

    # Cadastro
    def handle_create_account(e):
        set_status("Cadastro de conta ainda não implementado.")
        page.update()

    arcade_shape = ft.RoundedRectangleBorder(radius=0)

    # Botão ENTRAR
    login_button = ft.Button(
        content=ft.Text(
            "ENTRAR",
            size=13,
            weight=ft.FontWeight.BOLD,
            color=BLACK,
            font_family="PressStart2P",
        ),
        width=320,
        height=48,
        bgcolor=YELLOW,
        style=ft.ButtonStyle(
            bgcolor={"": YELLOW, "hovered": "#FFE34D"},
            shape=arcade_shape,
            side=ft.BorderSide(2, YELLOW),
        ),
        on_click=handle_login,
    )

    # Botão Google
    google_button = ft.Button(
        content=ft.Row(
            controls=[
                ft.Text(
                    "G",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color="#4285F4",
                ),
                ft.Text(
                    "Continuar com Google",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color="#202124",
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=24,
        ),
        width=320,
        height=46,
        bgcolor="#FFFFFF",
        style=ft.ButtonStyle(shape=arcade_shape),
        on_click=handle_google,
    )

    # Botão Facebook
    facebook_button = ft.Button(
        content=ft.Row(
            controls=[
                ft.Text(
                    "f",
                    size=22,
                    weight=ft.FontWeight.BOLD,
                    color=WHITE,
                ),
                ft.Text(
                    "Continuar com Facebook",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=WHITE,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=24,
        ),
        width=320,
        height=46,
        bgcolor=FACEBOOK_BLUE,
        style=ft.ButtonStyle(shape=arcade_shape),
        on_click=handle_facebook,
    )

    # Tela de login
    return ft.Container(
        content=ft.Column(
            controls=[
                # Logo
                ft.Text(
                    "VECTRA",
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=YELLOW,
                    font_family="PressStart2P",
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text(
                    "SUA LOJA GAME",
                    size=10,
                    color=GRAY,
                    font_family="PressStart2P",
                    text_align=ft.TextAlign.CENTER,
                ),
                # E-mail
                ft.Column(
                    controls=[
                        ft.Text("E-mail", size=11, color=WHITE),
                        email_input,
                    ],
                    spacing=24,
                ),
                # Senha
                ft.Column(
                    controls=[
                        ft.Text("Senha", size=11, color=WHITE),
                        password_input,
                    ],
                    spacing=24,
                ),
                # Esqueci minha senha + 10 px até o botão ENTRAR
                ft.Column(
                    controls=[
                        ft.Container(
                            width=320,
                            content=ft.Row(
                                controls=[
                                    ft.TextButton(
                                        content=ft.Text(
                                            "Esqueci minha senha",
                                            size=11,
                                            color=YELLOW,
                                        ),
                                        on_click=handle_forgot_password,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.END,
                            ),
                        ),
                        ft.Container(height=10),
                        login_button,
                    ],
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                error_text,
                status_text,
                # Login social
                google_button,
                facebook_button,
                # Criar conta
                ft.Row(
                    controls=[
                        ft.Text(
                            "Ainda não tem conta?",
                            size=12,
                            color=GRAY,
                        ),
                        ft.TextButton(
                            content=ft.Text(
                                "Criar conta",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=YELLOW,
                            ),
                            on_click=handle_create_account,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=24,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=24,
            scroll=ft.ScrollMode.AUTO,
        ),
        bgcolor=BLACK,
        alignment=ft.Alignment(0, 0),
        expand=True,
        padding=24,
    )