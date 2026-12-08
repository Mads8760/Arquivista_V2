# arquivist_com_pandas.py (você pode salvar com um novo nome, se quiser)

import os # Biblioteca para lidar com caminhos de arquivos e pastas
import pandas as pd # Importa a biblioteca Pandas

def extrair_info_artigo(caminho_arquivo):
    """
    Lê um arquivo de texto e extrai o título e o resumo,
    assumindo que estão marcados por "Título:" e "Resumo:".

    Args:
        caminho_arquivo (str): O caminho completo para o arquivo de texto.

    Returns:
        dict: Um dicionário contendo o título e o resumo.
              Retorna None se não conseguir encontrar as informações.
    """
    titulo = None
    resumo = None
    lendo_resumo = False

    try:
        # Tenta latin-1 primeiro, depois utf-8, como aprendemos.
        # Geralmente, 'latin-1' ou 'windows-1252' é bom para arquivos em português
        # que não são codificados como UTF-8.
        # Se você tiver certeza da codificação, use apenas uma.
        with open(caminho_arquivo, 'r', encoding='UTF-8') as arquivo:
            conteudo = arquivo.read() # Lê todo o conteúdo do arquivo de uma vez
            # print(f"Conteúdo lido do arquivo {caminho_arquivo}:\n{conteudo[:200]}...\n") # Opcional: para depuração

            # Agora procuramos por marcadores no conteúdo completo
            # Isso é mais robusto do que linha a linha para blocos maiores como o resumo

            # Converter todo o conteúdo para minúsculas para facilitar a busca (case-insensitive)
            # Faremos a extração no conteúdo original, mas as buscas no conteúdo_lower
            conteudo_lower = conteudo.lower()

            # --- Extrair Título ---
            # Procuramos por "titulo:" em minúsculas
            pos_titulo_marcador = conteudo_lower.find("título:")
            if pos_titulo_marcador != -1:
                # O título começa após o marcador "Título:" (que tem 7 caracteres)
                start_index = pos_titulo_marcador + len("título:")
                # Procuramos a próxima quebra de linha ou o início de outra seção
                # Para o título, geralmente é a próxima quebra de linha
                end_index = conteudo.find("\n", start_index)
                if end_index == -1: # Se não encontrar quebra de linha, vai até o fim do arquivo
                    end_index = len(conteudo)
                
                # Extraímos do CONTEÚDO ORIGINAL para manter a capitalização
                titulo = conteudo[start_index:end_index].strip()
                # Opcional: remover marcadores de seção caso estejam colados
                titulo = titulo.split('\n')[0].strip() # Pega apenas a primeira linha se houver quebra de linha antes do previsto


            # --- Extrair Resumo ---
            # Procuramos por "resumo:" em minúsculas
            pos_resumo_marcador = conteudo_lower.find("resumo:")
            if pos_resumo_marcador != -1:
                # O resumo começa após o marcador "Resumo:" (que tem 7 caracteres)
                start_index_resumo = pos_resumo_marcador + len("resumo:")
                
                # Definimos o final do resumo.
                # Podemos procurar por marcadores de outras seções em minúsculas
                terminadores_resumo_lower = ["introdução:", "metodologia:", "conclusão:", "palavras-chave:", "autor:", "data:", "abstract:"]
                
                end_index_resumo = len(conteudo) # Por padrão, vai até o fim do arquivo

                for terminador in terminadores_resumo_lower:
                    # Buscamos o terminador no CONTEÚDO EM MINÚSCULAS
                    pos_terminador = conteudo_lower.find(terminador, start_index_resumo)
                    if pos_terminador != -1 and pos_terminador < end_index_resumo:
                        end_index_resumo = pos_terminador # Encontrou um terminador antes

                # Extraímos do CONTEÚDO ORIGINAL
                resumo = conteudo[start_index_resumo:end_index_resumo].strip()


    except FileNotFoundError:
        print(f"Erro: O arquivo '{caminho_arquivo}' não foi encontrado.")
        return None
    except Exception as e:
        print(f"Ocorreu um erro ao ler o arquivo '{caminho_arquivo}': {e}")
        # Se ocorrer um erro na leitura, retornamos None para indicar que falhou
        return None

    # Se encontrarmos o título ou o resumo, retornamos um dicionário
    if titulo or resumo:
        return {"Título": titulo, "Resumo": resumo, "Caminho_Arquivo": caminho_arquivo}
    else:
        return None # Retorna None se nada significativo for encontrado

# --- Parte principal do programa ---
if __name__ == "__main__":
    # Define a pasta onde estão seus arquivos de exemplo
    pasta_artigos = "artigos_exemplo" # Certifique-se que essa pasta existe e está na mesma localização do script

    # Lista para armazenar os dados de cada artigo
    dados_artigos = []

    # Verifica se a pasta existe
    if not os.path.exists(pasta_artigos):
        print(f"Erro: A pasta '{pasta_artigos}' não foi encontrada.")
        print("Por favor, crie a pasta e coloque os arquivos .txt dentro dela.")
    else:
        print(f"Analisando arquivos na pasta: {pasta_artigos}\n")

        # Percorre todos os arquivos dentro da pasta
        for nome_arquivo in os.listdir(pasta_artigos):
            # Filtra apenas arquivos .txt
            if nome_arquivo.endswith(".txt"):
                caminho_completo_arquivo = os.path.join(pasta_artigos, nome_arquivo)
                print(f"Processando: {nome_arquivo}...")
                info = extrair_info_artigo(caminho_completo_arquivo)
                if info: # Se a extração foi bem-sucedida
                    dados_artigos.append(info)
                else:
                    print(f"Não foi possível extrair informações de: {nome_arquivo}")

        # Cria o DataFrame do Pandas com os dados coletados
        if dados_artigos:
            df_artigos = pd.DataFrame(dados_artigos)
            print("\n--- DataFrame de Artigos Criado ---")
            print(df_artigos)

            # Opcional: Salvar o DataFrame em um arquivo CSV
            nome_csv = "resumo_artigos.csv"
            df_artigos.to_csv(nome_csv, index=False, encoding='utf-8')
            print(f"\nDados salvos em '{nome_csv}' com sucesso!")

            # Exemplos de análise que você já domina com Pandas:
            print("\n--- Exemplos de Análise com Pandas ---")
            print("\nArtigos com a palavra 'Semiótica':")
            # Convertemos para string e para minúsculas para a busca
            df_semiotica = df_artigos[df_artigos['Resumo'].astype(str).str.lower().str.contains('semiótica', na=False)]
            print(df_semiotica[['Título', 'Resumo']])

            print("\nPrimeiras 200 letras de cada resumo:")
            print(df_artigos[['Título', 'Resumo']].apply(lambda x: x['Resumo'][:200] + '...' if x['Resumo'] else '', axis=1))


        else:
            print("Nenhum artigo .txt foi encontrado ou processado com sucesso.")