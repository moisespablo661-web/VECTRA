"""
Tela de Abertura / Boas-vindas (WelcomeScreen)
Fundo espacial retrô em tela cheia, logo VECTRA com transparência nativa
e botão INICIAR amarelo estilo arcade com texto preto em Press Start 2P.
"""

from typing import Callable, Optional
import flet as ft


def WelcomeScreen(
    page: ft.Page, on_get_started: Optional[Callable] = None
) -> ft.Stack:
  """Cria e retorna o componente da tela inicial de boas-vindas."""
  imagem_fundo = "dd79ce95-3e89-42ed-a197-2d24efb12532.png"
  imagem_tipografia = "image.png"

  def handle_click(e):
    if on_get_started:
      on_get_started()

  # Texto INICIAR preto com a fonte PressStart2P
  button_content = ft.Text(
      "INICIAR",
      size=14,
      weight=ft.FontWeight.BOLD,
      color="#0B0F19",
      font_family="PressStart2P",
  )

  button_style = ft.ButtonStyle(
      bgcolor={"": "#FFD600", "hovered": "#FFE34D"},
      color={"": "#0B0F19"},
      padding=ft.Padding.symmetric(horizontal=24, vertical=16),
      shape=ft.RoundedRectangleBorder(radius=0),
      side=ft.BorderSide(2, "#0B0F19"),
      shadow_color="#FFD600",
      elevation=4,
  )

  if hasattr(ft, "Button"):
    btn = ft.Button(
        content=button_content,
        on_click=handle_click,
        bgcolor="#FFD600",
        color="#0B0F19",
        width=240,
        height=58,
        style=button_style,
    )
  else:
    btn = ft.ElevatedButton(
        content=button_content,
        on_click=handle_click,
        bgcolor="#FFD600",
        color="#0B0F19",
        width=240,
        height=58,
        style=button_style,
    )

  conteudo_frente = ft.Container(
      content=ft.Column(
          [
              # Logo VECTRA com transparência real
              ft.Image(
                  src=imagem_tipografia,
                  width=340,
                  height=110,
                  fit=ft.BoxFit.CONTAIN,
              ),
              ft.Text(
                  "SUA LOJA GAME",
                  size=12,
                  color="#E2E8F0",
              ),
              ft.Container(height=28),
              btn,
          ],
          alignment=ft.MainAxisAlignment.CENTER,
          horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          spacing=12,
      ),
      alignment=ft.Alignment(0, 0),
      expand=True,
  )

  return ft.Stack(
      controls=[
          # Camada 1: Fundo espacial de Asteroids em tela cheia
          ft.Container(
              content=ft.Image(
                  src=imagem_fundo,
                  fit=ft.BoxFit.COVER,
                  width=float("inf"),
                  height=float("inf"),
              ),
              width=float("inf"),
              height=float("inf"),
          ),
          # Camada 2: Película escura leve para dar leitura ao conteúdo
          ft.Container(
              bgcolor="#0B0F19",
              opacity=0.35,
              width=float("inf"),
              height=float("inf"),
          ),
          # Camada 3: Conteúdo centralizado na frente
          conteudo_frente,
      ],
      alignment=ft.Alignment(0, 0),
      expand=True,
  )