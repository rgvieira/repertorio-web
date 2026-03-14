import os
import shutil
import subprocess
import json
from fastapi import FastAPI, Request, Form, HTTPException, File, UploadFile
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import database as db
from config import ConfigManager
from werkzeug.utils import secure_filename
import scanner
import utils
from typing import List

app = FastAPI()


# Crie uma instância global (ou dentro de cada função)
config_manager = ConfigManager()

# Monta diretórios estáticos e de templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
async def startup():
    db.init_db()  # Isso criará as tabelas e populará gêneros
# Rota principal - lista de músicas


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, busca: str = "", genero: str = ""):
    print(f"DEBUG: busca={busca}, genero={genero}")
    generos = db.listar_generos()
    # Se não veio parâmetro de gênero, usa o primeiro da lista
    if genero == "" and generos:
        genero = generos[0]
    # Se busca veio vazia, mantém vazia (não força "Bolero")
    musicas = db.listar_musicas(filtro=busca, genero=genero)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "musicas": musicas,
        "busca": busca,
        "generos": generos,
        "genero_selecionado": genero
    })


@app.get("/anotacoes/{arquivo:path}")
async def get_anotacoes(arquivo: str):
    # Extrai apenas o nome do arquivo (ignora diretórios)
    nome_base = os.path.basename(arquivo)
    # Cria um nome seguro para o arquivo de anotações
    nome_anotacoes = secure_filename(nome_base) + '.json'
    caminho_anotacoes = os.path.join('anotacoes', nome_anotacoes)

    try:
        with open(caminho_anotacoes, 'r', encoding='utf-8') as f:
            anotacoes = json.load(f)
        return JSONResponse(content=anotacoes)
    except FileNotFoundError:
        return JSONResponse(content=[])  # retorna lista vazia se não existir
    except Exception as e:
        return JSONResponse(content={'erro': str(e)}, status_code=500)


@app.post("/salvar_anotacoes")
async def salvar_anotacoes(dados: dict):
    # Espera-se que dados tenha as chaves 'arquivo' e 'anotacoes'
    arquivo = dados.get('arquivo')
    anotacoes = dados.get('anotacoes', [])

    # Validação básica
    if not arquivo:
        raise HTTPException(status_code=400, detail="Arquivo não especificado")

    # Extrai nome base e salva como JSON
    nome_base = os.path.basename(arquivo)
    nome_anotacoes = secure_filename(nome_base) + '.json'
    caminho_anotacoes = os.path.join('anotacoes', nome_anotacoes)

    # Garante que o diretório existe
    os.makedirs('anotacoes', exist_ok=True)

    try:
        with open(caminho_anotacoes, 'w', encoding='utf-8') as f:
            json.dump(anotacoes, f)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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
    nome_arquivo = os.path.basename(arquivo)
    return templates.TemplateResponse("viewer.html", {
        "request": request,
        "arquivo": arquivo,
        "titulo": titulo,
        "nome_arquivo": nome_arquivo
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
    root_paths = config_manager.get('root_paths', [])
    return templates.TemplateResponse("config.html", {
        "request": request,
        "root_paths": root_paths
    })


@app.post("/config/salvar", response_class=HTMLResponse)
async def config_salvar(root_paths: List[str] = Form(...)):
    # Filtra apenas caminhos válidos e que existem
    pastas_validas = [p for p in root_paths if p and os.path.isdir(p)]
    config_manager.set('root_paths', pastas_validas)
    mensagem = "Pastas salvas com sucesso!"
    return f'<div class="mensagem sucesso">{mensagem}</div>'


@app.post("/config/reescanear", response_class=HTMLResponse)
async def config_reescanear():
    root_paths = config_manager.get('root_paths', [])
    if not root_paths:
        return '<div class="mensagem erro">Nenhuma pasta definida.</div>'

    erros = []
    for pasta in root_paths:
        try:
            scanner.escanear_pasta(pasta)
        except Exception as e:
            erros.append(f"{pasta}: {e}")

    if erros:
        return f'<div class="mensagem erro">Erros: {"; ".join(erros)}</div>'
    else:
        return '<div class="mensagem sucesso">Reescaneamento concluído!</div>'


@app.get("/config/picker", response_class=HTMLResponse)
async def config_picker():
    try:
        result = subprocess.run(
            ['zenity', '--file-selection', '--directory'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            caminho = result.stdout.strip()
            # Retorna um elemento HTML com o caminho, que será capturado pelo JavaScript
            return f'<div id="pasta-selecionada" data-caminho="{caminho}" hx-swap-oob="true"></div>'
        else:
            return ""
    except FileNotFoundError:
        return '<div class="mensagem">Zenity não instalado. Instale com: sudo apt install zenity</div>'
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
