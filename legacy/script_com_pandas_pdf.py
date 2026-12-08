# arquivist_interativo.py (Salve o arquivo com este novo nome, se desejar)

import os
import pandas as pd
from pypdf import PdfReader

# --- Funções de Extração (Permanecem as mesmas) ---
# Definimos uma lista abrangente de TODOS os marcadores de seção que esperamos encontrar
MARCADORES_SECOES_LOWER = [
    "título:", "autor:", "data:", "resumo:", "abstract:",
    "palavras-chave:", "keywords:", "introdução:", "metodologia:",
    "resultados:", "discussão:", "conclusão:", "referências:",
    "bibliografia:", "apêndice:", "anexos:",
]

def extrair_texto_de_pdf(caminho_pdf):
    texto_completo = ""
    try:
        reader = PdfReader(caminho_pdf)
        for page in reader.pages:
            texto_completo += page.extract_text() + "\n"
    except Exception as e:
        print(f"Erro ao extrair texto do PDF '{caminho_pdf}': {e}")
        return ""
    return texto_completo

def encontrar_fim_secao(texto_completo_lower, start_pos, marcadores_proibidos):
    min_end_pos = len(texto_completo_lower)
    for marcador in marcadores_proibidos:
        pos_marcador = texto_completo_lower.find(marcador, start_pos)
        if pos_marcador != -1 and pos_marcador < min_end_pos:
            min_end_pos = pos_marcador
    return min_end_pos

def extrair_info_artigo(caminho_arquivo):
    titulo = None
    resumo = None
    autor = None
    palavras_chave = None
    conteudo = ""

    # Lógica de carregamento de TXT ou PDF
    if caminho_arquivo.lower().endswith(".txt"):
        try:
            with open(caminho_arquivo, 'r', encoding='utf-8') as arquivo:
                conteudo = arquivo.read()
        except UnicodeDecodeError:
            try:
                with open(caminho_arquivo, 'r', encoding='windows-1252') as arquivo:
                    conteudo = arquivo.read()
            except Exception as e:
                print(f"Erro de codificação ao ler TXT '{caminho_arquivo}': {e}")
                return None
        except FileNotFoundError:
            print(f"Erro: O arquivo '{caminho_arquivo}' não foi encontrado.")
            return None
        except Exception as e:
            print(f"Ocorreu um erro ao ler o TXT '{caminho_arquivo}': {e}")
            return None
    elif caminho_arquivo.lower().endswith(".pdf"):
        conteudo = extrair_texto_de_pdf(caminho_arquivo)
        if not conteudo:
            return None
    else:
        # Não precisa de print aqui, pois a função `processar_pasta` já filtra os arquivos.
        return None

    if not conteudo:
        return None

    conteudo_lower = conteudo.lower()

    # --- Extração de Título ---
    pos_titulo_marcador = conteudo_lower.find("título:")
    if pos_titulo_marcador != -1:
        start_index = pos_titulo_marcador + len("título:")
        end_index = encontrar_fim_secao(conteudo_lower, start_index, MARCADORES_SECOES_LOWER)
        titulo = conteudo[start_index:end_index].split('\n')[0].strip()

    # --- Extrair Autor ---
    pos_autor_marcador = conteudo_lower.find("autor:")
    if pos_autor_marcador != -1:
        start_index_autor = pos_autor_marcador + len("autor:")
        end_index_autor = encontrar_fim_secao(conteudo_lower, start_index_autor, MARCADORES_SECOES_LOWER)
        autor = conteudo[start_index_autor:end_index_autor].split('\n')[0].strip()

    # --- Extrair Resumo ---
    pos_resumo_marcador = conteudo_lower.find("resumo:")
    pos_abstract_marcador = conteudo_lower.find("abstract:")
    if pos_abstract_marcador != -1 and (pos_resumo_marcador == -1 or pos_abstract_marcador < pos_resumo_marcador):
        pos_resumo_marcador = pos_abstract_marcador
        marcador_usado = "abstract:"
    else:
        marcador_usado = "resumo:"

    if pos_resumo_marcador != -1:
        start_index_resumo = pos_resumo_marcador + len(marcador_usado)
        end_index_resumo = encontrar_fim_secao(conteudo_lower, start_index_resumo, MARCADORES_SECOES_LOWER)
        resumo = conteudo[start_index_resumo:end_index_resumo].strip()

    # --- Extrair Palavras-chave ---
    pos_keywords_marcador = conteudo_lower.find("palavras-chave:")
    pos_english_keywords_marcador = conteudo_lower.find("keywords:")
    if pos_english_keywords_marcador != -1 and (pos_keywords_marcador == -1 or pos_english_keywords_marcador < pos_keywords_marcador):
        pos_keywords_marcador = pos_english_keywords_marcador
        marcador_keywords_usado = "keywords:"
    else:
        marcador_keywords_usado = "palavras-chave:"

    if pos_keywords_marcador != -1:
        start_index_keywords = pos_keywords_marcador + len(marcador_keywords_usado)
        end_index_keywords = encontrar_fim_secao(conteudo_lower, start_index_keywords,MARCADORES_SECOES_LOWER) # Corrigi aqui para MARCADORES_SECOES_LOWER
        palavras_chave_str = conteudo[start_index_keywords:end_index_keywords].strip()

        if palavras_chave_str:
            if ';' in palavras_chave_str:
                palavras_chave = [pc.strip() for pc in palavras_chave_str.split(';') if pc.strip()]
            elif ',' in palavras_chave_str:
                 palavras_chave = [pc.strip() for pc in palavras_chave_str.split(',') if pc.strip()]
            else:
                 palavras_chave = [palavras_chave_str]
        else:
            palavras_chave = []

    if titulo or resumo or autor or palavras_chave:
        return {
            "Título": titulo,
            "Resumo": resumo,
            "Autor": autor,
            "Palavras_Chave": palavras_chave,
            "Caminho_Arquivo": caminho_arquivo
        }
    else:
        return None

# --- NOVAS FUNÇÕES PARA A INTERAÇÃO E LÓGICA PRINCIPAL ---

def processar_pasta(pasta_artigos):
    """Processa todos os arquivos TXT e PDF em uma pasta e retorna um DataFrame."""
    dados_artigos = []
    if not os.path.exists(pasta_artigos):
        print(f"\nErro: A pasta '{pasta_artigos}' não foi encontrada.")
        print("Por favor, crie a pasta e coloque os arquivos .txt e .pdf dentro dela.")
        return None

    print(f"\nAnalisando arquivos na pasta: {pasta_artigos}")
    for nome_arquivo in os.listdir(pasta_artigos):
        if nome_arquivo.lower().endswith((".txt", ".pdf")):
            caminho_completo_arquivo = os.path.join(pasta_artigos, nome_arquivo)
            print(f"  Processando: {nome_arquivo}...")
            info = extrair_info_artigo(caminho_completo_arquivo)
            if info:
                dados_artigos.append(info)
            else:
                print(f"  Não foi possível extrair informações de: {nome_arquivo}")

    if dados_artigos:
        df = pd.DataFrame(dados_artigos)
        print("\n--- Processamento Concluído ---")
        return df
    else:
        print("\nNenhum artigo .txt ou .pdf foi encontrado ou processado com sucesso.")
        return None

def exibir_menu():
    """Exibe as opções do menu para o usuário."""
    print("\n--- Menu do Archivist ---")
    print("1. Processar artigos de uma pasta")
    print("2. Exibir todos os artigos processados")
    print("3. Buscar artigos por palavra-chave no Resumo/Palavras-chave")
    print("4. Listar todos os autores únicos")
    print("0. Sair")
    print("-------------------------")

def main():
    """Função principal do programa interativo."""
    df_artigos = None # O DataFrame será armazenado aqui após o processamento

    while True:
        exibir_menu()
        escolha = input("Escolha uma opção: ").strip()

        if escolha == '1':
            pasta_input = input("Digite o nome da pasta com os artigos (ex: artigos_exemplo): ").strip()
            df_artigos = processar_pasta(pasta_input)
            if df_artigos is not None:
                print("\nDataFrame criado com sucesso!")
                # Opcional: Salvar o CSV automaticamente após o processamento inicial
                nome_csv = "resumo_artigos.csv"
                df_artigos.to_csv(nome_csv, index=False, encoding='utf-8')
                print(f"Dados salvos em '{nome_csv}' com sucesso!")

        elif escolha == '2':
            if df_artigos is not None and not df_artigos.empty:
                print("\n--- Todos os Artigos Processados ---")
                # Configurações para exibir mais conteúdo no terminal
                pd.set_option('display.max_rows', None)
                pd.set_option('display.max_columns', None)
                pd.set_option('display.width', None)
                pd.set_option('display.colheader_justify', 'left') # Ajusta o cabeçalho para alinhamento esquerdo
                print(df_artigos)
                # Reseta as opções de exibição para não afetar futuros prints
                pd.reset_option('display.max_rows')
                pd.reset_option('display.max_columns')
                pd.reset_option('display.width')
            else:
                print("\nNenhum artigo foi processado ainda. Use a opção 1 primeiro.")

        elif escolha == '3':
            if df_artigos is not None and not df_artigos.empty:
                termo_busca = input("Digite a palavra-chave para buscar (ex: semiótica): ").strip()
                if termo_busca:
                    df_busca = df_artigos[
                        (df_artigos['Resumo'].astype(str).str.lower().str.contains(termo_busca.lower(), na=False)) |
                        (df_artigos['Palavras_Chave'].astype(str).str.lower().str.contains(termo_busca.lower(), na=False))
                    ]
                    if not df_busca.empty:
                        print(f"\n--- Artigos encontrados com '{termo_busca}' ---")
                        # Imprime apenas colunas relevantes para a busca
                        print(df_busca[['Título', 'Autor', 'Palavras_Chave', 'Caminho_Arquivo']])
                    else:
                        print(f"\nNenhum artigo encontrado com '{termo_busca}'.")
                else:
                    print("\nPor favor, digite um termo de busca válido.")
            else:
                print("\nNenhum artigo foi processado ainda. Use a opção 1 primeiro.")

        elif escolha == '4':
            if df_artigos is not None and not df_artigos.empty:
                print("\n--- Autores Únicos Encontrados ---")
                autores = df_artigos['Autor'].unique()
                for autor in autores:
                    print(f"- {autor}")
            else:
                print("\nNenhum artigo foi processado ainda. Use a opção 1 primeiro.")

        elif escolha == '0':
            print("\nSaindo do Archivist. Até mais!")
            break # Sai do loop e encerra o programa

        else:
            print("\nOpção inválida. Por favor, escolha um número do menu.")

# --- Executa a função principal quando o script é iniciado ---
if __name__ == "__main__":
    main()