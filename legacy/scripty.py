# arquivist_simples.py

def extrair_info_artigo(caminho_arquivo):
    """
    Lê um arquivo de texto e extrai o título e o resumo,
    assumindo que estão marcados por "Título:" e "Resumo:".

    Args:
        caminho_arquivo (str): O caminho completo para o arquivo de texto.

    Returns:
        tuple: Uma tupla contendo o título e o resumo.
               Retorna (None, None) se não conseguir encontrar.
    """
    titulo = None
    resumo = None
    lendo_resumo = False

    try:
        # Abrimos o arquivo para leitura ('r' de read)
        # 'utf-8' é um formato de codificação de texto comum que suporta acentos
        with open(caminho_arquivo, 'r', encoding='utf-8') as arquivo:
            for linha in arquivo:
                # Remove espaços em branco extras no início/fim da linha
                linha = linha.strip()

                # Se a linha começa com "Título:", extraímos o que vem depois
                if linha.startswith("Título:"):
                    titulo = linha.replace("Título:", "").strip()
                    continue # Pula para a próxima linha

                # Se a linha começa com "Resumo:", começamos a "capturar" o resumo
                if linha.startswith("Resumo:"):
                    resumo = linha.replace("Resumo:", "").strip()
                    lendo_resumo = True
                    continue # Pula para a próxima linha

                # Enquanto estivermos lendo o resumo e não for uma nova seção
                if lendo_resumo:
                    # Se a linha atual não é vazia e não indica o início de outra seção principal
                    if linha and not (linha.startswith("Introdução:") or
                                      linha.startswith("Palavras-chave:") or
                                      linha.startswith("Autor:") or
                                      linha.startswith("Data:")):
                        # Adiciona a linha ao resumo, com um espaço se já houver conteúdo
                        resumo = f"{resumo} {linha}".strip()
                    else:
                        # Se encontramos uma linha que não faz parte do resumo, paramos de ler o resumo
                        lendo_resumo = False
                        break # Podemos parar de ler o arquivo se já pegamos tudo

    except FileNotFoundError:
        print(f"Erro: O arquivo '{caminho_arquivo}' não foi encontrado.")
    except Exception as e:
        print(f"Ocorreu um erro ao ler o arquivo: {e}")

    return titulo, resumo

# --- Parte principal do programa ---
if __name__ == "__main__":
    nome_arquivo = "artigo_exemplo.txt" # Certifique-se de que este arquivo existe na mesma pasta

    print(f"Analisando o arquivo: {nome_arquivo}\n")

    # Chamamos a função para extrair as informações
    titulo_encontrado, resumo_encontrado = extrair_info_artigo(nome_arquivo)

    # Imprimimos os resultados
    if titulo_encontrado:
        print(f"Título: {titulo_encontrado}")
    else:
        print("Título não encontrado.")

    if resumo_encontrado:
        print(f"\nResumo: {resumo_encontrado}")
    else:
        print("Resumo não encontrado.")