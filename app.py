import ctypes
import os
import time
from ctypes import wintypes
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from threading import Event, Thread
import tkinter as tk
from tkinter import filedialog

import pystray
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageGrab, ImageTk
from pynput import keyboard

GWL_EXSTYLE = -20
WS_EX_APPWINDOW = 0x00040000
WS_EX_TOOLWINDOW = 0x00000080
SPI_GETWORKAREA = 0x0030
VK_LBUTTON = 0x01
VK_RBUTTON = 0x02

PASTA_FONTES = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
FONTE_LEVE = str(PASTA_FONTES / "segoeuil.ttf")
FONTE_NORMAL = str(PASTA_FONTES / "segoeui.ttf")
FONTE_NEGRITO = str(PASTA_FONTES / "segoeuib.ttf")

LARGURA = 228
ALTURA = 392
MARGEM_X = 60
MARGEM_Y = 12
BARRA_TITULO = 0
PASSOS = 12
DURACAO_MS = 180
DESLOCAMENTO = 30
RAIO = 40
ESCALA = 2
COR_CHAVE = (255, 0, 255)

LARANJA = (195, 68, 27)
CLARO = (228, 217, 210)
TEAL = (29, 140, 134)

ultimo_clique = 0
botao_hover = False
imagem_painel = None
fechando = False
dialogo_aberto = False

janela = tk.Tk()
janela.withdraw()
janela.overrideredirect(True)
janela.attributes("-toolwindow", True)
janela.title("Printy")
janela.configure(bg="#FF00FF")
janela.attributes("-transparentcolor", "#FF00FF")

pasta_downloads = Path.home() / "Downloads"
config_file = Path(os.environ["APPDATA"]) / "Printy" / "destino.txt"

if config_file.is_file():
    pasta_guardada = Path(config_file.read_text(encoding="utf-8").strip())
    if pasta_guardada.is_dir():
        pasta_downloads = pasta_guardada

imagem_icone = Image.open(Path(__file__).resolve().parent / "Logo.png").convert("RGBA").resize((64, 64))
pedido_sair = Event()
pedido_abrir = Event()


def misturar(origem, destino, t):
    return tuple(round(origem[i] + (destino[i] - origem[i]) * t) for i in range(3))


def cor_do_degrade(y, altura):
    t = 0 if altura <= 1 else y / (altura - 1)
    if t < 0.5:
        return misturar(LARANJA, CLARO, t / 0.5)
    return misturar(CLARO, TEAL, (t - 0.5) / 0.5)


@lru_cache(maxsize=None)
def fonte(nome, tamanho):
    try:
        return ImageFont.truetype(nome, tamanho)
    except OSError:
        return ImageFont.load_default()


def caixa_botao():
    return (36, ALTURA - 96, LARGURA - 36, ALTURA - 52)


def ponto_no_botao(x, y):
    esquerda, topo, direita, base = caixa_botao()
    return esquerda <= x <= direita and topo <= y <= base


def texto_no_centro(desenho, texto, y, tipo, fill, largura):
    caixa = desenho.textbbox((0, 0), texto, font=tipo)
    x = (largura - (caixa[2] - caixa[0])) / 2
    desenho.text((x, y), texto, font=tipo, fill=fill)


@lru_cache(maxsize=1)
def fundo_base():
    largura = LARGURA * ESCALA
    altura = ALTURA * ESCALA

    gradiente = Image.new("RGBA", (largura, altura))
    desenho_gradiente = ImageDraw.Draw(gradiente)
    for y in range(altura):
        desenho_gradiente.line(
            (0, y, largura, y),
            fill=cor_do_degrade(y, altura) + (255,),
        )

    vidro = (18 * ESCALA, 18 * ESCALA, largura - 18 * ESCALA, altura - 18 * ESCALA)
    mascara_vidro = Image.new("L", (largura, altura), 0)
    ImageDraw.Draw(mascara_vidro).rounded_rectangle(vidro, radius=30 * ESCALA, fill=255)
    desfocado = gradiente.filter(ImageFilter.GaussianBlur(22))
    base = Image.composite(desfocado, gradiente, mascara_vidro)

    leite = Image.new("RGBA", (largura, altura), (255, 255, 255, 0))
    ImageDraw.Draw(leite).rounded_rectangle(vidro, radius=30 * ESCALA, fill=(255, 255, 255, 92))
    base = Image.alpha_composite(base, leite)

    brilho = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho_brilho = ImageDraw.Draw(brilho)
    inicio = 18 * ESCALA
    fim = int(altura * 0.42)
    for y in range(inicio, fim):
        progresso = (y - inicio) / (fim - inicio)
        alfa = int(78 * (1 - progresso) ** 2)
        desenho_brilho.line((0, y, largura, y), fill=(255, 255, 255, alfa))
    brilho.putalpha(ImageChops.multiply(brilho.getchannel("A"), mascara_vidro))
    base = Image.alpha_composite(base, brilho)

    borda = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho_borda = ImageDraw.Draw(borda)
    desenho_borda.rounded_rectangle(
        (ESCALA, ESCALA, largura - ESCALA - 1, altura - ESCALA - 1),
        radius=(RAIO - 1) * ESCALA,
        outline=(255, 255, 255, 150),
        width=ESCALA,
    )
    desenho_borda.rounded_rectangle(
        vidro,
        radius=30 * ESCALA,
        outline=(255, 255, 255, 190),
        width=ESCALA,
    )
    return Image.alpha_composite(base, borda)


def compor_painel(nome_pasta, hover):
    largura = LARGURA * ESCALA
    base = fundo_base().copy()
    desenho = ImageDraw.Draw(base)

    texto_no_centro(
        desenho, "Printy", 58 * ESCALA,
        fonte(FONTE_LEVE, 34 * ESCALA),
        (28, 28, 28, 230), largura,
    )
    texto_no_centro(
        desenho, "Ctrl  +  K", 132 * ESCALA,
        fonte(FONTE_NEGRITO, 22 * ESCALA),
        (22, 22, 22, 240), largura,
    )
    texto_no_centro(
        desenho, "captura a tela", 172 * ESCALA,
        fonte(FONTE_NORMAL, 13 * ESCALA),
        (55, 68, 66, 220), largura,
    )
    texto_no_centro(
        desenho, "PASTA", 236 * ESCALA,
        fonte(FONTE_NORMAL, 10 * ESCALA),
        (70, 84, 82, 210), largura,
    )
    texto_no_centro(
        desenho, nome_pasta, 256 * ESCALA,
        fonte(FONTE_NEGRITO, 14 * ESCALA),
        (24, 24, 24, 235), largura,
    )

    esquerda, topo, direita, inferior = caixa_botao()
    caixa = (
        esquerda * ESCALA, topo * ESCALA,
        direita * ESCALA, inferior * ESCALA,
    )
    preenchimento = (255, 255, 255, 168) if hover else (255, 255, 255, 96)
    desenho.rounded_rectangle(caixa, radius=22 * ESCALA, fill=preenchimento)
    desenho.rounded_rectangle(
        caixa, radius=22 * ESCALA, outline=(255, 255, 255, 220), width=ESCALA,
    )
    desenho.text(
        ((esquerda + direita) / 2 * ESCALA, (topo + inferior) / 2 * ESCALA),
        "Escolher pasta",
        font=fonte(FONTE_NORMAL, 12 * ESCALA),
        fill=(20, 70, 66, 255),
        anchor="mm",
    )

    cor = base.resize((LARGURA, ALTURA), Image.Resampling.LANCZOS)
    mascara = Image.new("L", (LARGURA, ALTURA), 0)
    ImageDraw.Draw(mascara).rounded_rectangle(
        (0, 0, LARGURA - 1, ALTURA - 1), radius=RAIO, fill=255,
    )
    painel = Image.new("RGB", (LARGURA, ALTURA), COR_CHAVE)
    painel.paste(cor.convert("RGB"), (0, 0), mascara)
    return painel


def nome_da_pasta():
    nome = pasta_downloads.name
    if len(nome) > 24:
        return nome[:22] + "..."
    return nome


def atualizar_painel():
    global imagem_painel
    imagem_painel = ImageTk.PhotoImage(compor_painel(nome_da_pasta(), botao_hover))
    fundo.itemconfig(painel_id, image=imagem_painel)


def ao_mover_painel(evento):
    global botao_hover
    dentro = ponto_no_botao(evento.x, evento.y)
    if dentro != botao_hover:
        botao_hover = dentro
        atualizar_painel()
    fundo.configure(cursor="hand2" if dentro else "")


def ao_clicar_painel(evento):
    if ponto_no_botao(evento.x, evento.y):
        escolher_pasta()


def aplicar_regiao_redonda():
    janela.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(janela.winfo_id()) or janela.winfo_id()
    regiao = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, LARGURA + 1, ALTURA + 1, RAIO * 2, RAIO * 2)
    ctypes.windll.user32.SetWindowRgn(hwnd, regiao, True)


def posicionar_janela(deslocamento=0):
    area = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(area), 0)
    x = area.right - LARGURA - MARGEM_X
    y = area.bottom - ALTURA - BARRA_TITULO - MARGEM_Y + deslocamento
    janela.geometry(f"{LARGURA}x{ALTURA}+{x}+{y}")


def animar_entrada(passo=0):
    progresso = passo / PASSOS
    suave = 1 - (1 - progresso) ** 3
    janela.attributes("-alpha", suave)
    posicionar_janela(int(DESLOCAMENTO * (1 - suave)))
    if passo < PASSOS:
        janela.after(DURACAO_MS // PASSOS, animar_entrada, passo + 1)


def animar_saida(passo=0):
    global fechando
    progresso = passo / PASSOS
    suave = progresso ** 3
    janela.attributes("-alpha", 1 - suave)
    posicionar_janela(int(DESLOCAMENTO * suave))
    if passo < PASSOS:
        janela.after(DURACAO_MS // PASSOS, animar_saida, passo + 1)
    else:
        janela.withdraw()
        fechando = False


def esconder_da_barra_de_tarefas():
    janela.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(janela.winfo_id()) or janela.winfo_id()
    estilo = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    estilo = (estilo & ~WS_EX_APPWINDOW) | WS_EX_TOOLWINDOW
    ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, estilo)


def escolher_pasta():
    global pasta_downloads, dialogo_aberto, botao_hover
    dialogo_aberto = True
    escolhida = filedialog.askdirectory(initialdir=str(pasta_downloads))
    dialogo_aberto = False
    janela.focus_force()
    if escolhida:
        pasta_downloads = Path(escolhida)
        config_file.parent.mkdir(parents=True, exist_ok=True)
        config_file.write_text(str(pasta_downloads), encoding="utf-8")
        botao_hover = False
        atualizar_painel()


def clique_icone(icon, item):
    global ultimo_clique
    agora = time.monotonic()
    if agora - ultimo_clique < 0.5:
        ultimo_clique = 0
        pedido_abrir.set()
    else:
        ultimo_clique = agora


def solicitar_abertura(icon, item):
    pedido_abrir.set()


def solicitar_saida(icon, item):
    pedido_sair.set()


def botao_do_mouse_apertado():
    esquerdo = ctypes.windll.user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000
    direito = ctypes.windll.user32.GetAsyncKeyState(VK_RBUTTON) & 0x8000
    return bool(esquerdo or direito)


def vigiar_clique_fora():
    pronta = janela.state() == "normal" and not fechando and not dialogo_aberto
    if pronta and janela.attributes("-alpha") >= 0.99 and botao_do_mouse_apertado():
        ponto = wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(ponto))
        esquerda = janela.winfo_rootx()
        topo = janela.winfo_rooty()
        dentro = (esquerda <= ponto.x <= esquerda + janela.winfo_width()
                  and topo <= ponto.y <= topo + janela.winfo_height())
        if not dentro:
            fechar_janela()
    janela.after(20, vigiar_clique_fora)


def fechar_janela():
    global fechando
    if fechando or janela.state() != "normal":
        return
    fechando = True
    animar_saida()


def verificar_saida():
    if pedido_sair.is_set():
        janela.destroy()
    else:
        if pedido_abrir.is_set():
            pedido_abrir.clear()
            if janela.state() != "normal":
                janela.attributes("-alpha", 0)
                esconder_da_barra_de_tarefas()
                posicionar_janela(DESLOCAMENTO)
                aplicar_regiao_redonda()
                janela.deiconify()
                animar_entrada()
            janela.lift()
            janela.focus_force()

        janela.after(100, verificar_saida)


def avisar_atalho():
    tarefa = Thread(target=capturar, daemon=True)
    tarefa.start()


def capturar():
    imagem = ImageGrab.grab()
    agora = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    caminho_arquivo = pasta_downloads / f"captura_{agora}.png"
    with open(caminho_arquivo, "xb") as arquivo:
        imagem.save(arquivo, "PNG")
    print("Captura salva em", caminho_arquivo)


ouvinte = keyboard.GlobalHotKeys({"<ctrl>+k": avisar_atalho})
menu_icone = pystray.Menu(
    pystray.MenuItem("", clique_icone, default=True, visible=False),
    pystray.MenuItem("Abrir", solicitar_abertura),
    pystray.MenuItem("Sair", solicitar_saida),
)
icone = pystray.Icon("Printy", icon=imagem_icone, title="Printy", menu=menu_icone)

janela.geometry(f"{LARGURA}x{ALTURA}")
fundo = tk.Canvas(
    janela, width=LARGURA, height=ALTURA,
    highlightthickness=0, bd=0, bg="#FF00FF",
)
fundo.pack()
painel_id = fundo.create_image(0, 0, anchor="nw")
atualizar_painel()
fundo.bind("<Motion>", ao_mover_painel)
fundo.bind("<Button-1>", ao_clicar_painel)

ouvinte.start()
icone.run_detached()
verificar_saida()
vigiar_clique_fora()
janela.bind("<Escape>", lambda evento: fechar_janela())
janela.protocol("WM_DELETE_WINDOW", janela.withdraw)
janela.mainloop()
icone.stop()
ouvinte.stop()