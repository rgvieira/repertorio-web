import os
from database import limpar_tabela, inserir_musica

EXTENSOES = ('.pdf', '.mscz', '.mxl', '.musicxml', '.ly', '.txt')  # etc.

def escanear_pasta(root_path):
    """
    Percorre a estrutura: root_path > Gênero > Artista > arquivos PDF.
    Insere cada arquivo no banco de dados.
    """
    if not os.path.isdir(root_path):
        return False

    limpar_tabela()  # Começa do zero (pode ser alterado para update incremental)

    for genero in os.listdir(root_path):
        genero_path = os.path.join(root_path, genero)
        if not os.path.isdir(genero_path):
            continue
        for artista in os.listdir(genero_path):
            artista_path = os.path.join(genero_path, artista)
            if not os.path.isdir(artista_path):
                continue
            for arquivo in os.listdir(artista_path):
                if any(arquivo.lower().endswith(ext) for ext in EXTENSOES):
                    titulo = os.path.splitext(arquivo)[0]
                    caminho = os.path.join(artista_path, arquivo)
                    inserir_musica(genero, artista, titulo, caminho)
    return True
