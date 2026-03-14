import sqlite3

DB_NAME = 'repertorio.db'


def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Cria tabela musicas
    c.execute('''
        CREATE TABLE IF NOT EXISTS musicas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            genero TEXT,
            artista TEXT,
            titulo TEXT,
            caminho TEXT UNIQUE,
            favorito INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()
    # Cria e popula tabela genero (deve ser chamada após musicas existir)
    criar_tabela_genero()
    criar_tabela_anotacoes()


def criar_tabela_genero():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS genero (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL
        )
    """)
    # Popula com gêneros distintos da tabela musicas
    cursor.execute("""
        INSERT OR IGNORE INTO genero (nome)
        SELECT DISTINCT genero FROM musicas WHERE genero IS NOT NULL AND genero != ''
    """)
    conn.commit()
    conn.close()


def listar_generos():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT nome FROM genero ORDER BY nome")
    generos = [row[0] for row in cursor.fetchall()]
    conn.close()
    return generos


def listar_musicas(filtro: str = "", genero: str = "", favoritos: bool = False):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    query = 'SELECT genero, artista, titulo, caminho FROM musicas'
    conditions = []
    params = []

    if favoritos:
        conditions.append('favorito = 1')
    if filtro:
        conditions.append('(genero LIKE ? OR artista LIKE ? OR titulo LIKE ?)')
        params.extend([f'%{filtro}%'] * 3)
    if genero:
        conditions.append('genero = ?')
        params.append(genero)

    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY genero, artista, titulo'

    c.execute(query, params)
    resultados = c.fetchall()
    conn.close()
    return resultados


def inserir_musica(genero, artista, titulo, caminho):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute('''
            INSERT OR IGNORE INTO musicas (genero, artista, titulo, caminho)
            VALUES (?, ?, ?, ?)
        ''', (genero, artista, titulo, caminho))
        conn.commit()
    except Exception as e:
        print(f"Erro ao inserir: {e}")
    finally:
        conn.close()


def limpar_tabela():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('DELETE FROM musicas')
    conn.commit()
    conn.close()


def marcar_favorito(caminho, valor):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('UPDATE musicas SET favorito = ? WHERE caminho = ?',
              (valor, caminho))
    conn.commit()
    conn.close()


def criar_tabela_anotacoes():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS anotacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            arquivo TEXT,
            page INTEGER,
            tipo TEXT,
            cor TEXT,
            pontos TEXT  -- JSON com array de pontos
        )
    ''')
    conn.commit()
    conn.close()
