# arquivist_interativo.py (Código COMPLETO e FINAL - Cores Magenta e Light Magenta com Opção 4 Aprimorada)

import os
import pandas as pd
from pypdf import PdfReader
from collections import Counter, defaultdict
import unicodedata
from colorama import init, Fore, Style # Importa para cores no terminal

# Inicializa o Colorama para que as cores funcionem em todos os terminais
init(autoreset=True)

# --- FUNÇÕES AUXILIARES E DE EXTRAÇÃO ---

def remover_acentos(texto):
    """
    Remove acentos e caracteres especiais de uma string.
    """
    if texto is None:
        return ""
    texto = str(texto)
    return ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )

# Definimos uma lista abrangente de TODOS os marcadores de seção que esperamos encontrar
# em minúsculas e com ":" para facilitar a busca e delimitação.
MARCADORES_SECOES_LOWER = [
    "título:",
    "autor:",
    "data:",
    "resumo:",
    "abstract:",         # Para artigos em inglês ou bilíngues
    "palavras-chave:",
    "keywords:",         # Para artigos em inglês ou bilíngues
    "introdução:",
    "metodologia:",
    "resultados:",
    "discussão:",
    "conclusão:",
    "referências:",
    "bibliografia:",
    "apêndice:",
    "anexos:",
    # Adicione outros marcadores que você encontrar em seus artigos reais
]

def extrair_texto_de_pdf(caminho_pdf):
    """
    Extrai todo o texto de um arquivo PDF.

    Args:
        caminho_pdf (str): O caminho completo para o arquivo PDF.

    Returns:
        str: O texto completo extraído do PDF. Retorna string vazia em caso de erro.
    """
    texto_completo = ""
    try:
        reader = PdfReader(caminho_pdf)
        for page in reader.pages:
            texto_completo += page.extract_text() + "\n" # Adiciona quebra de linha entre páginas
    except Exception as e:
        print(f"{Fore.RED}Erro ao extrair texto do PDF '{caminho_pdf}': {e}{Style.RESET_ALL}")
        return "" # Retorna string vazia se houver erro
    return texto_completo

def encontrar_fim_secao(texto_completo_lower, start_pos, marcadores_proibidos):
    """
    Encontra a posição do próximo marcador de seção válido após 'start_pos' no texto,
    usando a lista de marcadores proibidos.
    """
    min_end_pos = len(texto_completo_lower) # Assume que a seção vai até o final

    for marcador in marcadores_proibidos:
        pos_marcador = texto_completo_lower.find(marcador, start_pos)
        # Se encontramos um terminador E ele vem ANTES do nosso "fim" atual
        if pos_marcador != -1 and pos_marcador < min_end_pos:
            min_end_pos = pos_marcador # Atualiza o fim para o início do terminador
    return min_end_pos

def extrair_info_artigo(caminho_arquivo):
    """
    Lê um arquivo (TXT ou PDF) e extrai o título, resumo, autor e palavras-chave.

    Args:
        caminho_arquivo (str): O caminho completo para o arquivo.

    Returns:
        dict: Um dicionário contendo o título, resumo, autor, palavras-chave e caminho do arquivo.
              Retorna None se não conseguir encontrar informações essenciais ou processar o arquivo.
    """
    titulo = None
    resumo = None
    autor = None
    palavras_chave = None
    conteudo = ""

    # Determina o tipo de arquivo e extrai o texto de forma apropriada
    if caminho_arquivo.lower().endswith(".txt"):
        try:
            # Tenta UTF-8 primeiro, pois é o mais comum para arquivos modernos
            with open(caminho_arquivo, 'r', encoding='utf-8') as arquivo:
                conteudo = arquivo.read()
        except UnicodeDecodeError:
            # Se UTF-8 falhar, tenta windows-1252 (comum em PT-BR no Windows)
            try:
                with open(caminho_arquivo, 'r', encoding='windows-1252') as arquivo:
                    conteudo = arquivo.read()
            except Exception as e:
                print(f"{Fore.RED}Erro de codificação ao ler TXT '{caminho_arquivo}': {e}{Style.RESET_ALL}")
                return None
        except FileNotFoundError:
            print(f"{Fore.RED}Erro: O arquivo '{caminho_arquivo}' não foi encontrado.{Style.RESET_ALL}")
            return None
        except Exception as e:
            print(f"{Fore.RED}Ocorreu um erro ao ler o TXT '{caminho_arquivo}': {e}{Style.RESET_ALL}")
            return None
    elif caminho_arquivo.lower().endswith(".pdf"):
        conteudo = extrair_texto_de_pdf(caminho_arquivo)
        if not conteudo: # Se não conseguiu extrair texto do PDF
            return None
    else:
        # A função `processar_pasta` já filtra os arquivos, então não precisa de print aqui.
        return None

    # Se chegamos aqui, temos o conteúdo do arquivo (TXT ou PDF) na variável 'conteudo'
    if not conteudo: # Se o conteúdo estiver vazio (talvez um PDF vazio ou erro de extração)
        return None

    conteudo_lower = conteudo.lower() # Para buscas case-insensitive

    # --- Extrair Título ---
    pos_titulo_marcador = conteudo_lower.find("título:")
    if pos_titulo_marcador != -1:
        start_index = pos_titulo_marcador + len("título:")
        # O fim do título é o início de qualquer outro marcador de seção
        end_index = encontrar_fim_secao(conteudo_lower, start_index, MARCADORES_SECOES_LOWER)
        titulo = conteudo[start_index:end_index].split('\n')[0].strip() # Pega apenas a primeira linha

    # --- Extrair Autor ---
    pos_autor_marcador = conteudo_lower.find("autor:")
    if pos_autor_marcador != -1:
        start_index_autor = pos_autor_marcador + len("autor:")
        # O fim do autor é o início de qualquer outro marcador de seção
        end_index_autor = encontrar_fim_secao(conteudo_lower, start_index_autor, MARCADORES_SECOES_LOWER)
        autor = conteudo[start_index_autor:end_index_autor].split('\n')[0].strip() # Pega apenas a primeira linha

    # --- Extrair Resumo ---
    pos_resumo_marcador = conteudo_lower.find("resumo:")
    # Se "abstract:" for encontrado ANTES de "resumo:", priorizamos ele (para artigos em inglês/bilíngues)
    pos_abstract_marcador = conteudo_lower.find("abstract:")
    if pos_abstract_marcador != -1 and (pos_resumo_marcador == -1 or pos_abstract_marcador < pos_resumo_marcador):
        pos_resumo_marcador = pos_abstract_marcador
        marcador_usado = "abstract:"
    else:
        marcador_usado = "resumo:" # Padrão em português

    if pos_resumo_marcador != -1:
        start_index_resumo = pos_resumo_marcador + len(marcador_usado)
        # O fim do resumo é o início de qualquer outro marcador de seção
        end_index_resumo = encontrar_fim_secao(conteudo_lower, start_index_resumo, MARCADORES_SECOES_LOWER)
        resumo = conteudo[start_index_resumo:end_index_resumo].strip()

    # --- Extrair Palavras-chave ---
    pos_keywords_marcador = conteudo_lower.find("palavras-chave:")
    # Se "keywords:" for encontrado ANTES de "palavras-chave:", priorizamos ele
    pos_english_keywords_marcador = conteudo_lower.find("keywords:")
    if pos_english_keywords_marcador != -1 and (pos_keywords_marcador == -1 or pos_english_keywords_marcador < pos_keywords_marcador):
        pos_keywords_marcador = pos_english_keywords_marcador
        marcador_keywords_usado = "keywords:"
    else:
        marcador_keywords_usado = "palavras-chave:" # Padrão em português

    if pos_keywords_marcador != -1:
        start_index_keywords = pos_keywords_marcador + len(marcador_keywords_usado)
        # O fim das palavras-chave é o início de qualquer outro marcador de seção
        end_index_keywords = encontrar_fim_secao(conteudo_lower, start_index_keywords, MARCADORES_SECOES_LOWER)
        palavras_chave_str = conteudo[start_index_keywords:end_index_keywords].strip()

        # Lógica para processar as palavras-chave (dividir em lista)
        if palavras_chave_str:
            # Tenta splitar por ';' ou ',' para maior flexibilidade
            if ';' in palavras_chave_str:
                palavras_chave = [pc.strip() for pc in palavras_chave_str.split(';') if pc.strip()]
            elif ',' in palavras_chave_str:
                 palavras_chave = [pc.strip() for pc in palavras_chave_str.split(',') if pc.strip()]
            else: # Se não houver nem ';' nem ',', considera a string inteira como uma única palavra-chave
                 palavras_chave = [palavras_chave_str]
        else:
            palavras_chave = [] # Retorna uma lista vazia se não encontrar palavras-chave

    # Retorna um dicionário com todas as informações extraídas
    if titulo or resumo or autor or palavras_chave: # Verifica se alguma informação útil foi encontrada
        return {
            "Título": titulo,
            "Resumo": resumo,
            "Autor": autor,
            "Palavras_Chave": palavras_chave, # Agora esta variável será uma lista
            "Caminho_Arquivo": caminho_arquivo
        }
    else:
        return None

# --- FUNÇÕES DE INTERFACE E ANÁLISE (Com Archie e Novas Cores) ---

def exibir_splash_screen():
    """Exibe a nova chamada de boas-vindas com Archie e cores harmonizadas."""
    print(Fore.MAGENTA + Style.BRIGHT + """
  _   _                 _       _             _   
 | | | | __ _ _ __ __ _| | ___ | |_ ___  ___ | |_ 
 | |_| |/ _` | '__/ _` | |/ _ \| __/ _ \\/ _ \\| __|
 |  _  | (_| | | | (_| | | (_) | ||  __/ (_) | |_ 
 |_| |_|\\__,_|_|  \\__,_|_|\\___/ \\__\\___|\\___/ \\__|
    """ + Style.RESET_ALL)
    print(Fore.LIGHTMAGENTA_EX + Style.BRIGHT + " Olá, pesquisadores! Vamos ARMAr nosso conhecimento?" + Style.RESET_ALL)
    print(Fore.LIGHTMAGENTA_EX + """
      .--.
     |o_o |  Bem-vindos ao Archivist!
     |:_/ |  Prontos para desvendar?
    //   \\ \\
   (|     | )
  /'\\_   _/`\\
  \\___)=(___/
    """ + Style.RESET_ALL)

def exibir_despedida():
    """Exibe um ASCII art de despedida do Archie."""
    print(Fore.MAGENTA + Style.BRIGHT + """
       /\\_/\\  
      ( o.o )
       > ^ <   Archie e o Archivist esperam você!
             Volte sempre para mais conhecimento!
    """ + Style.RESET_ALL)

def exibir_alerta_vazio():
    """Exibe um aviso colorido do Archie quando o DataFrame está vazio."""
    print(f"\n{Fore.RED}Archie está confuso! Parece que o Archivist não tem artigos para analisar. {Style.RESET_ALL}")
    print(Fore.RED + """
        (>'-')> Nada por aqui!
        """ + Style.RESET_ALL)
    print(f"{Fore.RED}Que tal usar a opção 1 primeiro para processar alguns arquivos?{Style.RESET_ALL}")

def exibir_archie_pensando():
    """ASCII art do Archie pensando."""
    print(Fore.YELLOW + """
      .--.
     |o_o |
     |:_/ |
    //   \\ \\
   (|     | )
  /'\\_   _/`\\
  \\___)=(___/
    """ + Style.RESET_ALL)
    print(f"{Fore.YELLOW}Archie está consultando a Grande Biblioteca Secreta... 🤔 Prepare-se para a sabedoria!{Style.RESET_ALL}")

def exibir_archie_sugere():
    """ASCII art do Archie sugerindo."""
    print(Fore.LIGHTGREEN_EX + """
      .--.
     |o_o |
     |:_/ |  <-- Eureka! Tenho algo para você!
    //   \\ \\
   (|     | )
  /'\\_   _/`\\
  \\___)=(___/
    """ + Style.RESET_ALL)

def contar_frequencia_termos(df):
    """
    Conta a frequência de todas as palavras-chave nos artigos processados.
    """
    if df is None or df.empty:
        exibir_alerta_vazio()
        return

    todas_palavras_chave = []
    for lista_termos in df['Palavras_Chave']:
        if isinstance(lista_termos, list):
            todas_palavras_chave.extend(lista_termos)
        elif isinstance(lista_termos, str): # Fallback
            if ';' in lista_termos:
                todas_palavras_chave.extend([pc.strip() for pc in lista_termos.split(';') if pc.strip()])
            elif ',' in lista_termos:
                 todas_palavras_chave.extend([pc.strip() for pc in lista_termos.split(',') if pc.strip()])
            else:
                 todas_palavras_chave.append(lista_termos.strip())

    if not todas_palavras_chave:
        print(f"\n{Fore.YELLOW}Archie não encontrou palavras-chave. Artigos sem tags são como livros sem títulos!{Style.RESET_ALL}")
        return

    termos_normalizados = [remover_acentos(termo).lower() for termo in todas_palavras_chave]
    contagem_termos = Counter(termos_normalizados)

    print(Fore.MAGENTA + Style.BRIGHT + "\n--- As Palavras Favoritas do Archivist! (Top 10) ---" + Style.RESET_ALL)
    if contagem_termos:
        for termo, contagem in contagem_termos.most_common(10):
            print(f"- {Fore.LIGHTMAGENTA_EX}{termo}:{Style.RESET_ALL} {contagem} vezes (o Archivist ouviu isso!)")
    else:
        print(f"{Fore.YELLOW}Nenhum termo válido para exibir a frequência. Archie está um pouco quieto...{Style.RESET_ALL}")

def analisar_co_ocorrencia(df):
    """
    Analisa a co-ocorrência de palavras-chave.
    """
    if df is None or df.empty:
        exibir_alerta_vazio()
        return

    pares_co_ocorrentes = defaultdict(int)
    todas_palavras_chave_normalizadas = []

    for lista_termos in df['Palavras_Chave']:
        if isinstance(lista_termos, list) and len(lista_termos) > 1:
            termos_normalizados_artigo = sorted([remover_acentos(termo).lower() for termo in lista_termos])
            todas_palavras_chave_normalizadas.extend(termos_normalizados_artigo) # Para uso em sugestões

            # Gera todos os pares únicos dentro da lista de palavras-chave de um artigo
            for i in range(len(termos_normalizados_artigo)):
                for j in range(i + 1, len(termos_normalizados_artigo)):
                    # Garante que os pares são sempre ordenados alfabeticamente para evitar duplicação (ex: (a,b) e (b,a))
                    par = tuple(sorted((termos_normalizados_artigo[i], termos_normalizados_artigo[j])))
                    pares_co_ocorrentes[par] += 1
    
    print(Fore.MAGENTA + Style.BRIGHT + "\n--- Os Parceiros Secretos do Conhecimento! (Top 10 Pares) ---" + Style.RESET_ALL)
    if pares_co_ocorrentes:
        for par, contagem in Counter(pares_co_ocorrentes).most_common(10):
            print(f"- {Fore.LIGHTMAGENTA_EX}'{par[0]}' e '{par[1]}'{Style.RESET_ALL}: {contagem} vezes (uma dupla e tanto!)")
    else:
        print(f"{Fore.YELLOW}Nenhum par de palavras-chave co-ocorrente encontrado. Talvez seus artigos sejam muito independentes!{Style.RESET_ALL}")
    
    # Retorna os dados para serem usados pela função de sugestão
    return Counter(pares_co_ocorrentes), Counter(todas_palavras_chave_normalizadas)


def sugerir_temas_pesquisa(df):
    """
    Sugere temas de pesquisa com base na frequência e co-ocorrência de palavras-chave.
    """
    if df is None or df.empty:
        exibir_alerta_vazio()
        return
    
    exibir_archie_pensando()

    # Obtém dados de frequência e co-ocorrência
    pares_co_ocorrentes, contagem_termos = analisar_co_ocorrencia(df)

    if not contagem_termos:
        print(f"\n{Fore.YELLOW}Archie não encontrou termos para sugerir. Processar mais artigos pode ajudar a inspirá-lo!{Style.RESET_ALL}")
        return

    sugestoes = []
    
    # Heurística 1: Combinar termos frequentes que NÃO co-ocorrem muito
    # Isso pode indicar uma "lacuna" ou área menos explorada
    termos_frequentes = [termo for termo, count in contagem_termos.most_common(5)] # Pega os 5 mais frequentes

    for i in range(len(termos_frequentes)):
        for j in range(i + 1, len(termos_frequentes)):
            termo1 = termos_frequentes[i]
            termo2 = termos_frequentes[j]
            par_ordenado = tuple(sorted((termo1, termo2)))
            
            # Se o par co-ocorre poucas vezes ou não co-ocorre
            if pares_co_ocorrentes[par_ordenado] < 2: # Ajuste este número conforme a necessidade
                sugestoes.append(f"Explore a fronteira entre '{termo1}' e '{termo2}'. Será que há um novo universo aí? 🌌")
    
    # Heurística 2: Aprofundar em termos com alta frequência
    # Sugere focar em um termo que já é central
    for termo, count in contagem_termos.most_common(3): # Pega os 3 mais frequentes para aprofundar
        sugestoes.append(f"Que tal uma imersão profunda em '{termo}'? O conhecimento mora nos detalhes! 🔬")

    # Heurística 3: Termos únicos ou menos comuns que podem ser nichos
    # Pega alguns termos que aparecem, mas não tão frequentemente, como nichos potenciais.
    termos_menos_frequentes = [termo for termo, count in contagem_termos.most_common() if count == 1]
    if len(termos_menos_frequentes) > 0:
        sugestoes.append(f"Investigue o mistério de '{termos_menos_frequentes[0]}'. Pode ser seu próximo grande achado! 🕵️‍♀️")

    exibir_archie_sugere()
    print(Fore.MAGENTA + Style.BRIGHT + "\n--- As Ideias Geniais do Archie! (E algumas piadas, claro) ---" + Style.RESET_ALL)
    if sugestoes:
        for i, sugestao in enumerate(list(set(sugestoes))[:5]): # Pega até 5 sugestões únicas
            print(f"{Fore.LIGHTMAGENTA_EX}💡 Sugestão {i+1}: {Style.RESET_ALL}{sugestao}")
    else:
        print(f"{Fore.YELLOW}Archie está um pouco sem ideias hoje... 😅 Talvez ele precise de mais café (ou mais artigos!).{Style.RESET_ALL}")

    print(f"\n{Fore.MAGENTA}Lembre-se: Estas são apenas sugestões do Archie. Ele é inteligente, mas você é o(a) Mago(a)! 😉{Style.RESET_ALL}")


def processar_pasta(pasta_artigos):
    """
    Processa todos os arquivos TXT e PDF em uma pasta e retorna um DataFrame.
    """
    dados_artigos = []
    if not os.path.exists(pasta_artigos):
        print(f"\n{Fore.RED}Erro: A pasta '{pasta_artigos}' não foi encontrada. {Style.RESET_ALL}")
        print(f"{Fore.RED}Archie não consegue encontrar a pasta! Ele está usando seus óculos de leitura...{Style.RESET_ALL}")
        return None

    print(f"\n{Fore.MAGENTA}Archie está abrindo os livros em: {Fore.CYAN}{pasta_artigos}{Style.RESET_ALL}")
    for nome_arquivo in os.listdir(pasta_artigos):
        if nome_arquivo.lower().endswith((".txt", ".pdf")):
            caminho_completo_arquivo = os.path.join(pasta_artigos, nome_arquivo)
            print(f"  {Fore.CYAN}Lendo:{Style.RESET_ALL} {nome_arquivo}...")
            info = extrair_info_artigo(caminho_completo_arquivo)
            if info:
                dados_artigos.append(info)
            else:
                print(f"  {Fore.YELLOW}Hmm, Archie não entendeu muito bem: {nome_arquivo} (pulando este).{Style.RESET_ALL}")

    if dados_artigos:
        df = pd.DataFrame(dados_artigos)
        print(f"\n{Fore.GREEN}--- Processamento Concluído! 🎉 O conhecimento foi ARMado! ---{Style.RESET_ALL}")
        return df
    else:
        print(f"\n{Fore.YELLOW}Nenhum artigo .txt ou .pdf foi encontrado ou processado com sucesso. Archie está com o mapa vazio!{Style.RESET_ALL}")
        return None

def exibir_menu():
    """Exibe as opções do menu para o usuário com cores harmonizadas com roxo."""
    print(Fore.MAGENTA + Style.BRIGHT + "\n--- Menu do Archivist (com Archie!) ---" + Style.RESET_ALL)
    print(f"{Fore.LIGHTMAGENTA_EX}1. Processar artigos de uma pasta (Archie organiza!)")
    print(f"{Fore.WHITE}2. Exibir todos os artigos processados (A Biblioteca do Archie!)")
    print(f"{Fore.YELLOW}3. Buscar artigos por palavra-chave (O Faro do Archie!)")
    print(f"{Fore.LIGHTGREEN_EX}4. Listar todos os autores únicos (Os Criadores de Conhecimento!)")
    print(f"{Fore.CYAN}5. Analisar frequência de palavras-chave (As Palavras Favoritas do Archivist!)")
    print(f"{Fore.MAGENTA}6. Analisar co-ocorrencia de palavras-chave (As Duplas Perfeitas!)")
    print(f"{Fore.LIGHTMAGENTA_EX}7. Archie Sugere Temas de Pesquisa (A Magia do Archie!)")
    print(f"{Fore.RED}0. Sair (Archie vai tirar uma soneca...) {Style.RESET_ALL}")
    print(Fore.MAGENTA + "---------------------------------------" + Style.RESET_ALL)


# --- FUNÇÃO PRINCIPAL DO PROGRAMA (main) ---
def main():
    """Função principal do programa interativo."""
    df_artigos = None # O DataFrame será armazenado aqui após o processamento
    exibir_splash_screen() # Exibe a tela de abertura ao iniciar

    while True:
        exibir_menu() # Chama a função que exibe o menu
        escolha = input(Fore.LIGHTMAGENTA_EX + "Sua escolha, Mago(a) do Conhecimento: " + Style.RESET_ALL).strip() # Cor do input

        if escolha == '1':
            pasta_input = input(f"{Fore.CYAN}Digite o nome da pasta com os artigos (ex: artigos_exemplo): {Style.RESET_ALL}").strip()
            df_artigos = processar_pasta(pasta_input)
            if df_artigos is not None:
                print(f"\n{Fore.GREEN}DataFrame criado com sucesso! 🎉 O conhecimento está pronto para a análise!{Style.RESET_ALL}")
                nome_csv = "resumo_artigos.csv"
                df_artigos.to_csv(nome_csv, index=False, encoding='utf-8')
                print(f"{Fore.LIGHTGREEN_EX}Dados salvos em '{nome_csv}' com sucesso! Não perca nada!{Style.RESET_ALL}")

        elif escolha == '2':
            if df_artigos is not None and not df_artigos.empty:
                print(Fore.WHITE + Style.BRIGHT + "\n--- Sua Coleção de Sabedoria no Archivist! ---" + Style.RESET_ALL)
                pd.set_option('display.max_rows', None)
                pd.set_option('display.max_columns', None)
                pd.set_option('display.width', None)
                pd.set_option('display.colheader_justify', 'left')
                print(df_artigos)
                pd.reset_option('display.max_rows')
                pd.reset_option('display.max_columns')
                pd.reset_option('display.width')
            else:
                exibir_alerta_vazio()

        elif escolha == '3':
            if df_artigos is not None and not df_artigos.empty:
                termo_busca_raw = input(f"{Fore.YELLOW}Qual palavra-chave Archie deve procurar? (Ex: semiótica): {Style.RESET_ALL}").strip()
                if termo_busca_raw:
                    # Normaliza o termo de busca (remove acentos e converte para minúsculas)
                    termo_busca_normalizado = remover_acentos(termo_busca_raw).lower()

                    # Filtra buscando o termo normalizado no Resumo ou dentro da lista de Palavras_Chave
                    df_busca = df_artigos[
                        (df_artigos['Resumo'].astype(str).apply(lambda x: termo_busca_normalizado in remover_acentos(x).lower())) |
                        (df_artigos['Palavras_Chave'].apply(
                            lambda lista_pc: any(termo_busca_normalizado in remover_acentos(item).lower() for item in lista_pc)
                            if isinstance(lista_pc, list) else False
                        ))
                    ]
                    
                    if not df_busca.empty:
                        print(Fore.GREEN + Style.BRIGHT + f"\n--- Archie Encontrou! Resultados para '{termo_busca_raw}' ---" + Style.RESET_ALL)
                        print(df_busca[['Título', 'Autor', 'Palavras_Chave', 'Caminho_Arquivo']])
                        print(f"\n{Fore.GREEN}Uau! Parece que Archie é um bom detetive, não é? 🕵️‍♂️{Style.RESET_ALL}")
                    else:
                        print(f"\n{Fore.YELLOW}Archie procurou por toda parte, mas '{termo_busca_raw}' não foi encontrado. Talvez ele precise de um café ou um termo mais comum? ☕{Style.RESET_ALL}")
                else:
                    print(f"\n{Fore.YELLOW}Por favor, não deixe Archie no vácuo! Digite um termo de busca válido.{Style.RESET_ALL}")
            else:
                exibir_alerta_vazio()

        elif escolha == '4':
            if df_artigos is not None and not df_artigos.empty:
                print(Fore.LIGHTGREEN_EX + Style.BRIGHT + "\n--- Os Grandes Autores da Sua Coleção! ---" + Style.RESET_ALL)
                
                # Agrupar por autor e contar artigos
                autores_com_contagem = df_artigos.groupby('Autor').size().sort_values(ascending=False)

                if not autores_com_contagem.empty:
                    print(f"\n{Fore.CYAN}--- Autores e o número de artigos no Archivist ---{Style.RESET_ALL}")
                    for autor, contagem in autores_com_contagem.items():
                        if autor: # Garante que não imprime autores vazios ou None
                            print(f"- {Fore.WHITE}{autor}{Style.RESET_ALL}: {Fore.MAGENTA}{contagem} artigo(s){Style.RESET_ALL}")
                    
                    # Nova funcionalidade: Ver artigos de um autor
                    while True:
                        ver_detalhes = input(f"\n{Fore.LIGHTMAGENTA_EX}Quer ver os títulos dos artigos de um autor específico? (S/N): {Style.RESET_ALL}").strip().lower()
                        if ver_detalhes == 's':
                            autor_escolhido = input(f"{Fore.CYAN}Digite o nome (ou parte do nome) do autor: {Style.RESET_ALL}").strip()
                            if autor_escolhido:
                                # Busca case-insensitive
                                df_autores_selecionados = df_artigos[df_artigos['Autor'].astype(str).str.contains(autor_escolhido, case=False, na=False)]
                                if not df_autores_selecionados.empty:
                                    print(f"\n{Fore.LIGHTBLUE_EX}--- Artigos de Autores que contêm '{autor_escolhido}' ---{Style.RESET_ALL}")
                                    for index, row in df_autores_selecionados.iterrows():
                                        print(f"- {Fore.WHITE}{row['Título']}{Style.RESET_ALL} (Autor: {Fore.CYAN}{row['Autor']}{Style.RESET_ALL})")
                                else:
                                    print(f"{Fore.YELLOW}Archie não encontrou artigos para '{autor_escolhido}'. Tente outro nome!{Style.RESET_ALL}")
                            else:
                                print(f"{Fore.RED}Por favor, digite um nome de autor válido.{Style.RESET_ALL}")
                        elif ver_detalhes == 'n':
                            break
                        else:
                            print(f"{Fore.RED}Opção inválida. Digite 'S' para sim ou 'N' para não.{Style.RESET_ALL}")

                else:
                    print(f"{Fore.YELLOW}Nenhum autor encontrado. Parece que Archie está sozinho na autoria por enquanto! 🤔{Style.RESET_ALL}")
            else:
                exibir_alerta_vazio()

        elif escolha == '5':
            contar_frequencia_termos(df_artigos)

        elif escolha == '6':
            analisar_co_ocorrencia(df_artigos)

        elif escolha == '7': # Nova opção para o Archie sugerir temas
            sugerir_temas_pesquisa(df_artigos)

        elif escolha == '0':
            exibir_despedida() # Exibe a despedida
            break # Sai do loop e encerra o programa

        else:
            print(f"\n{Fore.RED}Opção inválida, meu caro(a) pesquisador(a)! Archie está batendo as asas de confusão! 🦉{Style.RESET_ALL}")
            print(f"{Fore.RED}Tente novamente, a sabedoria espera!{Style.RESET_ALL}")

# --- Ponto de Entrada do Programa ---
if __name__ == "__main__":
    main()