"""
Tela de Abertura / Boas-vindas (WelcomeScreen)
Fundo espacial retrô em tela cheia (GIF), logo VECTRA e botão INICIAR.
"""

from typing import Callable, Optional
import flet as ft


def WelcomeScreen(
    page: ft.Page,
    on_get_started: Optional[Callable] = None,
) -> ft.Stack:
  """Exibe o GIF de fundo com a identidade da VECTRA e o botão INICIAR."""
  imagem_fundo = "Vectra video/asteroids_vectra_arcade.gif"
  imagem_tipografia = "Tipografia/image.png"

  def handle_click(e):
    if on_get_started:
      on_get_started()

  button_content = ft.Text(
      "INICIAR",
      size=14,
      weight=ft.FontWeight.BOLD,
      color="#0B0F19",
      font_family="PressStart2P",
  )

  btn = ft.Container(
      content=ft.Stack(
          controls=[
              ft.Image(
                  src="Botão/botao_pixelado.png",
                  width=240,
                  height=58,
                  fit=ft.BoxFit.FILL,
              ),
              ft.Container(
                  content=button_content,
                  width=240,
                  height=58,
                  alignment=ft.Alignment(0, 0),
              ),
          ],
          alignment=ft.Alignment(0, 0),
      ),
      width=240,
      height=58,
      alignment=ft.Alignment(0, 0),
      on_click=handle_click,
  )

  conteudo_frente = ft.Container(
      content=ft.Column(
          [
              ft.Image(
                  src=imagem_tipografia,
                  width=340,
                  height=90,
                  fit=ft.BoxFit.CONTAIN,
              ),
              ft.Text(
                  "SUA LOJA GAME.",
                  size=12,
                  color="#E2E8F0",
                  font_family="MontserratSemiBold",
              ),
              ft.Container(height=12),
              btn,
          ],
          alignment=ft.MainAxisAlignment.CENTER,
          horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          spacing=8,
      ),
      alignment=ft.Alignment(0, 0),
      expand=True,
  )

  return ft.Stack(
      controls=[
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
          ft.Container(
              bgcolor="#000000",
              opacity=0.35,
              width=float("inf"),
              height=float("inf"),
          ),
          conteudo_frente,
      ],
      alignment=ft.Alignment(0, 0),
      expand=True,
  )
