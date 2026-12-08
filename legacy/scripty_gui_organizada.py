# arquivist_interativo_gui.py (Versão Corrigida FINAL - Manuseio do DataFrame)

import os
import pandas as pd
from pypdf import PdfReader
from collections import Counter, defaultdict
import unicodedata
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, ttk
from PIL import Image, ImageTk

# --- FUNÇÕES AUXILIARES E DE EXTRAÇÃO ---

def remover_acentos(texto):
    """Remove acentos e caracteres especiais de uma string."""
    if texto is None:
        return ""
    texto = str(texto)
    return ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )

MARCADORES_SECOES_LOWER = [
    "título:", "autor:", "data:", "resumo:", "abstract:", "palavras-chave:",
    "keywords:", "introdução:", "metodologia:", "resultados:", "discussão:",
    "conclusão:", "referências:", "bibliografia:", "apêndice:", "anexos:",
]

def extrair_texto_de_pdf(caminho_pdf, output_widget):
    """Extrai todo o texto de um arquivo PDF."""
    texto_completo = ""
    try:
        reader = PdfReader(caminho_pdf)
        for page in reader.pages:
            texto_completo += page.extract_text() + "\n"
    except Exception as e:
        output_widget.insert(tk.END, f"Erro ao extrair texto do PDF '{caminho_pdf}': {e}\n")
        return ""
    return texto_completo

def encontrar_fim_secao(texto_completo_lower, start_pos, marcadores_proibidos):
    """Encontra a posição do próximo marcador de seção válido após 'start_pos'."""
    min_end_pos = len(texto_completo_lower)
    for marcador in marcadores_proibidos:
        pos_marcador = texto_completo_lower.find(marcador, start_pos)
        if pos_marcador != -1 and pos_marcador < min_end_pos:
            min_end_pos = pos_marcador
    return min_end_pos

def extrair_info_artigo(caminho_arquivo, output_widget):
    """Lê um arquivo (TXT ou PDF) e extrai o título, resumo, autor e palavras-chave."""
    titulo = None
    resumo = None
    autor = None
    palavras_chave = None
    conteudo = ""

    if caminho_arquivo.lower().endswith(".txt"):
        try:
            with open(caminho_arquivo, 'r', encoding='utf-8') as arquivo:
                conteudo = arquivo.read()
        except UnicodeDecodeError:
            try:
                with open(caminho_arquivo, 'r', encoding='windows-1252') as arquivo:
                    conteudo = arquivo.read()
            except Exception as e:
                output_widget.insert(tk.END, f"Erro de codificação ao ler TXT '{caminho_arquivo}': {e}\n")
                return None
        except FileNotFoundError:
            output_widget.insert(tk.END, f"Erro: O arquivo '{caminho_arquivo}' não foi encontrado.\n")
            return None
        except Exception as e:
            output_widget.insert(tk.END, f"Ocorreu um erro ao ler o TXT '{caminho_arquivo}': {e}\n")
            return None
    elif caminho_arquivo.lower().endswith(".pdf"):
        conteudo = extrair_texto_de_pdf(caminho_arquivo, output_widget)
        if not conteudo:
            return None
    else:
        return None

    if not conteudo:
        return None

    conteudo_lower = conteudo.lower()

    pos_titulo_marcador = conteudo_lower.find("título:")
    if pos_titulo_marcador != -1:
        start_index = pos_titulo_marcador + len("título:")
        end_index = encontrar_fim_secao(conteudo_lower, start_index, MARCADORES_SECOES_LOWER)
        titulo = conteudo[start_index:end_index].split('\n')[0].strip()

    pos_autor_marcador = conteudo_lower.find("autor:")
    if pos_autor_marcador != -1:
        start_index_autor = pos_autor_marcador + len("autor:")
        end_index_autor = encontrar_fim_secao(conteudo_lower, start_index_autor, MARCADORES_SECOES_LOWER)
        autor = conteudo[start_index_autor:end_index_autor].split('\n')[0].strip()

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

    pos_keywords_marcador = conteudo_lower.find("palavras-chave:")
    pos_english_keywords_marcador = conteudo_lower.find("keywords:")
    if pos_english_keywords_marcador != -1 and (pos_keywords_marcador == -1 or pos_english_keywords_marcador < pos_keywords_marcador):
        pos_keywords_marcador = pos_english_keywords_marcador
        marcador_keywords_usado = "keywords:"
    else:
        marcador_keywords_usado = "palavras-chave:"

    if pos_keywords_marcador != -1:
        start_index_keywords = pos_keywords_marcador + len(marcador_keywords_usado)
        end_index_keywords = encontrar_fim_secao(conteudo_lower, start_index_keywords, MARCADORES_SECOES_LOWER)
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

# --- FUNÇÕES DE ANÁLISE ---

# A função get_dataframe_from_var não será mais necessária com a nova abordagem
# def get_dataframe_from_var(df_var_value, output_widget):
#     """
#     Tenta converter o valor de df_artigos_var.get() para um DataFrame,
#     ou retorna um DataFrame vazio se a conversão falhar.
#     """
#     if isinstance(df_var_value, pd.DataFrame):
#         return df_var_value
#     output_widget.insert(tk.END, "Aviso: DataFrame não carregado. Operação em DataFrame vazio.\n")
#     return pd.DataFrame()


def exibir_artigos_gui(df, output_widget): # df é passado diretamente agora
    """Exibe todos os artigos processados em uma nova janela."""
    if df.empty:
        output_widget.insert(tk.END, "\nArchie não encontrou nenhum artigo processado.\n")
        messagebox.showinfo("Archivist", "Nenhum artigo processado para exibir. Processar uma pasta primeiro!")
        return

    nova_janela = tk.Toplevel()
    nova_janela.title("Artigos Processados")
    text_artigos = scrolledtext.ScrolledText(nova_janela, wrap=tk.WORD, font=("Consolas", 9))
    text_artigos.pack(expand=True, fill=tk.BOTH)

    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
    pd.set_option('display.colheader_justify', 'left')
    text_artigos.insert(tk.END, df.to_string())
    pd.reset_option('display.max_rows')
    pd.reset_option('display.max_columns')
    pd.reset_option('display.width')

def listar_autores_gui(df, output_widget): # df é passado diretamente agora
    """Lista todos os autores únicos e a contagem de seus artigos."""
    if df.empty:
        output_widget.insert(tk.END, "\nArchie não encontrou nenhum autor.\n")
        messagebox.showinfo("Archivist", "Nenhum artigo processado para listar autores. Processar uma pasta primeiro!")
        return

    nova_janela = tk.Toplevel()
    nova_janela.title("Autores e Contagem de Artigos")
    text_autores = scrolledtext.ScrolledText(nova_janela, wrap=tk.WORD, font=("Consolas", 9))
    text_autores.pack(expand=True, fill=tk.BOTH)

    if 'Autor' in df.columns and not df['Autor'].dropna().empty:
        autores_com_contagem = df.groupby('Autor').size().sort_values(ascending=False)
        text_autores.insert(tk.END, "--- Autores e o número de artigos no Archivist ---\n")
        for autor, contagem in autores_com_contagem.items():
            if autor:
                text_autores.insert(tk.END, f"- {autor}: {contagem} artigo(s)\n")
        if autores_com_contagem.empty:
             text_autores.insert(tk.END, "Nenhum autor válido encontrado nos artigos processados.\n")
    else:
        text_autores.insert(tk.END, "Nenhum autor encontrado nos artigos processados.\n")
        messagebox.showinfo("Archivist", "Nenhum autor encontrado nos artigos processados.")


def contar_frequencia_termos(df, output_widget): # df é passado diretamente agora
    """Conta a frequência de todas as palavras-chave."""
    if df.empty:
        output_widget.insert(tk.END, "\nArchie está confuso! Nenhum artigo para analisar a frequência.\n")
        messagebox.showinfo("Archivist", "Nenhum artigo processado para analisar frequência. Processar uma pasta primeiro!")
        return

    todas_palavras_chave = []
    for lista_termos in df['Palavras_Chave']:
        if isinstance(lista_termos, list):
            todas_palavras_chave.extend(lista_termos)
        elif isinstance(lista_termos, str):
            if ';' in lista_termos:
                todas_palavras_chave.extend([pc.strip() for pc in lista_termos.split(';') if pc.strip()])
            elif ',' in lista_termos:
                todas_palavras_chave.extend([pc.strip() for pc in lista_termos.split(',') if pc.strip()])
            else:
                todas_palavras_chave.append(lista_termos.strip())


    if not todas_palavras_chave:
        output_widget.insert(tk.END, "\nArchie não encontrou palavras-chave. Artigos sem tags são como livros sem títulos!\n")
        return

    termos_normalizados = [remover_acentos(termo).lower() for termo in todas_palavras_chave if termo]
    contagem_termos = Counter(termos_normalizados)

    output_widget.insert(tk.END, "\n--- As Palavras Favoritas do Archivist! (Top 10) ---\n")
    if contagem_termos:
        for termo, contagem in contagem_termos.most_common(10):
            output_widget.insert(tk.END, f"- {termo}: {contagem} vezes (o Archivist ouviu isso!)\n")
    else:
        output_widget.insert(tk.END, "Nenhum termo válido para exibir a frequência. Archie está um pouco quieto...\n")

def analisar_co_ocorrencia(df, output_widget): # df é passado diretamente agora
    """Analisa a co-ocorrência de palavras-chave."""
    if df.empty:
        output_widget.insert(tk.END, "\nArchie está confuso! Nenhum artigo para analisar co-ocorrência.\n")
        messagebox.showinfo("Archivist", "Nenhum artigo processado para analisar co-ocorrência. Processar uma pasta primeiro!")
        return {}, {}
        
    pares_co_ocorrentes = defaultdict(int)
    
    df_temp = df.copy()
    def garantir_lista_string(item):
        if isinstance(item, list):
            return [str(i).strip() for i in item if i is not None]
        elif isinstance(item, str):
            if ';' in item:
                return [s.strip() for s in item.split(';') if s.strip()]
            elif ',' in item:
                return [s.strip() for s in item.split(',') if s.strip()]
            else:
                return [item.strip()] if item.strip() else []
        return []

    df_temp['Palavras_Chave_Normalizadas'] = df_temp['Palavras_Chave'].apply(garantir_lista_string)

    todas_palavras_chave_normalizadas = []

    for lista_termos_artigo in df_temp['Palavras_Chave_Normalizadas']:
        if len(lista_termos_artigo) > 1:
            termos_normalizados_para_pares = sorted([remover_acentos(termo).lower() for termo in lista_termos_artigo if termo])
            todas_palavras_chave_normalizadas.extend(termos_normalizados_para_pares)

            for i in range(len(termos_normalizados_para_pares)):
                for j in range(i + 1, len(termos_normalizados_para_pares)):
                    par = tuple(sorted((termos_normalizados_para_pares[i], termos_normalizados_para_pares[j])))
                    pares_co_ocorrentes[par] += 1
    
    output_widget.insert(tk.END, "\n--- Os Parceiros Secretos do Conhecimento! (Top 10 Pares) ---\n")
    if pares_co_ocorrentes:
        for par, contagem in Counter(pares_co_ocorrentes).most_common(10):
            output_widget.insert(tk.END, f"- '{par[0]}' e '{par[1]}': {contagem} vezes (uma dupla e tanto!)\n")
    else:
        output_widget.insert(tk.END, "Nenhum par de palavras-chave co-ocorrente encontrado.\n")
    
    return Counter(pares_co_ocorrentes), Counter(todas_palavras_chave_normalizadas)

def sugerir_temas_pesquisa(df, output_widget): # df é passado diretamente agora
    """Sugere temas de pesquisa."""
    if df.empty:
        output_widget.insert(tk.END, "\nArchie está confuso! Nenhum artigo para sugerir temas.\n")
        messagebox.showinfo("Archivist", "Nenhum artigo processado para sugerir temas. Processar uma pasta primeiro!")
        return
    
    output_widget.insert(tk.END, "\nArchie está consultando a Grande Biblioteca Secreta... 🤔\n")
    
    pares_co_ocorrentes, contagem_termos = analisar_co_ocorrencia(df, output_widget)
    
    if not contagem_termos:
        output_widget.insert(tk.END, "Archie não encontrou termos para sugerir. Processar mais artigos pode ajudar a inspirá-lo!\n")
        return

    sugestoes = []
    termos_frequentes = [termo for termo, count in contagem_termos.most_common(5)]

    for i in range(len(termos_frequentes)):
        for j in range(i + 1, len(termos_frequentes)):
            termo1 = termos_frequentes[i]
            termo2 = termos_frequentes[j]
            par_ordenado = tuple(sorted((termo1, termo2)))
            
            if pares_co_ocorrentes.get(par_ordenado, 0) < 2:
                sugestoes.append(f"Explore a fronteira entre '{termo1}' e '{termo2}'. Será que há um novo universo aí? 🌌")
    
    for termo, count in contagem_termos.most_common(3):
        sugestoes.append(f"Que tal uma imersão profunda em '{termo}'? O conhecimento mora nos detalhes! 🔬")

    termos_menos_frequentes = [termo for termo, count in contagem_termos.most_common() if count == 1]
    if len(termos_menos_frequentes) > 0:
        sugestoes.append(f"Investigue o mistério de '{termos_menos_frequentes[0]}'. Pode ser seu próximo grande achado! 🕵️‍♀️")

    output_widget.insert(tk.END, "\n--- As Ideias Geniais do Archie! (E algumas piadas, claro) ---\n")
    if sugestoes:
        for i, sugestao in enumerate(list(set(sugestoes))[:5]):
            output_widget.insert(tk.END, f"💡 Sugestão {i+1}: {sugestao}\n")
    else:
        output_widget.insert(tk.END, "Archie está um pouco sem ideias hoje... 😅\n")

    output_widget.insert(tk.END, "\nLembre-se: Estas são apenas sugestões do Archie. Ele é inteligente, mas você é o(a) Mago(a)! 😉\n")

# --- FUNÇÃO PRINCIPAL PARA PROCESSAR A PASTA ---

def processar_pasta_gui(pasta_artigos_entry, output_text_widget, main_app_instance):
    """
    Processa arquivos TXT/PDF, atualiza o DataFrame no objeto principal da aplicação
    e envia feedback para a GUI.
    """
    pasta_artigos = pasta_artigos_entry.get().strip()
    output_text_widget.delete(1.0, tk.END)

    if not os.path.exists(pasta_artigos):
        output_text_widget.insert(tk.END, f"Erro: A pasta '{pasta_artigos}' não foi encontrada.\n")
        messagebox.showerror("Erro do Archivist", f"A pasta '{pasta_artigos}' não foi encontrada. Archie está usando seus óculos de leitura! 🦉")
        main_app_instance.df_artigos = pd.DataFrame() # Define o DataFrame vazio no objeto da app
        return

    dados_artigos = []
    output_text_widget.insert(tk.END, f"Archie está abrindo os livros em: {pasta_artigos}\n")
    output_text_widget.see(tk.END)
    output_text_widget.update_idletasks()

    for nome_arquivo in os.listdir(pasta_artigos):
        if nome_arquivo.lower().endswith((".txt", ".pdf")):
            caminho_completo_arquivo = os.path.join(pasta_artigos, nome_arquivo)
            output_text_widget.insert(tk.END, f"  Lendo: {nome_arquivo}...\n")
            output_text_widget.see(tk.END)
            output_text_widget.update_idletasks()

            info = extrair_info_artigo(caminho_completo_arquivo, output_text_widget)
            if info:
                dados_artigos.append(info)
            else:
                output_text_widget.insert(tk.END, f"  Hmm, Archie não entendeu muito bem: {nome_arquivo} (pulando este).\n")
                output_text_widget.see(tk.END)
                output_text_widget.update_idletasks()

    if dados_artigos:
        df = pd.DataFrame(dados_artigos)
        main_app_instance.df_artigos = df # Armazena o DataFrame no objeto da aplicação
        output_text_widget.insert(tk.END, "\n--- Processamento Concluído! 🎉 O conhecimento foi ARMado! ---\n")
        output_text_widget.see(tk.END)
        messagebox.showinfo("Archivist Concluído", "Processamento de artigos finalizado! 🎉")

        nome_csv = "resumo_artigos.csv"
        df.to_csv(nome_csv, index=False, encoding='utf-8')
        output_text_widget.insert(tk.END, f"Dados salvos em '{nome_csv}' com sucesso!\n")
    else:
        output_text_widget.insert(tk.END, "\nNenhum artigo .txt ou .pdf foi encontrado ou processado com sucesso.\n")
        messagebox.showwarning("Archivist Aviso", "Nenhum artigo encontrado ou processado com sucesso. Archie está com o mapa vazio!")
        main_app_instance.df_artigos = pd.DataFrame() # Define o DataFrame vazio no objeto da app

# --- FUNÇÃO DA GUI PRINCIPAL ---

# Usaremos uma classe para manter o estado do DataFrame de forma mais robusta
class ArchivistApp:
    def __init__(self, master):
        self.master = master
        self.master.title("Archivist - Seu Assistente de Pesquisa (com Archie!)")
        self.master.geometry("900x700")

        # Armazena o DataFrame diretamente como um atributo da instância
        self.df_artigos = pd.DataFrame()

        # --- Paleta de Cores (Roxo e Tons Claros) ---
        cor_principal = "#4B0082"  # Roxo escuro
        cor_fundo = "#F0F8FF"    # Alice Blue (um branco azulado suave)
        cor_texto_claro = "white"
        cor_texto_escuro = "#333333" # Um cinza escuro para contraste
        cor_botao = "#9370DB"    # Roxo médio
        cor_botao_ativo = "#8A2BE2" # Violeta
        cor_area_texto = "#E6E6FA" # Lavanda Clara

        self.master.configure(bg=cor_fundo)

        # --- Área de Output de Status (ScrolledText) - CRIADA E EMPACOTADA PRIMEIRO ---
        self.output_text = scrolledtext.ScrolledText(master, width=90, height=20, wrap=tk.WORD, font=("Consolas", 9), bg=cor_area_texto, fg=cor_texto_escuro, bd=2, relief="sunken")
        self.output_text.pack(pady=10, padx=20, expand=True, fill=tk.BOTH) # Empacota no topo da janela

        self.output_text.insert(tk.END, "Bem-vindo ao Archivist GUI! Archie está pronto para organizar seu conhecimento. 😊\n")
        self.output_text.insert(tk.END, "Lembre-se de processar uma pasta antes de tentar as funções de análise!\n")

        # --- Frame do Título e Archie ---
        self.frame_titulo_archie = tk.Frame(master, bg=cor_fundo)
        self.frame_titulo_archie.pack(pady=10) # Empacotado após output_text

        # --- Imagem do Archie ---
        script_dir = os.path.dirname(__file__)
        image_path = os.path.join(script_dir, "archie.png")

        # Usamos um atributo da instância para armazenar a PhotoImage
        self.archie_photo_image = None
        
        # Variável para armazenar a mensagem de erro da imagem
        image_error_message = None 

        try:
            archie_img = Image.open(image_path)
            archie_img = archie_img.resize((120, 120), Image.Resampling.LANCZOS)
            self.archie_photo_image = ImageTk.PhotoImage(archie_img)
            archie_label = tk.Label(self.frame_titulo_archie, image=self.archie_photo_image, bg=cor_fundo)
            archie_label.pack(side=tk.LEFT, padx=15)
        except FileNotFoundError:
            image_error_message = f"Erro: Imagem do Archie não encontrada em '{image_path}'! Certifique-se de que 'archie.png' está na mesma pasta."
            archie_label = tk.Label(self.frame_titulo_archie, text="🦉", font=("Arial", 60), bg=cor_fundo, fg=cor_principal)
            archie_label.pack(side=tk.LEFT, padx=15)
        except Exception as e:
            image_error_message = f"Erro ao carregar imagem do Archie: {e}"
            archie_label = tk.Label(self.frame_titulo_archie, text="🦉", font=("Arial", 60), bg=cor_fundo, fg=cor_principal)
            archie_label.pack(side=tk.LEFT, padx=15)

        # Se houve um erro no carregamento da imagem, escrevemos NO output_text AGORA
        if image_error_message:
            self.output_text.insert(tk.END, f"{image_error_message}\n")


        titulo_label = tk.Label(self.frame_titulo_archie, text="Archivist", font=("Arial", 28, "bold"), bg=cor_fundo, fg=cor_principal)
        titulo_label.pack(side=tk.LEFT, pady=5)
        
        subtitulo_label = tk.Label(self.frame_titulo_archie, text="Seu assistente de pesquisa inteligente!", font=("Arial", 12, "italic"), bg=cor_fundo, fg=cor_texto_escuro)
        subtitulo_label.pack(side=tk.LEFT, padx=10)


        # --- Frame para a entrada da pasta ---
        frame_pasta = tk.Frame(master, padx=10, pady=10, bg=cor_fundo, bd=2, relief="groove")
        frame_pasta.pack(pady=5, fill=tk.X, padx=20)

        label_pasta = tk.Label(frame_pasta, text="Caminho da Pasta de Artigos:", font=("Arial", 10, "bold"), bg=cor_fundo, fg=cor_principal)
        label_pasta.pack(side=tk.LEFT, padx=5)

        self.entry_pasta = tk.Entry(frame_pasta, width=50, font=("Arial", 10))
        self.entry_pasta.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        self.entry_pasta.insert(0, "artigos_exemplo")

        def selecionar_pasta():
            folder_selected = filedialog.askdirectory()
            if folder_selected:
                self.entry_pasta.delete(0, tk.END)
                self.entry_pasta.insert(0, folder_selected)

        btn_selecionar_pasta = tk.Button(frame_pasta, text="Navegar", command=selecionar_pasta, font=("Arial", 10), bg=cor_botao, fg=cor_texto_claro, activebackground=cor_botao_ativo, activeforeground=cor_texto_claro)
        btn_selecionar_pasta.pack(side=tk.LEFT, padx=5)

        # --- Frame para os botões de ação ---
        frame_botoes = tk.Frame(master, padx=10, pady=10, bg=cor_fundo)
        frame_botoes.pack(pady=10)

        btn_processar = tk.Button(frame_botoes, text="Processar Artigos",
                                  command=lambda: processar_pasta_gui(self.entry_pasta, self.output_text, self), # Passa a instância da classe
                                  font=("Arial", 12, "bold"), bg=cor_principal, fg=cor_texto_claro,
                                  activebackground=cor_botao_ativo, activeforeground=cor_texto_claro, width=18, height=2)
        btn_processar.pack(side=tk.LEFT, padx=10)

        btn_exibir_artigos = tk.Button(frame_botoes, text="Exibir Artigos",
                                       command=lambda: exibir_artigos_gui(self.df_artigos, self.output_text), # Passa o df diretamente
                                       font=("Arial", 10), bg=cor_botao, fg=cor_texto_claro,
                                       activebackground=cor_botao_ativo, activeforeground=cor_texto_claro, width=15)
        btn_exibir_artigos.pack(side=tk.LEFT, padx=5)

        btn_listar_autores = tk.Button(frame_botoes, text="Listar Autores",
                                      command=lambda: listar_autores_gui(self.df_artigos, self.output_text), # Passa o df diretamente
                                      font=("Arial", 10), bg=cor_botao, fg=cor_texto_claro,
                                      activebackground=cor_botao_ativo, activeforeground=cor_texto_claro, width=15)
        btn_listar_autores.pack(side=tk.LEFT, padx=5)

        btn_frequencia_termos = tk.Button(frame_botoes, text="Frequência de Termos",
                                          command=lambda: contar_frequencia_termos(self.df_artigos, self.output_text), # Passa o df diretamente
                                          font=("Arial", 10), bg=cor_botao, fg=cor_texto_claro,
                                          activebackground=cor_botao_ativo, activeforeground=cor_texto_claro, width=18)
        btn_frequencia_termos.pack(side=tk.LEFT, padx=5)

        btn_co_ocorrencia = tk.Button(frame_botoes, text="Co-Ocorrência",
                                          command=lambda: analisar_co_ocorrencia(self.df_artigos, self.output_text), # Passa o df diretamente
                                          font=("Arial", 10), bg=cor_botao, fg=cor_texto_claro,
                                          activebackground=cor_botao_ativo, activeforeground=cor_texto_claro, width=15)
        btn_co_ocorrencia.pack(side=tk.LEFT, padx=5)

        btn_sugerir_temas = tk.Button(frame_botoes, text="Sugestão de Temas",
                                          command=lambda: sugerir_temas_pesquisa(self.df_artigos, self.output_text), # Passa o df diretamente
                                          font=("Arial", 10), bg=cor_botao, fg=cor_texto_claro,
                                          activebackground=cor_botao_ativo, activeforeground=cor_texto_claro, width=18)
        btn_sugerir_temas.pack(side=tk.LEFT, padx=5)

        # --- Botão Sair ---
        btn_sair = tk.Button(master, text="Sair do Archivist", command=master.quit,
                              font=("Arial", 10), bg="#FF6347", fg=cor_texto_claro,
                              activebackground="#FF4500", activeforeground=cor_texto_claro)
        btn_sair.pack(pady=10)

# --- Ponto de Entrada do Programa ---
if __name__ == "__main__":
    root = tk.Tk()
    app = ArchivistApp(root) # Cria uma instância da nossa classe de aplicação
    root.mainloop()