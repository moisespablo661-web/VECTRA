import flet as ft


def RegisterScreen(page, on_back=None):

    BLACK = "#000000"
    WHITE = "#FFFFFF"
    GRAY = "#A0A0A0"
    YELLOW = "#FFD600"

    field_border = {
        ft.ControlState.DEFAULT: ft.UnderlineInputBorder(
            side=ft.BorderSide(width=1, color=WHITE)
        ),
        ft.ControlState.FOCUSED: ft.UnderlineInputBorder(
            side=ft.BorderSide(width=1, color=WHITE)
        ),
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

    def create_field(hint, password=False):
        tf = ft.TextField(
            value="",
            hint_text=hint,
            width=320,
            height=52,
            color=WHITE,
            content_padding=ft.Padding.only(left=0, top=12, right=0, bottom=12),
            hint_style=ft.TextStyle(color="#777777"),
            bgcolor=BLACK,
            border=field_border,
            cursor_color=YELLOW,
            password=password,
            text_size=13,
        )
        if password:
            tf.suffix = make_password_toggle(tf)
        return tf

    name_input = create_field("Nome completo")

    email_input = create_field("E-mail")

    password_input = create_field("Senha", password=True)

    confirm_password_input = create_field(
        "Confirmar senha", password=True
    )

    message_text = ft.Text(
        "",
        size=11,
        text_align=ft.TextAlign.CENTER,
        visible=False,
    )

    def show_message(message, color):
        message_text.value = message
        message_text.color = color
        message_text.visible = True
        page.update()

    def handle_register(e):
        name = name_input.value.strip()
        email = email_input.value.strip()
        password = password_input.value
        confirmation = confirm_password_input.value

        if not name or not email or not password or not confirmation:
            show_message("Preencha todos os campos.", "#FF5555")
            return

        if "@" not in email or "." not in email.split("@")[-1]:
            show_message("Digite um e-mail válido.", "#FF5555")
            return

        if password != confirmation:
            show_message("As senhas não coincidem.", "#FF5555")
            return

        show_message(
            "Cadastro demonstrativo concluído!",
            "#66DD88",
        )

    title = ft.Text(
        "CRIAR CONTA",
        size=18,
        weight=ft.FontWeight.BOLD,
        color=YELLOW,
    )

    register_button = ft.Button(
        content=ft.Text(
            "CRIAR CONTA",
            size=13,
            weight=ft.FontWeight.BOLD,
            color=BLACK,
        ),
        width=320,
        height=52,
        bgcolor=YELLOW,
        style=ft.ButtonStyle(
            bgcolor={"": YELLOW, "hovered": "#FFE34D"},
            shape=ft.RoundedRectangleBorder(radius=0),
            side=ft.BorderSide(2, YELLOW),
        ),
        on_click=handle_register,
    )

    return ft.Container(
        content=ft.Column(
            controls=[
                title,
                ft.Column(
                    controls=[
                        name_input,
                        email_input,
                        password_input,
                        confirm_password_input,
                    ],
                    spacing=16,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                message_text,
                register_button,
                ft.Row(
                    controls=[
                        ft.Text(
                            "Já tem uma conta?",
                            size=12,
                            color="#BDBDBD",
                        ),
                        ft.TextButton(
                            content=ft.Text(
                                "Entrar",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=YELLOW,
                            ),
                            on_click=lambda e: on_back() if on_back else None,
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











