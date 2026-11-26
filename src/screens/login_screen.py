import flet as ft


def LoginScreen(page, auth_service, on_login_success, on_back=None, on_create_account=None):

    # Identidade visual VECTRA
    BLACK = "#000000"
    WHITE = "#FFFFFF"
    GRAY = "#A0A0A0"
    YELLOW = "#FFD600"

    field_border = {
        ft.ControlState.DEFAULT: ft.UnderlineInputBorder(side=ft.BorderSide(width=1, color="#FFFFFF")),
        ft.ControlState.FOCUSED: ft.UnderlineInputBorder(side=ft.BorderSide(width=1, color="#FFFFFF")),
    }

    def make_password_toggle(field):
        def toggle_visibility(e):
            field.password = not field.password
            e.control.icon = (
                ft.Icons.VISIBILITY_OFF
                if not field.password
                else ft.Icons.VISIBILITY
            )
            field.update()
            e.control.update()

        return ft.IconButton(
            icon=ft.Icons.VISIBILITY,
            icon_color="#777777",
            icon_size=18,
            width=28,
            height=28,
            padding=0,
            style=ft.ButtonStyle(padding=0),
            on_click=toggle_visibility,
        )

    # Campo de e-mail
    email_input = ft.TextField(
        value="",
        hint_text="E-mail",
        width=320,
        height=48,
        color=WHITE,
        content_padding=ft.Padding.only(left=0, top=0, right=0, bottom=5),
        hint_style=ft.TextStyle(color="#777777"),
        bgcolor=BLACK,
        border=field_border,
        cursor_color=YELLOW,
        text_size=13,
    )

    # Campo de senha
    password_input = ft.TextField(
        value="",
        hint_text="Senha",
        width=320,
        height=48,
        color=WHITE,
        content_padding=ft.Padding.only(left=0, top=0, right=0, bottom=5),
        hint_style=ft.TextStyle(color="#777777"),
        bgcolor=BLACK,
        border=field_border,
        cursor_color=YELLOW,
        password=True,
        text_size=13,
    )
    password_input.suffix = make_password_toggle(password_input)

    error_text = ft.Text(
        "",
        color="#FF5555",
        size=11,
        text_align=ft.TextAlign.CENTER,
        visible=False,
    )

    status_text = ft.Text(
        "",
        color=WHITE,
        size=10,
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
        set_status("Login com Google ainda n\u00e3o configurado.")
        page.update()

    # Recuperação de senha
    def handle_forgot_password(e):
        set_status("Recupera\u00e7\u00e3o de senha ainda n\u00e3o implementada.")
        page.update()

    # Cadastro
    def handle_create_account(e):
        if on_create_account:
            on_create_account()

    arcade_shape = ft.RoundedRectangleBorder(radius=0)

    # Botão ENTRAR
    login_button = ft.Button(
        content=ft.Text(
            "ENTRAR",
            size=13,
            weight=ft.FontWeight.BOLD,
            color=BLACK,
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
            spacing=4,
        ),
        width=320,
        height=46,
        bgcolor="#FFFFFF",
        style=ft.ButtonStyle(shape=arcade_shape),
        on_click=handle_google,
    )

    # Tela de login
    return ft.Container(
        content=ft.Column(
            controls=[
                # Logo
                ft.Image(
                    src="Tipografia/image.png",
                    width=180,
                    height=60,
                    fit=ft.BoxFit.CONTAIN,
                ),
                # E-mail
                email_input,
                # Grupo da senha, recuperação e entrada
                ft.Column(
                    controls=[
                        # Senha
                        password_input,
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
                                login_button,
                            ],
                            spacing=10,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ],
                    spacing=10,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                error_text,
                status_text,
                # Login social
                google_button,
                # Criar conta
                ft.Row(
                    controls=[
                        ft.Text(
                            "Ainda n\u00e3o tem conta?",
                            size=12,
                            color="#BDBDBD",
                        ),
                        ft.TextButton(
                            content=ft.Text(
                                "Crie uma conta",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=YELLOW,
                            ),
                            on_click=handle_create_account,
                            style=ft.ButtonStyle(padding=0),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=4,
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



