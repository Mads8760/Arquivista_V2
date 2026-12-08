# arquivist_com_pandas.py (com extração de Autor e Palavras-chave)

import os
import pandas as pd

def extrair_info_artigo(caminho_arquivo):
    """
    Lê um arquivo de texto e extrai o título, resumo, autor e palavras-chave.

    Args:
        caminho_arquivo (str): O caminho completo para o arquivo de texto.

    Returns:
        dict: Um dicionário contendo o título, resumo, autor, palavras-chave e caminho do arquivo.
              Retorna None se não conseguir encontrar informações essenciais.
    """
    titulo = None
    resumo = None
    autor = None
    palavras_chave = None # Nova variável
    
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as arquivo: # Mantemos UTF-8 se você salvou assim
            conteudo = arquivo.read()
            conteudo_lower = conteudo.lower() # Para buscas case-insensitive

            # --- Extrair Título ---
            pos_titulo_marcador = conteudo_lower.find("título:")
            if pos_titulo_marcador != -1:
                start_index = pos_titulo_marcador + len("título:")
                end_index = conteudo.find("\n", start_index)
                if end_index == -1:
                    end_index = len(conteudo)
                titulo = conteudo[start_index:end_index].strip()
                titulo = titulo.split('\n')[0].strip() # Pega apenas a primeira linha

            # --- Extrair Autor --- (NOVO)
            pos_autor_marcador = conteudo_lower.find("autor:")
            if pos_autor_marcador != -1:
                start_index_autor = pos_autor_marcador + len("autor:")
                end_index_autor = conteudo.find("\n", start_index_autor)
                if end_index_autor == -1:
                    end_index_autor = len(conteudo)
                autor = conteudo[start_index_autor:end_index_autor].strip()
                autor = autor.split('\n')[0].strip() # Pega apenas a primeira linha

            # --- Extrair Resumo ---
            pos_resumo_marcador = conteudo_lower.find("resumo:")
            if pos_resumo_marcador != -1:
                start_index_resumo = pos_resumo_marcador + len("resumo:")
                
                terminadores_resumo_lower = ["introdução:", "metodologia:", "conclusão:", "palavras-chave:", "autor:", "data:", "abstract:"]
                
                end_index_resumo = len(conteudo)

                for terminador in terminadores_resumo_lower:
                    pos_terminador = conteudo_lower.find(terminador, start_index_resumo)
                    if pos_terminador != -1 and pos_terminador < end_index_resumo:
                        end_index_resumo = pos_terminador

                resumo = conteudo[start_index_resumo:end_index_resumo].strip()

            # --- Extrair Palavras-chave --- (NOVO)
            pos_keywords_marcador = conteudo_lower.find("palavras-chave:")
            if pos_keywords_marcador != -1:
                start_index_keywords = pos_keywords_marcador + len("palavras-chave:")
                
                # Para palavras-chave, o terminador pode ser a próxima seção (ex: Introdução)
                # ou apenas uma quebra de linha seguida por texto que não parece uma palavra-chave
                terminadores_keywords_lower = ["introdução:", "metodologia:", "conclusão:", "autor:", "data:", "abstract:"]
                
                end_index_keywords = len(conteudo) # Por padrão, vai até o fim do arquivo

                for terminador in terminadores_keywords_lower:
                    pos_terminador = conteudo_lower.find(terminador, start_index_keywords)
                    if pos_terminador != -1 and pos_terminador < end_index_keywords:
                        end_index_keywords = pos_terminador

                palavras_chave = conteudo[start_index_keywords:end_index_keywords].strip()
                
                # Opcional: Limpar e formatar as palavras-chave (ex: separar por vírgula)
                # Você pode adicionar lógica aqui para splitar por ';' ou ',' e limpar espaços
                # Exemplo: palavras_chave = [pc.strip() for pc in palavras_chave.split(';') if pc.strip()]

    except FileNotFoundError:
        print(f"Erro: O arquivo '{caminho_arquivo}' não foi encontrado.")
        return None
    except Exception as e:
        print(f"Ocorreu um erro ao ler o arquivo '{caminho_arquivo}': {e}")
        return None

    # Retorna um dicionário com todas as informações extraídas
    if titulo or resumo or autor or palavras_chave:
        return {
            "Título": titulo,
            "Resumo": resumo,
            "Autor": autor, # Adicionado ao dicionário
            "Palavras_Chave": palavras_chave, # Adicionado ao dicionário
            "Caminho_Arquivo": caminho_arquivo
        }
    else:
        return None

# --- Parte principal do programa (mantém-se a mesma, mas o DataFrame terá mais colunas) ---
if __name__ == "__main__":
    pasta_artigos = "artigos_exemplo"

    dados_artigos = []

    if not os.path.exists(pasta_artigos):
        print(f"Erro: A pasta '{pasta_artigos}' não foi encontrada.")
        print("Por favor, crie a pasta e coloque os arquivos .txt dentro dela.")
    else:
        print(f"Analisando arquivos na pasta: {pasta_artigos}\n")

        for nome_arquivo in os.listdir(pasta_artigos):
            if nome_arquivo.endswith(".txt"):
                caminho_completo_arquivo = os.path.join(pasta_artigos, nome_arquivo)
                print(f"Processando: {nome_arquivo}...")
                info = extrair_info_artigo(caminho_completo_arquivo)
                if info:
                    dados_artigos.append(info)
                else:
                    print(f"Não foi possível extrair informações de: {nome_arquivo}")

        if dados_artigos:
            df_artigos = pd.DataFrame(dados_artigos)
            print("\n--- DataFrame de Artigos Criado ---")
            print(df_artigos)

            nome_csv = "resumo_artigos.csv"
            df_artigos.to_csv(nome_csv, index=False, encoding='utf-8')
            print(f"\nDados salvos em '{nome_csv}' com sucesso!")

            # Exemplos de análise que você já domina com Pandas (adaptados):
            print("\n--- Exemplos de Análise com Pandas ---")
            print("\nArtigos com a palavra 'Semiótica':")
            # Agora podemos buscar no resumo OU nas palavras-chave!
            df_semiotica = df_artigos[
                (df_artigos['Resumo'].astype(str).str.lower().str.contains('semiótica', na=False)) |
                (df_artigos['Palavras_Chave'].astype(str).str.lower().str.contains('semiótica', na=False))
            ]
            print(df_semiotica[['Título', 'Autor', 'Palavras_Chave']]) # Exibe as novas colunas

            print("\nAutores encontrados:")
            print(df_artigos['Autor'].unique()) # Mostra autores únicos

            print("\nPrimeiras 200 letras de cada resumo:")
            print(df_artigos[['Título', 'Resumo']].apply(lambda x: x['Resumo'][:200] + '...' if x['Resumo'] else '', axis=1))


        else:
            print("Nenhum artigo .txt foi encontrado ou processado com sucesso.")