import os
import shutil
import subprocess  # <-- adicione esta linha
from fastapi import FastAPI, Request, Form, HTTPException, File, UploadFile
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import database as db
from config import ConfigManager

import scanner
import utils

app = FastAPI()


# Crie uma instância global (ou dentro de cada função)
config_manager = ConfigManager()

# Monta diretórios estáticos e de templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Rota principal - lista de músicas


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, busca: str = "", genero: str = ""):
    # Busca todos os gêneros para preencher o select
    # Se não veio nenhum parâmetro, assume "Bolero" e o primeiro gênero da lista
    if busca == "" and genero == "":
        busca = "Bolero"
        # Primeiro obtém a lista de gêneros (chamando a função que você criou)
        generos = db.listar_generos()  # ajuste o nome do módulo se necessário
        genero = generos[0] if generos else ""
    generos = db.listar_generos()  # nova função
    # Define o gênero padrão (primeiro da lista) se não for passado
    genero_selecionado = genero if genero else (generos[0] if generos else "")
    musicas = db.listar_musicas(filtro=busca, genero=genero_selecionado)

    return templates.TemplateResponse("index.html", {
        "request": request,
        "musicas": musicas,
        "busca": busca,
        "generos": generos,
        "genero_selecionado": genero_selecionado
    })

# Rota para abrir o visualizador do PDF


@app.get("/pdf/{caminho:path}")
async def visualizar_pdf(caminho: str):
    import urllib.parse
    caminho_real = urllib.parse.unquote(caminho)
    # Validação de segurança: verificar se o arquivo está dentro da pasta raiz configurada
    root = config_manager.get('root_path', '')
    if not caminho_real.startswith(root):
        raise HTTPException(status_code=403, detail="Acesso negado")
    if not os.path.exists(caminho_real):
        raise HTTPException(status_code=404, detail="Arquivo não encontrado")
    return FileResponse(caminho_real)

# Rota para servir a página do visualizador com anotações


@app.get("/viewer", response_class=HTMLResponse)
async def viewer(request: Request, arquivo: str, titulo: str):
    # Passa o caminho do PDF para o template, que carregará o PDF.js
    return templates.TemplateResponse("viewer.html", {
        "request": request,
        "arquivo": arquivo,
        "titulo": titulo
    })

# Rota para salvar anotações (exemplo)


@app.post("/salvar_anotacoes")
async def salvar_anotacoes(dados: dict):
    # dados: { "arquivo": "caminho", "anotacoes": [...] }
    # Salvar em um arquivo JSON ou no banco
    # Por enquanto, apenas imprime
    print("Anotações recebidas:", dados)
    return {"status": "ok"}

# Rota de configuração


@app.get("/config", response_class=HTMLResponse)
async def config_page(request: Request):
    root_path = config_manager.get('root_path', '')
    return templates.TemplateResponse("config.html", {
        "request": request,
        "root_path": root_path
    })


@app.post("/config/salvar", response_class=HTMLResponse)
async def config_salvar(root_path: str = Form(...)):
    print(f"[SALVAR] Recebido: {repr(root_path)}")
    if os.path.isdir(root_path):
        print("[SALVAR] Diretório existe")
        config_manager.set('root_path', root_path)
        print(f"[SALVAR] Config salvo: {config_manager.config}")
        try:
            scanner.escanear_pasta(root_path)
            mensagem = "Pasta salva e escaneada com sucesso!"
        except Exception as e:
            mensagem = f"Pasta salva, mas erro ao escanear: {e}"
    else:
        print("[SALVAR] Diretório NÃO existe")
        mensagem = "Caminho inválido. Digite um caminho de pasta existente."
    return f'<div class="mensagem">{mensagem}</div>'


@app.post("/config/reescanear", response_class=HTMLResponse)
async def config_reescanear():
    root = config_manager.get('root_path')
    print(f"[REESCANEAR] root = {repr(root)}")
    if root and os.path.isdir(root):
        print("[REESCANEAR] Diretório existe, escaneando...")
        try:
            scanner.escanear_pasta(root)
            mensagem = "Reescaneamento concluído com sucesso!"
        except Exception as e:
            mensagem = f"Erro ao reescanear: {e}"
    else:
        mensagem = "Pasta raiz inválida. Defina uma pasta primeiro."
    return f'<div class="mensagem">{mensagem}</div>'


@app.get("/config/picker", response_class=HTMLResponse)
async def config_picker():
    """
    Abre um seletor de pasta nativo via zenity e retorna o caminho escolhido.
    """
    try:
        # Executa zenity para selecionar pasta
        result = subprocess.run(
            ['zenity', '--file-selection', '--directory'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            caminho = result.stdout.strip()
            # Retorna o campo input atualizado com o novo caminho
            return f'<input type="text" id="root_path_input" name="root_path" value="{caminho}" size="50">'
        else:
            # Usuário cancelou, não altera nada
            return ""
    except FileNotFoundError:
        # Zenity não instalado
        return '<div class="mensagem">Zenity não instalado. Use digitação manual ou instale: sudo apt install zenity</div>'
    except Exception as e:
        return f'<div class="mensagem">Erro: {str(e)}</div>'


@app.post("/config/upload")
async def config_upload(file: UploadFile = File(...)):
    # Salva o arquivo temporariamente
    temp_path = f"/tmp/{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Obtém o diretório do arquivo
    pasta_raiz = os.path.dirname(os.path.abspath(temp_path))

    # Remove o arquivo temporário
    os.remove(temp_path)

    # Salva no config e escaneia
    config_manager.set('root_path', pasta_raiz)

    try:
        scanner.escanear_pasta(pasta_raiz)
        return {"status": "ok", "message": f"Pasta definida: {pasta_raiz}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# Rota para buscar letra (redireciona para utils)


@app.get("/letra")
async def letra(titulo: str, artista: str):
    url = utils.buscar_letra(titulo, artista)
    return RedirectResponse(url)


@app.get("/video")
async def video(titulo: str, artista: str):
    url = utils.buscar_video(titulo, artista)
    return RedirectResponse(url)

# Rota para download do arquivo (substitui a antiga "editar")


@app.get("/download/{caminho:path}")
async def download_arquivo(caminho: str):
    # Validação básica: verificar se o arquivo existe e está dentro da pasta raiz (segurança)
    import os
    import urllib.parse
    caminho_real = urllib.parse.unquote(caminho)
    if not os.path.exists(caminho_real):
        raise HTTPException(status_code=404, detail="Arquivo não encontrado")
    return FileResponse(caminho_real, filename=os.path.basename(caminho_real))

if __name__ == "__main__":
    import uvicorn
    db.init_db()  # garante que a tabela existe
    uvicorn.run(app, host="127.0.0.1", port=8000)
