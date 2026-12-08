# arquivist_interativo_gui.py (Versão Final com Texto Justificado, Espaçamento e Negrito nos Detalhes)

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
        output_widget.insert(tk.END, f"Erro ao extrair texto do PDF '{caminho_pdf}': {e}\n", 'erro')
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
                output_widget.insert(tk.END, f"Erro de codificação ao ler TXT '{caminho_arquivo}': {e}\n", 'erro')
                return None
        except FileNotFoundError:
            output_widget.insert(tk.END, f"Erro: O arquivo '{caminho_arquivo}' não foi encontrado.\n", 'erro')
            return None
        except Exception as e:
            output_widget.insert(tk.END, f"Ocorreu um erro ao ler o TXT '{caminho_arquivo}': {e}\n", 'erro')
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

# --- FUNÇÃO PRINCIPAL PARA PROCESSAR A PASTA ---
def processar_pasta_gui(pasta_artigos_entry, output_text_widget, main_app_instance):
    """
    Processa arquivos TXT/PDF, atualiza o DataFrame no objeto principal da aplicação
    e envia feedback para a GUI.
    """
    pasta_artigos = pasta_artigos_entry.get().strip()
    output_text_widget.delete(1.0, tk.END)

    if not os.path.exists(pasta_artigos):
        output_text_widget.insert(tk.END, f"Erro: A pasta '{pasta_artigos}' não foi encontrada.\n", 'erro')
        messagebox.showerror("Erro do Archivist", f"A pasta '{pasta_artigos}' não foi encontrada. Archie está usando seus óculos de leitura! 🦉")
        main_app_instance.df_artigos = pd.DataFrame()
        main_app_instance.atualizar_contagem_artigos() # Atualiza contagem para 0
        return

    dados_artigos = []
    output_text_widget.insert(tk.END, f"Archie está abrindo os livros em: {pasta_artigos}\n", 'info_processamento')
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
                output_text_widget.insert(tk.END, f"  Hmm, Archie não entendeu muito bem: {nome_arquivo} (pulando este).\n", 'aviso')
                output_text_widget.see(tk.END)
                output_text_widget.update_idletasks()

    if dados_artigos:
        df = pd.DataFrame(dados_artigos)
        main_app_instance.df_artigos = df
        output_text_widget.insert(tk.END, "\n--- Processamento Concluído! 🎉 O conhecimento foi ARMado! ---\n", 'titulo_secao')
        output_text_widget.see(tk.END)
        messagebox.showinfo("Archivist Concluído", "Processamento de artigos finalizado! 🎉")

        nome_csv = "resumo_artigos.csv"
        df.to_csv(nome_csv, index=False, encoding='utf-8')
        output_text_widget.insert(tk.END, f"Dados salvos em '{nome_csv}' com sucesso!\n", 'sucesso')
    else:
        output_text_widget.insert(tk.END, "\nNenhum artigo .txt ou .pdf foi encontrado ou processado com sucesso.\n", 'aviso')
        messagebox.showwarning("Archivist Aviso", "Nenhum artigo encontrado ou processado com sucesso. Archie está com o mapa vazio!")
        main_app_instance.df_artigos = pd.DataFrame()
    
    main_app_instance.atualizar_contagem_artigos() # Atualiza contagem após processamento

# --- CLASSE DA GUI PRINCIPAL ---

class ArchivistApp:
    def __init__(self, master):
        self.master = master
        self.master.title("Archivist - Seu Assistente de Pesquisa (com Archie!)")
        self.master.geometry("1100x800")
        self.master.resizable(False, False)

        self.df_artigos = pd.DataFrame()

        # --- Paleta de Cores (Roxo e Tons Claros) ---
        self.cor_principal = "#4B0082"  # Roxo escuro
        self.cor_fundo = "#F0F8FF"    # Alice Blue (um branco azulado suave)
        self.cor_fundo_claro = "#E6E6FA" # Lavanda Clara
        self.cor_texto_claro = "white"
        self.cor_texto_escuro = "#333333"
        self.cor_botao = "#9370DB"    # Roxo médio
        self.cor_botao_ativo = "#8A2BE2" # Violeta
        
        # NOVAS CORES PARA LIMPAR E SAIR (VINHO)
        self.cor_vinho = "#800000" # Vinho
        self.cor_vinho_ativo = "#B22222" # Vermelho tijolo para o ativo (um pouco mais claro)

        self.master.configure(bg=self.cor_fundo)

        # --- Configuração de Estilos para botões (ttk) ---
        self.style = ttk.Style()
        self.style.theme_use('clam') 

        # Definindo a nova fonte e tamanho para todos os botões e títulos
        self.fonte_padrao = ("Segoe UI", 11) # Fonte mais harmoniosa e um pouco maior
        self.fonte_titulo = ("Segoe UI", 28, "bold")
        self.fonte_subtitulo = ("Segoe UI", 12, "italic")
        self.fonte_labels = ("Segoe UI", 10, "bold")
        
        # NOVA FONTE E TAMANHO PARA O OUTPUT_TEXT (AUMENTADO)
        self.fonte_output = ("Verdana", 11) # Fonte para o output, mais legível para texto corrido

        # Estilo para botões gerais
        self.style.configure("TButton",
                             font=self.fonte_padrao, # Usa a nova fonte e tamanho
                             foreground=self.cor_texto_claro,
                             background=self.cor_botao,
                             padding=6, # Aumenta um pouco o padding para botões maiores
                             relief="flat")
        self.style.map("TButton",
                       background=[('active', self.cor_botao_ativo)],
                       foreground=[('active', self.cor_texto_claro)])

        # Estilo para o botão principal de Processar
        self.style.configure("Process.TButton",
                             font=("Segoe UI", 13, "bold"), # Fonte ainda maior para destaque
                             background=self.cor_principal,
                             foreground=self.cor_texto_claro,
                             padding=[12, 6], # Aumenta o padding
                             relief="flat")
        self.style.map("Process.TButton",
                       background=[('active', self.cor_botao_ativo)])

        # Estilo para o botão Limpar (com novas cores e tamanho maior)
        self.style.configure("Clear.TButton",
                             font=self.fonte_padrao, # Usa a nova fonte e tamanho
                             background=self.cor_vinho,
                             foreground=self.cor_texto_claro, 
                             padding=[10, 5], # Aumenta o padding
                             relief="flat")
        self.style.map("Clear.TButton",
                       background=[('active', self.cor_vinho_ativo)])

        # Estilo para o botão Sair (com novas cores e tamanho maior)
        self.style.configure("Exit.TButton",
                             font=self.fonte_padrao, # Usa a nova fonte e tamanho
                             background=self.cor_vinho,
                             foreground=self.cor_texto_claro, 
                             padding=[10, 5], # Aumenta o padding
                             relief="flat")
        self.style.map("Exit.TButton",
                       background=[('active', self.cor_vinho_ativo)])

        # Novo Estilo para o Botão Exportar (cor vinho)
        self.style.configure("Export.TButton",
                             font=self.fonte_padrao,
                             background=self.cor_vinho,
                             foreground=self.cor_texto_claro,
                             padding=[10, 5],
                             relief="flat")
        self.style.map("Export.TButton",
                       background=[('active', self.cor_vinho_ativo)])


        # --- Frame do Título e Archie ---
        self.frame_titulo_archie = tk.Frame(master, bg=self.cor_fundo)
        self.frame_titulo_archie.pack(pady=10) 

        # --- Imagem do Archie ---
        script_dir = os.path.dirname(__file__)
        image_path = os.path.join(script_dir, "archie.png")

        self.archie_photo_image = None
        image_error_message = None 

        try:
            archie_img = Image.open(image_path)
            archie_img = archie_img.resize((120, 120), Image.Resampling.LANCZOS)
            self.archie_photo_image = ImageTk.PhotoImage(archie_img)
            archie_label = tk.Label(self.frame_titulo_archie, image=self.archie_photo_image, bg=self.cor_fundo)
            archie_label.pack(side=tk.LEFT, padx=15)
        except FileNotFoundError:
            image_error_message = f"Erro: Imagem do Archie não encontrada em '{image_path}'! Certifique-se de que 'archie.png' está na mesma pasta."
            archie_label = tk.Label(self.frame_titulo_archie, text="🦉", font=("Arial", 60), bg=self.cor_fundo, fg=self.cor_principal)
            archie_label.pack(side=tk.LEFT, padx=15)
        except Exception as e:
            image_error_message = f"Erro ao carregar imagem do Archie: {e}"
            archie_label = tk.Label(self.frame_titulo_archie, text="🦉", font=("Arial", 60), bg=self.cor_fundo, fg=self.cor_principal)
            archie_label.pack(side=tk.LEFT, padx=15)

        if image_error_message:
            print(f"ATENÇÃO (Archivist GUI): {image_error_message}")


        titulo_label = tk.Label(self.frame_titulo_archie, text="Archivist", 
                                font=self.fonte_titulo, 
                                bg=self.cor_fundo, 
                                fg=self.cor_principal)
        titulo_label.pack(side=tk.LEFT, pady=5)
        
        subtitulo_label = tk.Label(self.frame_titulo_archie, text="Seu assistente de pesquisa inteligente!", 
                                   font=self.fonte_subtitulo, 
                                   bg=self.cor_fundo, 
                                   fg=self.cor_texto_escuro)
        subtitulo_label.pack(side=tk.LEFT, padx=10)

        # --- Frame para a entrada da pasta ---
        frame_pasta = tk.Frame(master, padx=10, pady=10, bg=self.cor_fundo, bd=2, relief="groove")
        frame_pasta.pack(pady=5, fill=tk.X, padx=20) 

        label_pasta = tk.Label(frame_pasta, text="Caminho da Pasta de Artigos:", 
                               font=self.fonte_labels, 
                               bg=self.cor_fundo, 
                               fg=self.cor_principal)
        label_pasta.pack(side=tk.LEFT, padx=5)

        self.entry_pasta = tk.Entry(frame_pasta, width=50, font=self.fonte_padrao, bd=1, relief="solid")
        self.entry_pasta.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        self.entry_pasta.insert(0, "artigos_exemplo")

        btn_selecionar_pasta = ttk.Button(frame_pasta, text="Navegar", command=self.selecionar_pasta, 
                                        style="TButton") 
        btn_selecionar_pasta.pack(side=tk.LEFT, padx=5)

        # --- Frame de Detalhes (Contagem de Artigos) ---
        self.frame_detalhes = tk.Frame(master, bg=self.cor_fundo, padx=10, pady=5)
        self.frame_detalhes.pack(pady=5, fill=tk.X, padx=20) 

        self.label_contagem_artigos = tk.Label(self.frame_detalhes, text="Artigos Processados: 0",
                                                font=self.fonte_labels,
                                                bg=self.cor_fundo,
                                                fg=self.cor_principal)
        self.label_contagem_artigos.pack(side=tk.LEFT, padx=5)
        self.atualizar_contagem_artigos() # Chama para inicializar a contagem

        # --- Frame para Filtros de Pesquisa ---
        self.frame_filtros = tk.Frame(master, padx=10, pady=10, bg=self.cor_fundo, bd=2, relief="groove")
        self.frame_filtros.pack(pady=5, fill=tk.X, padx=20) 

        # Filtro por Título
        tk.Label(self.frame_filtros, text="Filtrar por Título:", font=self.fonte_labels, bg=self.cor_fundo, fg=self.cor_texto_escuro).grid(row=0, column=0, padx=5, pady=2, sticky="w")
        self.entry_filtro_titulo = tk.Entry(self.frame_filtros, width=30, font=self.fonte_padrao, bd=1, relief="solid")
        self.entry_filtro_titulo.grid(row=0, column=1, padx=5, pady=2, sticky="ew")

        # Filtro por Autor
        tk.Label(self.frame_filtros, text="Filtrar por Autor:", font=self.fonte_labels, bg=self.cor_fundo, fg=self.cor_texto_escuro).grid(row=1, column=0, padx=5, pady=2, sticky="w")
        self.entry_filtro_autor = tk.Entry(self.frame_filtros, width=30, font=self.fonte_padrao, bd=1, relief="solid")
        self.entry_filtro_autor.grid(row=1, column=1, padx=5, pady=2, sticky="ew")

        # Filtro por Palavra-Chave
        tk.Label(self.frame_filtros, text="Filtrar por Palavra-Chave:", font=self.fonte_labels, bg=self.cor_fundo, fg=self.cor_texto_escuro).grid(row=2, column=0, padx=5, pady=2, sticky="w")
        self.entry_filtro_palavra_chave = tk.Entry(self.frame_filtros, width=30, font=self.fonte_padrao, bd=1, relief="solid")
        self.entry_filtro_palavra_chave.grid(row=2, column=1, padx=5, pady=2, sticky="ew")

        btn_filtrar = ttk.Button(self.frame_filtros, text="Aplicar Filtros", command=self.aplicar_filtros_gui, style="TButton")
        btn_filtrar.grid(row=0, column=2, rowspan=3, padx=10, pady=5, sticky="nsew")

        # Configura as colunas para se expandirem
        self.frame_filtros.grid_columnconfigure(1, weight=1) # Coluna do Entry
        self.frame_filtros.grid_columnconfigure(2, weight=0) # Coluna do botão de filtro, não precisa expandir muito

        # --- Frame para os botões de ação (Análise + Limpar/Sair) ---
        self.frame_botoes_analise = tk.Frame(master, padx=10, pady=10, bg=self.cor_fundo)
        self.frame_botoes_analise.pack(pady=10, expand=True, fill=tk.BOTH)

        # Botão Processar (maior e com estilo próprio)
        btn_processar = ttk.Button(self.frame_botoes_analise, text="Processar Artigos",
                                  command=lambda: processar_pasta_gui(self.entry_pasta, self.output_text, self),
                                  style="Process.TButton")
        # Ajuste o columnspan para cobrir 4 colunas (0, 1, 2, 3)
        btn_processar.grid(row=0, column=0, columnspan=4, pady=10, sticky="nsew") 

        # Botões de Análise (todos na mesma linha, expandindo uniformemente)
        btn_exibir_artigos = ttk.Button(self.frame_botoes_analise, text="Exibir Artigos",
                                       command=self.exibir_artigos_gui, 
                                       style="TButton")
        btn_exibir_artigos.grid(row=1, column=0, padx=5, pady=5, sticky="nsew") 

        btn_listar_autores = ttk.Button(self.frame_botoes_analise, text="Listar Autores",
                                  command=self.listar_autores_gui, 
                                  style="TButton")
        btn_listar_autores.grid(row=1, column=1, padx=5, pady=5, sticky="nsew")

        btn_frequencia_termos = ttk.Button(self.frame_botoes_analise, text="Frequência de Termos",
                                      command=self.contar_frequencia_termos, 
                                      style="TButton")
        btn_frequencia_termos.grid(row=1, column=2, padx=5, pady=5, sticky="nsew")

        btn_exportar_dados = ttk.Button(self.frame_botoes_analise, text="Exportar Dados",
                                        command=self.exportar_dados_gui,
                                        style="Export.TButton")
        btn_exportar_dados.grid(row=1, column=3, padx=5, pady=5, sticky="nsew") 

        # Segunda linha de botões de análise
        btn_co_ocorrencia = ttk.Button(self.frame_botoes_analise, text="Co-Ocorrência",
                                      command=self.analisar_co_ocorrencia, 
                                      style="TButton")
        btn_co_ocorrencia.grid(row=2, column=0, padx=5, pady=5, sticky="nsew")

        btn_sugerir_temas = ttk.Button(self.frame_botoes_analise, text="Sugestão de Temas",
                                      command=self.sugerir_temas_pesquisa, 
                                      style="TButton")
        btn_sugerir_temas.grid(row=2, column=1, padx=5, pady=5, sticky="nsew")
        
        # Botões de Limpar e Sair (agora com largura uniforme)
        btn_limpar = ttk.Button(self.frame_botoes_analise, text="Limpar Pesquisa", 
                                command=self.limpar_pesquisa, 
                                style="Clear.TButton")
        btn_limpar.grid(row=2, column=2, padx=5, pady=5, sticky="nsew") 

        btn_sair = ttk.Button(self.frame_botoes_analise, text="Sair do Archivist", 
                              command=self.master.quit, 
                              style="Exit.TButton")
        btn_sair.grid(row=2, column=3, padx=5, pady=5, sticky="nsew") 

        # --- Configuração das Colunas para Largura Uniforme (4 Colunas) ---
        # Agora todas as colunas de botões terão peso 1 para preencher o espaço uniformemente
        self.frame_botoes_analise.grid_columnconfigure(0, weight=1) 
        self.frame_botoes_analise.grid_columnconfigure(1, weight=1)
        self.frame_botoes_analise.grid_columnconfigure(2, weight=1) 
        self.frame_botoes_analise.grid_columnconfigure(3, weight=1) 
        
        # As linhas continuam se expandindo igualmente
        self.frame_botoes_analise.grid_rowconfigure(0, weight=1) 
        self.frame_botoes_analise.grid_rowconfigure(1, weight=1) 
        self.frame_botoes_analise.grid_rowconfigure(2, weight=1) 


        # --- Área de Output de Status (ScrolledText) ---
        self.output_text = scrolledtext.ScrolledText(master, width=90, height=18, # Altura ajustada
                                                     wrap=tk.WORD, 
                                                     font=self.fonte_output, 
                                                     bg=self.cor_fundo_claro, 
                                                     fg=self.cor_texto_escuro, 
                                                     bd=2, 
                                                     relief="sunken")
        self.output_text.pack(pady=10, padx=20, fill=tk.BOTH, expand=True) # Expand=True para crescer com a janela

        # --- Configurar TAGS para Destaque no output_text ---
        self.output_text.tag_configure('titulo_secao', font=(self.fonte_output[0], self.fonte_output[1] + 1, 'bold'), foreground=self.cor_principal, justify='center') # Centralizado e um pouco maior
        self.output_text.tag_configure('sub_titulo', font=(self.fonte_output[0], self.fonte_output[1], 'bold'), foreground=self.cor_texto_escuro, justify='center') # Centralizado
        self.output_text.tag_configure('info_processamento', foreground='blue')
        self.output_text.tag_configure('sucesso', foreground='green')
        self.output_text.tag_configure('erro', foreground='red', font=(self.fonte_output[0], self.fonte_output[1], 'bold'))
        self.output_text.tag_configure('aviso', foreground='orange')
        self.output_text.tag_configure('separador', foreground='#AAAAAA') # Cor mais suave para o separador

        # Novas tags para negrito em partes específicas
        self.output_text.tag_configure('negrito', font=(self.fonte_output[0], self.fonte_output[1], 'bold'))
        self.output_text.tag_configure('justificar', justify='left') # Será usado para forçar a justificação nas informações dos artigos.

        self.output_text.insert(tk.END, "Bem-vindo ao Archivist GUI! Archie está pronto para organizar seu conhecimento. 😊\n", 'sub_titulo')
        self.output_text.insert(tk.END, "Lembre-se de processar uma pasta antes de tentar as funções de análise!\n\n")


    # --- Métodos da Classe ArchivistApp (Funções de Análise e Outras Ações) ---

    def selecionar_pasta(self):
        """Função para o botão 'Navegar'."""
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.entry_pasta.delete(0, tk.END)
            self.entry_pasta.insert(0, folder_selected)

    def atualizar_contagem_artigos(self):
        """Atualiza o label com o número de artigos processados."""
        count = len(self.df_artigos) if not self.df_artigos.empty else 0
        self.label_contagem_artigos.config(text=f"Artigos Processados: {count}")

    def limpar_pesquisa(self):
        """Limpa a área de texto de saída e reseta o DataFrame e campos de filtro."""
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(tk.END, "Pesquisa e dados limpos! Archivist pronto para a próxima aventura. ✨\n", 'sucesso')
        self.df_artigos = pd.DataFrame()
        self.entry_filtro_titulo.delete(0, tk.END)
        self.entry_filtro_autor.delete(0, tk.END)
        self.entry_filtro_palavra_chave.delete(0, tk.END)
        self.atualizar_contagem_artigos()
        messagebox.showinfo("Archivist", "Pesquisa e dados internos limpos!")

    def exportar_dados_gui(self):
        """Permite ao usuário exportar o DataFrame atual para CSV ou Excel."""
        if self.df_artigos.empty:
            messagebox.showwarning("Archivist", "Não há dados para exportar. Por favor, processe uma pasta primeiro!")
            self.output_text.insert(tk.END, "\nArchie não tem dados para exportar. Processe uma pasta para ele primeiro!\n", 'aviso')
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("Excel files", "*.xlsx"), ("All files", "*.*")],
            title="Salvar Dados Processados como"
        )

        if file_path:
            try:
                if file_path.lower().endswith(".csv"):
                    self.df_artigos.to_csv(file_path, index=False, encoding='utf-8')
                    self.output_text.insert(tk.END, f"\nDados exportados com sucesso para CSV: {file_path}\n", 'sucesso')
                    messagebox.showinfo("Archivist", f"Dados exportados para CSV com sucesso! {os.path.basename(file_path)}")
                elif file_path.lower().endswith(".xlsx"):
                    self.df_artigos.to_excel(file_path, index=False, engine='openpyxl')
                    self.output_text.insert(tk.END, f"\nDados exportados com sucesso para Excel: {file_path}\n", 'sucesso')
                    messagebox.showinfo("Archivist", f"Dados exportados para Excel com sucesso! {os.path.basename(file_path)}")
                else:
                    messagebox.showwarning("Archivist", "Formato de arquivo não suportado. Use .csv ou .xlsx.")
                    self.output_text.insert(tk.END, "\nFormato de arquivo não suportado. Archie só entende CSV e XLSX!\n", 'erro')
            except Exception as e:
                messagebox.showerror("Erro de Exportação", f"Erro ao exportar os dados: {e}")
                self.output_text.insert(tk.END, f"\nErro ao exportar dados: {e}\n", 'erro')


    def exibir_artigos_gui(self):
        """Exibe todos os artigos processados em uma nova janela."""
        df_exibir = self.df_artigos
        if df_exibir.empty:
            self.output_text.insert(tk.END, "\nArchie não encontrou nenhum artigo processado.\n", 'aviso')
            messagebox.showinfo("Archivist", "Nenhum artigo processado para exibir. Processar uma pasta primeiro!")
            return

        nova_janela = tk.Toplevel()
        nova_janela.title("Artigos Processados")
        nova_janela.configure(bg=self.cor_fundo_claro)
        text_artigos = scrolledtext.ScrolledText(nova_janela, wrap=tk.WORD, font=self.fonte_output, bg=self.cor_fundo_claro, fg=self.cor_texto_escuro, relief="flat", bd=0)
        text_artigos.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)

        pd.set_option('display.max_rows', None)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.colheader_justify', 'left')
        
        text_artigos.insert(tk.END, "--- DETALHES DOS ARTIGOS PROCESSADOS ---\n\n", ('titulo_secao', 'justificar'))
        
        # Iterar sobre os artigos e formatar individualmente
        for index, row in df_exibir.iterrows():
            text_artigos.insert(tk.END, "Título: ", 'negrito')
            text_artigos.insert(tk.END, f"{row['Título'] if row['Título'] else 'N/A'}\n", 'justificar')
            text_artigos.insert(tk.END, "Autor: ", 'negrito')
            text_artigos.insert(tk.END, f"{row['Autor'] if row['Autor'] else 'N/A'}\n", 'justificar')
            text_artigos.insert(tk.END, "Palavras-Chave: ", 'negrito')
            text_artigos.insert(tk.END, f"{', '.join(row['Palavras_Chave']) if isinstance(row['Palavras_Chave'], list) else (row['Palavras_Chave'] if row['Palavras_Chave'] else 'N/A')}\n", 'justificar')
            text_artigos.insert(tk.END, f"Caminho: {os.path.basename(row['Caminho_Arquivo'])}\n\n", 'justificar') # Espaçamento
            text_artigos.insert(tk.END, "--------------------------------------------------\n\n", 'separador') # Separador e espaçamento

        text_artigos.insert(tk.END, "--- FIM DOS ARTIGOS ---\n", ('titulo_secao', 'justificar'))

        pd.reset_option('display.max_rows')
        pd.reset_option('display.max_columns')
        pd.reset_option('display.width')

    def listar_autores_gui(self):
        """Lista todos os autores únicos e a contagem de seus artigos."""
        df = self.df_artigos
        if df.empty:
            self.output_text.insert(tk.END, "\nArchie não encontrou nenhum autor.\n", 'aviso')
            messagebox.showinfo("Archivist", "Nenhum artigo processado para listar autores. Processar uma pasta primeiro!")
            return

        nova_janela = tk.Toplevel()
        nova_janela.title("Autores e Contagem de Artigos")
        nova_janela.configure(bg=self.cor_fundo_claro)
        text_autores = scrolledtext.ScrolledText(nova_janela, wrap=tk.WORD, font=self.fonte_output, bg=self.cor_fundo_claro, fg=self.cor_texto_escuro, relief="flat", bd=0)
        text_autores.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)

        if 'Autor' in df.columns and not df['Autor'].dropna().empty:
            autores_com_contagem = df.groupby('Autor').size().sort_values(ascending=False)
            text_autores.insert(tk.END, "--- AUTORES E O NÚMERO DE ARTIGOS NO ARCHIVIST ---\n\n", ('titulo_secao', 'justificar'))
            for autor, contagem in autores_com_contagem.items():
                if autor:
                    text_autores.insert(tk.END, f"- {autor}: {contagem} artigo(s)\n", 'justificar')
            if autores_com_contagem.empty:
                 text_autores.insert(tk.END, "Nenhum autor válido encontrado nos artigos processados.\n", 'aviso')
        else:
            text_autores.insert(tk.END, "Nenhum autor encontrado nos artigos processados.\n", 'aviso')
            messagebox.showinfo("Archivist", "Nenhum autor encontrado nos artigos processados.")
        text_autores.insert(tk.END, "\n--------------------------------------------------\n", 'separador')


    def contar_frequencia_termos(self):
        """Conta a frequência de todas as palavras-chave."""
        df = self.df_artigos
        if df.empty:
            self.output_text.insert(tk.END, "\nArchie está confuso! Nenhum artigo para analisar a frequência.\n", 'aviso')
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
            self.output_text.insert(tk.END, "\nArchie não encontrou palavras-chave. Artigos sem tags são como livros sem títulos!\n", 'aviso')
            return

        termos_normalizados = [remover_acentos(termo).lower() for termo in todas_palavras_chave if termo]
        contagem_termos = Counter(termos_normalizados)

        self.output_text.insert(tk.END, "\n--- AS PALAVRAS FAVORITAS DO ARCHIVIST! (TOP 10) ---\n\n", ('titulo_secao', 'justificar'))
        if contagem_termos:
            for termo, contagem in contagem_termos.most_common(10):
                self.output_text.insert(tk.END, f"- {termo}: {contagem} vezes (o Archivist ouviu isso!)\n", 'justificar')
        else:
            self.output_text.insert(tk.END, "Nenhum termo válido para exibir a frequência. Archie está um pouco quieto...\n", 'aviso')
        self.output_text.insert(tk.END, "\n--------------------------------------------------\n\n", 'separador')


    def analisar_co_ocorrencia(self):
        """Analisa a co-ocorrência de palavras-chave. Retorna pares_co_ocorrentes e contagem_termos."""
        df = self.df_artigos
        if df.empty:
            self.output_text.insert(tk.END, "\nArchie está confuso! Nenhum artigo para analisar co-ocorrência.\n", 'aviso')
            messagebox.showinfo("Archivist", "Nenhum artigo processado para analisar co-ocorrência. Processar uma pasta primeiro!")
            return {}, {}, []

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
        
        self.output_text.insert(tk.END, "\n--- OS PARCEIROS SECRETOS DO CONHECIMENTO! (TOP 10 PARES) ---\n\n", ('titulo_secao', 'justificar'))
        if pares_co_ocorrentes:
            for par, contagem in Counter(pares_co_ocorrentes).most_common(10):
                self.output_text.insert(tk.END, f"- '{par[0]}' e '{par[1]}': {contagem} vezes (uma dupla e tanto!)\n", 'justificar')
        else:
            self.output_text.insert(tk.END, "Nenhum par de palavras-chave co-ocorrente encontrado.\n", 'aviso')
        self.output_text.insert(tk.END, "\n--------------------------------------------------\n\n", 'separador')
        
        return Counter(pares_co_ocorrentes), Counter(todas_palavras_chave_normalizadas), todas_palavras_chave_normalizadas

    def sugerir_temas_pesquisa(self):
        """Sugere temas de pesquisa."""
        df = self.df_artigos
        if df.empty:
            self.output_text.insert(tk.END, "\nArchie está confuso! Nenhum artigo para sugerir temas.\n", 'aviso')
            messagebox.showinfo("Archivist", "Nenhum artigo processado para sugerir temas. Processar uma pasta primeiro!")
            return
        
        self.output_text.insert(tk.END, "\nArchie está consultando a Grande Biblioteca Secreta... 🤔\n", 'info_processamento')
        
        pares_co_ocorrentes, contagem_termos, todas_palavras_chave_normalizadas_sugestao = self.analisar_co_ocorrencia()

        if not contagem_termos:
            self.output_text.insert(tk.END, "Archie não encontrou termos para sugerir. Processar mais artigos pode ajudar a inspirá-lo!\n", 'aviso')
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
        
        termos_unicos_menos_frequentes = [termo for termo, count in contagem_termos.most_common() if count == 1]
        if len(termos_unicos_menos_frequentes) > 0:
            sugestoes.append(f"Investigue o mistério de '{termos_unicos_menos_frequentes[0]}'. Pode ser seu próximo grande achado! 🕵️‍♀️")

        for termo, count in contagem_termos.most_common(3):
            sugestoes.append(f"Que tal uma imersão profunda em '{termo}'? O conhecimento mora nos detalhes! 🔬")


        self.output_text.insert(tk.END, "\n--- AS IDEIAS GENIAIS DO ARCHIE! (E algumas piadas, claro) ---\n\n", ('titulo_secao', 'justificar'))
        if sugestoes:
            for i, sugestao in enumerate(list(set(sugestoes))[:5]):
                self.output_text.insert(tk.END, f"💡 Sugestão {i+1}: {sugestao}\n", 'justificar')
        else:
            self.output_text.insert(tk.END, "Archie está um pouco sem ideias hoje... 😅\n", 'aviso')

        self.output_text.insert(tk.END, "\nLembre-se: Estas são apenas sugestões do Archie. Ele é inteligente, mas você é o(a) Mago(a)! 😉\n", ('sub_titulo', 'justificar'))
        self.output_text.insert(tk.END, "\n--------------------------------------------------\n\n", 'separador')

    def aplicar_filtros_gui(self):
        """Aplica os filtros de pesquisa e exibe os resultados no output_text."""
        df = self.df_artigos
        if df.empty:
            self.output_text.insert(tk.END, "\nArchie precisa de artigos para filtrar! Processe uma pasta primeiro.\n", 'aviso')
            messagebox.showinfo("Archivist", "Nenhum artigo para filtrar. Processe uma pasta primeiro!")
            return

        filtro_titulo = self.entry_filtro_titulo.get().strip().lower()
        filtro_autor = self.entry_filtro_autor.get().strip().lower()
        filtro_palavra_chave = self.entry_filtro_palavra_chave.get().strip().lower()

        df_filtrado = df.copy()

        if filtro_titulo:
            df_filtrado = df_filtrado[df_filtrado['Título'].fillna('').astype(str).apply(remover_acentos).str.lower().str.contains(filtro_titulo, na=False)]
        
        if filtro_autor:
            df_filtrado = df_filtrado[df_filtrado['Autor'].fillna('').astype(str).apply(remover_acentos).str.lower().str.contains(filtro_autor, na=False)]
        
        if filtro_palavra_chave:
            # Garante que 'Palavras_Chave' é uma string e a normaliza antes de verificar
            df_filtrado = df_filtrado[
                df_filtrado['Palavras_Chave'].apply(
                    lambda x: remover_acentos(' '.join(x) if isinstance(x, list) else str(x)).lower()
                ).str.contains(filtro_palavra_chave, na=False)
            ]

        self.output_text.delete(1.0, tk.END)
        if not df_filtrado.empty:
            self.output_text.insert(tk.END, f"--- RESULTADOS DO FILTRO (Encontrados: {len(df_filtrado)} artigos) ---\n\n", ('titulo_secao', 'justificar'))
            for index, row in df_filtrado.iterrows():
                self.output_text.insert(tk.END, "Título: ", 'negrito')
                self.output_text.insert(tk.END, f"{row['Título'] if row['Título'] else 'N/A'}\n", 'justificar')
                self.output_text.insert(tk.END, "Autor: ", 'negrito')
                self.output_text.insert(tk.END, f"{row['Autor'] if row['Autor'] else 'N/A'}\n", 'justificar')
                self.output_text.insert(tk.END, "Palavras-Chave: ", 'negrito')
                self.output_text.insert(tk.END, f"{', '.join(row['Palavras_Chave']) if isinstance(row['Palavras_Chave'], list) else (row['Palavras_Chave'] if row['Palavras_Chave'] else 'N/A')}\n", 'justificar')
                self.output_text.insert(tk.END, f"Caminho: {os.path.basename(row['Caminho_Arquivo'])}\n\n", 'justificar') # Espaçamento
                self.output_text.insert(tk.END, "--------------------------------------------------\n\n", 'separador') # Separador e espaçamento
        else:
            self.output_text.insert(tk.END, "Archie não encontrou nenhum artigo que corresponda aos filtros. Tente outros termos! 🧐\n", 'aviso')
            messagebox.showinfo("Archivist", "Nenhum artigo encontrado com os filtros aplicados.")


# --- Ponto de Entrada do Programa ---
if __name__ == "__main__":
    print("Archivist: Tentando iniciar a interface gráfica...")
    try:
        root = tk.Tk()
        app = ArchivistApp(root)
        print("Archivist: Interface iniciada com sucesso. Entrando no loop principal.")
        root.mainloop()
    except Exception as e:
        print(f"Archivist ERRO CRÍTICO: Não foi possível iniciar a interface gráfica. Detalhes: {e}")
        messagebox.showerror("Erro Crítico do Archivist", f"Não foi possível iniciar a interface gráfica. Verifique o console para mais detalhes. Erro: {e}")