import os
import webbrowser
from kivy.graphics import Color, Line, Rectangle
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivy.graphics.texture import Texture
from kivy.core.window import Window
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.appbar import MDTopAppBar
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDButton, MDButtonText, MDIconButton
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.textfield import MDTextField
from kivymd.uix.scrollview import MDScrollView

# Import dos nossos módulos
import database as db
import config as cfg
import scanner
import utils

# -----------------------------
# Widget para cada página do PDF
# -----------------------------


class PDFPageWidget(Widget):
    # (igual ao anterior, sem alterações)
    def __init__(self, pixmap, page_number, app, **kwargs):
        super().__init__(**kwargs)
        self.page_number = page_number
        self.app = app
        texture = Texture.create(size=(pixmap.width, pixmap.height))
        texture.blit_buffer(pixmap.samples)
        self.img = Image(texture=texture, size_hint_y=None,
                         height=pixmap.height)
        self.add_widget(self.img)
        self.lines = []
        self.highlights = []
        self.start_pos = None

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        if self.app.current_tool == "pen":
            with self.canvas:
                Color(*self.app.current_color)
                touch.ud['line'] = Line(
                    points=(touch.x, touch.y), width=self.app.current_width)
                self.lines.append(
                    (touch.ud['line'], self.app.current_color, self.app.current_width))
        elif self.app.current_tool == "highlight":
            self.start_pos = (touch.x, touch.y)
        return True

    def on_touch_move(self, touch):
        if self.app.current_tool == "pen" and 'line' in touch.ud:
            touch.ud['line'].points += [touch.x, touch.y]
        return True

    def on_touch_up(self, touch):
        if self.app.current_tool == "highlight" and self.start_pos:
            x1, y1 = self.start_pos
            x2, y2 = touch.x, touch.y
            with self.canvas:
                Color(*self.app.current_color, 0.3)
                rect = Rectangle(pos=(min(x1, x2), min(y1, y2)),
                                 size=(abs(x2-x1), abs(y2-y1)))
                self.highlights.append(
                    (rect, (min(x1, x2), min(y1, y2), abs(x2-x1), abs(y2-y1))))
            self.start_pos = None

    def apagar_tudo(self):
        for line, _, _ in self.lines:
            self.canvas.remove(line)
        for rect, _ in self.highlights:
            self.canvas.remove(rect)
        self.lines.clear()
        self.highlights.clear()

# -----------------------------
# Tela Inicial (com dados do banco)
# -----------------------------


class TelaInicial(MDScreen):
    def __init__(self, app, **kwargs):
        kwargs["name"] = "tela_inicial"
        super().__init__(**kwargs)
        self.app = app
        self.dados = []

        layout = MDBoxLayout(orientation="vertical")

        # Barra superior
        toolbar = MDTopAppBar()
        toolbar.title = "Repertório"
        toolbar.specific_text_color = (1, 1, 1, 1)      # texto branco
        toolbar.specific_icon_color = (1, 1, 1, 1)      # ícones brancos
        toolbar.md_bg_color = self.app.theme_cls.primaryColor  # azul do tema
        toolbar.size_hint_y = None
        toolbar.height = "56dp"
        # toolbar.right_action_items = [["cog", lambda x: self.abrir_config()]]
        toolbar.right_action_items = [
            ["menu", lambda x: print("Ícone clicado!")]]
        layout.add_widget(toolbar)
        print("Toolbar criada, título:", toolbar.title)
        print("Toolbar cor:", toolbar.md_bg_color)
        # Campo de busca
        self.search_field = MDTextField(
            hint_text="Buscar por título, artista ou gênero",
            size_hint_x=1,
            pos_hint={"center_x": 0.5},
        )
        self.search_field.bind(text=self.on_search)
        layout.add_widget(self.search_field)

        # Cabeçalho da tabela
        cabecalho = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=30,
            md_bg_color=self.app.theme_cls.primaryColor,
            padding=5,
        )
        cabecalho.add_widget(
            MDLabel(text="Gênero", halign="left", size_hint_x=0.15))
        cabecalho.add_widget(
            MDLabel(text="Artista", halign="left", size_hint_x=0.2))
        cabecalho.add_widget(
            MDLabel(text="Título", halign="left", size_hint_x=0.35))
        layout.add_widget(cabecalho)

        # Área rolável para as linhas
        self.scroll = MDScrollView()
        self.linhas_layout = MDBoxLayout(
            orientation="vertical", size_hint_y=None)
        self.linhas_layout.bind(
            minimum_height=self.linhas_layout.setter("height"))
        self.scroll.add_widget(self.linhas_layout)
        layout.add_widget(self.scroll)

        self.add_widget(layout)

    def abrir_config(self):
        self.app.sm.current = "tela_config"

    def carregar_dados(self):
        self.dados = db.listar_musicas()
        self.exibir_linhas(self.dados)

    def exibir_linhas(self, dados):
        self.linhas_layout.clear_widgets()
        for item in dados:
            genero, artista, titulo, caminho = item
            linha = MDBoxLayout(orientation="horizontal",
                                size_hint_y=None, height=40, padding=2)
            linha.add_widget(
                MDLabel(text=genero, halign="left", size_hint_x=0.15))
            linha.add_widget(
                MDLabel(text=artista, halign="left", size_hint_x=0.2))
            linha.add_widget(
                MDLabel(text=titulo, halign="left", size_hint_x=0.35))

            # Container para ícones, alinhado à direita
            acoes = MDBoxLayout(orientation="horizontal",
                                size_hint_x=0.3, spacing=2)
            acoes.add_widget(MDBoxLayout())  # espaçador à esquerda

            btn_partitura = MDIconButton(
                icon="file-music",
                on_release=lambda x, arq=caminho, tit=titulo: self.app.abrir_pdf(
                    arq, tit)
            )
            acoes.add_widget(btn_partitura)

            btn_letra = MDIconButton(
                icon="text",
                on_release=lambda x, tit=titulo, art=artista: self.app.buscar_letra(
                    tit, art)
            )
            acoes.add_widget(btn_letra)

            btn_video = MDIconButton(
                icon="video",
                on_release=lambda x, tit=titulo, art=artista: self.app.buscar_video(
                    tit, art)
            )
            acoes.add_widget(btn_video)

            btn_editar = MDIconButton(
                icon="pencil",
                on_release=lambda x, arq=caminho: self.app.editar_arquivo(arq)
            )
            acoes.add_widget(btn_editar)

            linha.add_widget(acoes)
            self.linhas_layout.add_widget(linha)

    def on_search(self, instance, value):
        if not hasattr(self, "dados"):
            return
        filtrados = db.listar_musicas(filtro=value)
        self.exibir_linhas(filtrados)
# -----------------------------
# Tela de Configuração
# -----------------------------


class TelaConfig(MDScreen):
    def __init__(self, app, **kwargs):
        kwargs["name"] = "tela_config"
        super().__init__(**kwargs)
        self.app = app
        self.config = cfg.load_config()

        layout = MDBoxLayout(orientation="vertical")

        # Barra superior com botão de voltar
        toolbar = MDTopAppBar()
        toolbar.title = "Configurações"
        toolbar.left_action_items = [["arrow-left", lambda x: self.voltar()]]
        layout.add_widget(toolbar)

        # Área de conteúdo
        content = MDBoxLayout(orientation="vertical", padding=20, spacing=10)

        # Label com o caminho atual
        self.lbl_caminho = MDLabel(
            text=f"Pasta raiz: {self.config.get('root_path', 'Não definida')}",
            halign="left",
            size_hint_y=None,
            height=40
        )
        content.add_widget(self.lbl_caminho)

        # Botão para selecionar pasta
        btn_selecionar = MDButton(
            MDButtonText(text="Selecionar Pasta"),
            on_release=self.abrir_seletor,
            style="elevated",
            size_hint=(1, None),
            height=50
        )
        content.add_widget(btn_selecionar)

        # Botão para reescanear (útil se a pasta já estiver definida)
        btn_reescanear = MDButton(
            MDButtonText(text="Reescanear Pasta"),
            on_release=self.reescanear,
            style="elevated",
            size_hint=(1, None),
            height=50
        )
        content.add_widget(btn_reescanear)

        layout.add_widget(content)
        self.add_widget(layout)

    def voltar(self):
        self.app.sm.current = "tela_inicial"
        # Ao voltar, recarrega os dados da tela inicial (caso tenha mudado)
        self.app.tela_inicial.carregar_dados()

    def abrir_seletor(self, *args):
        """Abre um FileChooser para selecionar a pasta raiz."""
        # Cria um popup com FileChooser
        content = MDBoxLayout(orientation="vertical", spacing=10)
        filechooser = FileChooserListView(
            path=os.path.expanduser("~"), dirselect=True)
        content.add_widget(filechooser)

        botoes = MDBoxLayout(orientation="horizontal",
                             size_hint_y=None, height=50, spacing=10)
        btn_ok = MDButton(
            MDButtonText(text="OK"),
            on_release=lambda x: self.selecionar_pasta(filechooser.path)
        )
        btn_cancel = MDButton(
            MDButtonText(text="Cancelar"),
            on_release=lambda x: popup.dismiss()
        )
        botoes.add_widget(btn_ok)
        botoes.add_widget(btn_cancel)
        content.add_widget(botoes)

        popup = Popup(title="Selecione a pasta raiz",
                      content=content, size_hint=(0.9, 0.9))
        filechooser.bind(on_path=lambda *a: None)  # evita warning
        btn_ok.bind(on_release=lambda x: popup.dismiss())
        btn_cancel.bind(on_release=lambda x: popup.dismiss())
        popup.open()

    def selecionar_pasta(self, caminho):
        """Salva o caminho no config e escaneia a pasta."""
        self.config['root_path'] = caminho
        cfg.save_config(self.config)
        self.lbl_caminho.text = f"Pasta raiz: {caminho}"
        # Escaneia e popula o banco
        self.escanear_pasta(caminho)

    def reescanear(self, *args):
        caminho = self.config.get('root_path')
        if caminho and os.path.isdir(caminho):
            self.escanear_pasta(caminho)
        else:
            self.lbl_caminho.text = "Pasta inválida. Selecione novamente."

    def escanear_pasta(self, caminho):
        """Executa o scanner e depois atualiza a mensagem."""
        try:
            scanner.escanear_pasta(caminho)
            self.lbl_caminho.text += " (escaneado com sucesso)"
        except Exception as e:
            self.lbl_caminho.text = f"Erro ao escanear: {e}"

# -----------------------------
# Tela de Detalhes (PDF) – sem alterações significativas
# -----------------------------


class TelaDetalhes(MDScreen):
    # (igual ao anterior, apenas ajuste no abrir_pdf para usar utils)
    def __init__(self, app, **kwargs):
        kwargs["name"] = "tela_detalhes"
        super().__init__(**kwargs)
        self.app = app
        self.arquivo = None
        self.titulo = None
        self.doc = None
        self.page_widgets = []

        layout = MDBoxLayout(orientation="vertical")

        # Barra superior com botão de voltar
        self.toolbar = MDTopAppBar()
        self.toolbar.title = "Detalhes da Partitura"
        self.toolbar.left_action_items = [
            ["arrow-left", lambda x: self.voltar()]]
        layout.add_widget(self.toolbar)

        self.label = MDLabel(text="", halign="center",
                             theme_text_color="Primary")
        layout.add_widget(self.label)

        self.scroll = MDScrollView()
        self.pdf_layout = MDBoxLayout(orientation="vertical", size_hint_y=None)
        self.pdf_layout.bind(minimum_height=self.pdf_layout.setter("height"))
        self.scroll.add_widget(self.pdf_layout)
        layout.add_widget(self.scroll)

        # Barra de ferramentas
        ferramentas = MDBoxLayout(
            orientation="horizontal", spacing=10, size_hint_y=None, height=50)
        btn_pen = MDButton(
            MDButtonText(text="Caneta"),
            on_release=lambda x: self.app.set_tool("pen"),
            style="elevated"
        )
        ferramentas.add_widget(btn_pen)

        btn_high = MDButton(
            MDButtonText(text="Marca-texto"),
            on_release=lambda x: self.app.set_tool("highlight"),
            style="elevated"
        )
        ferramentas.add_widget(btn_high)

        btn_clear = MDButton(
            MDButtonText(text="Limpar Tudo"),
            on_release=lambda x: self.apagar_tudo(),
            style="elevated"
        )
        ferramentas.add_widget(btn_clear)

        layout.add_widget(ferramentas)

        self.btn_salvar = MDButton(
            MDButtonText(text="Salvar Marcações"),
            on_release=lambda x: self.salvar_pdf(),
            style="elevated",
            pos_hint={"center_x": 0.5}
        )
        layout.add_widget(self.btn_salvar)

        self.add_widget(layout)

    def voltar(self):
        self.app.sm.current = "tela_inicial"

    def apagar_tudo(self):
        for widget in self.page_widgets:
            widget.apagar_tudo()

    def carregar_partitura(self, arquivo, titulo):
        self.arquivo = arquivo
        self.titulo = titulo
        self.label.text = f"Título: {titulo}"
        self.exibir_pdf()

    def exibir_pdf(self):
        self.pdf_layout.clear_widgets()
        self.page_widgets.clear()
        if not os.path.exists(self.arquivo):
            self.label.text = f"Arquivo não encontrado:\n{self.arquivo}"
            return
        try:
            import fitz
            self.doc = fitz.open(self.arquivo)
        except Exception as e:
            self.label.text = f"Erro ao abrir PDF:\n{str(e)}"
            return

        for i, page in enumerate(self.doc):
            pix = page.get_pixmap()
            widget = PDFPageWidget(pix, i, self.app)
            self.pdf_layout.add_widget(widget)
            self.page_widgets.append(widget)

    def salvar_pdf(self):
        self.app.salvar_pdf()

# -----------------------------
# Classe principal do aplicativo
# -----------------------------


class MeuApp(MDApp):
    def __init__(self, **kwargs):
        from kivy.core.window import Window

        Window.set_icon('assets/icon.png')
        Window.title = "Repertório"
        super().__init__(**kwargs)
        self.current_tool = "pen"
        self.current_color = (0, 0, 1, 1)
        self.current_width = 2
        # Inicializa o banco de dados (cria tabela se não existir)
        db.init_db()

    def build(self):
        from kivy.core.window import Window

        Window.set_icon('assets/icon.png')
        Window.title = "Repertório"
        print("Título da janela definido para:", Window.title)  # debug
        self.theme_cls.primary_palette = "Blue"
        self.sm = MDScreenManager()

        self.tela_inicial = TelaInicial(app=self)
        self.tela_config = TelaConfig(app=self)
        self.tela_detalhes = TelaDetalhes(app=self)

        self.sm.add_widget(self.tela_inicial)
        self.sm.add_widget(self.tela_config)
        self.sm.add_widget(self.tela_detalhes)

        # Carrega os dados do banco na tela inicial
        self.tela_inicial.carregar_dados()

        return self.sm

    # Métodos de ação que utilizam utils
    def abrir_pdf(self, arquivo, titulo):
        """Abre o PDF na tela de detalhes."""
        self.tela_detalhes.carregar_partitura(arquivo, titulo)
        self.sm.current = "tela_detalhes"

    def buscar_letra(self, titulo, artista):
        utils.buscar_letra(titulo, artista)

    def buscar_video(self, titulo, artista):
        utils.buscar_video(titulo, artista)

    def editar_arquivo(self, caminho):
        utils.editar_arquivo(caminho)

    def set_tool(self, tool):
        self.current_tool = tool

    def salvar_pdf(self):
        print("Função salvar_pdf chamada. Implemente a lógica de salvamento.")


# -----------------------------
# Ponto de entrada
# -----------------------------
if __name__ == "__main__":
    MeuApp().run()
