# arquivist_interativo_gui.py (Nova versão com GUI - Tkinter Essencial)

import os
import pandas as pd
from pypdf import PdfReader
from collections import Counter, defaultdict
import unicodedata
import tkinter as tk # Importa a biblioteca Tkinter
from tkinter import filedialog, scrolledtext, messagebox # Módulos específicos
# from colorama import init, Fore, Style # Comentamos as importações de colorama
                                        # pois não são usadas diretamente na GUI
                                        # As funções ainda podem ter Fore/Style
                                        # mas o output irá para a área de texto
                                        # da GUI, que não os interpreta.

# --- FUNÇÕES AUXILIARES E DE EXTRAÇÃO (Sem Alteração Significativa) ---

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

MARCADORES_SECOES_LOWER = [
    "título:", "autor:", "data:", "resumo:", "abstract:", "palavras-chave:",
    "keywords:", "introdução:", "metodologia:", "resultados:", "discussão:",
    "conclusão:", "referências:", "bibliografia:", "apêndice:", "anexos:",
]

def extrair_texto_de_pdf(caminho_pdf, output_widget): # Adicionamos output_widget
    """
    Extrai todo o texto de um arquivo PDF.
    """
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
    """
    Encontra a posição do próximo marcador de seção válido após 'start_pos' no texto,
    usando a lista de marcadores proibidos.
    """
    min_end_pos = len(texto_completo_lower)

    for marcador in marcadores_proibidos:
        pos_marcador = texto_completo_lower.find(marcador, start_pos)
        if pos_marcador != -1 and pos_marcador < min_end_pos:
            min_end_pos = pos_marcador
    return min_end_pos

def extrair_info_artigo(caminho_arquivo, output_widget): # Adicionamos output_widget
    """
    Lê um arquivo (TXT ou PDF) e extrai o título, resumo, autor e palavras-chave.
    """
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

# --- FUNÇÕES DE ANÁLISE (Mantidas, mas sem uso direto na GUI inicial) ---
# Elas precisarão ser adaptadas para usar a área de output da GUI quando forem chamadas.

def contar_frequencia_termos(df, output_widget): # Adicionamos output_widget
    """Conta a frequência de todas as palavras-chave."""
    if df is None or df.empty:
        output_widget.insert(tk.END, "\nArchie está confuso! Nenhum artigo para analisar a frequência.\n")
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
        output_widget.insert(tk.END, "\nArchie não encontrou palavras-chave. Artigos sem tags são como livros sem títulos!\n")
        return

    termos_normalizados = [remover_acentos(termo).lower() for termo in todas_palavras_chave]
    contagem_termos = Counter(termos_normalizados)

    output_widget.insert(tk.END, "\n--- As Palavras Favoritas do Archivist! (Top 10) ---\n")
    if contagem_termos:
        for termo, contagem in contagem_termos.most_common(10):
            output_widget.insert(tk.END, f"- {termo}: {contagem} vezes (o Archivist ouviu isso!)\n")
    else:
        output_widget.insert(tk.END, "Nenhum termo válido para exibir a frequência. Archie está um pouco quieto...\n")

def analisar_co_ocorrencia(df, output_widget): # Adicionamos output_widget
    """Analisa a co-ocorrência de palavras-chave."""
    if df is None or df.empty:
        output_widget.insert(tk.END, "\nArchie está confuso! Nenhum artigo para analisar co-ocorrência.\n")
        return

    pares_co_ocorrentes = defaultdict(int)
    todas_palavras_chave_normalizadas = []

    for lista_termos in df['Palavras_Chave']:
        if isinstance(lista_termos, list) and len(lista_termos) > 1:
            termos_normalizados_artigo = sorted([remover_acentos(termo).lower() for termo in lista_termos])
            todas_palavras_chave_normalizadas.extend(termos_normalizados_artigo)

            for i in range(len(termos_normalizados_artigo)):
                for j in range(i + 1, len(termos_normalizados_artigo)):
                    par = tuple(sorted((termos_normalizados_artigo[i], termos_normalizados_artigo[j])))
                    pares_co_ocorrentes[par] += 1
    
    output_widget.insert(tk.END, "\n--- Os Parceiros Secretos do Conhecimento! (Top 10 Pares) ---\n")
    if pares_co_ocorrentes:
        for par, contagem in Counter(pares_co_ocorrentes).most_common(10):
            output_widget.insert(tk.END, f"- '{par[0]}' e '{par[1]}': {contagem} vezes (uma dupla e tanto!)\n")
    else:
        output_widget.insert(tk.END, "Nenhum par de palavras-chave co-ocorrente encontrado.\n")
    
    return Counter(pares_co_ocorrentes), Counter(todas_palavras_chave_normalizadas)

def sugerir_temas_pesquisa(df, output_widget): # Adicionamos output_widget
    """Sugere temas de pesquisa."""
    if df is None or df.empty:
        output_widget.insert(tk.END, "\nArchie está confuso! Nenhum artigo para sugerir temas.\n")
        return
    
    output_widget.insert(tk.END, "\nArchie está consultando a Grande Biblioteca Secreta... 🤔\n")
    
    pares_co_ocorrentes, contagem_termos = analisar_co_ocorrencia(df, output_widget) # Passamos output_widget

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
            
            if pares_co_ocorrentes[par_ordenado] < 2:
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

# --- FUNÇÃO PRINCIPAL PARA PROCESSAR A PASTA (Adaptada para GUI) ---

def processar_pasta_gui(pasta_artigos_entry, output_text_widget, df_var):
    """
    Processa todos os arquivos TXT e PDF em uma pasta e atualiza o DataFrame,
    enviando feedback para a GUI.
    """
    pasta_artigos = pasta_artigos_entry.get().strip()
    output_text_widget.delete(1.0, tk.END) # Limpa o output anterior

    if not os.path.exists(pasta_artigos):
        output_text_widget.insert(tk.END, f"Erro: A pasta '{pasta_artigos}' não foi encontrada.\n")
        messagebox.showerror("Erro do Archivist", f"A pasta '{pasta_artigos}' não foi encontrada. Archie está usando seus óculos de leitura! 🦉")
        df_var.set(pd.DataFrame()) # Define como DataFrame vazio
        return

    dados_artigos = []
    output_text_widget.insert(tk.END, f"Archie está abrindo os livros em: {pasta_artigos}\n")
    
    for nome_arquivo in os.listdir(pasta_artigos):
        if nome_arquivo.lower().endswith((".txt", ".pdf")):
            caminho_completo_arquivo = os.path.join(pasta_artigos, nome_arquivo)
            output_text_widget.insert(tk.END, f"  Lendo: {nome_arquivo}...\n")
            output_text_widget.see(tk.END) # Rola para o final
            output_text_widget.update_idletasks() # Atualiza a GUI imediatamente

            info = extrair_info_artigo(caminho_completo_arquivo, output_text_widget)
            if info:
                dados_artigos.append(info)
            else:
                output_text_widget.insert(tk.END, f"  Hmm, Archie não entendeu muito bem: {nome_arquivo} (pulando este).\n")
                output_text_widget.see(tk.END)
                output_text_widget.update_idletasks()

    if dados_artigos:
        df = pd.DataFrame(dados_artigos)
        df_var.set(df) # Armazena o DataFrame na variável Tkinter
        output_text_widget.insert(tk.END, "\n--- Processamento Concluído! 🎉 O conhecimento foi ARMado! ---\n")
        output_text_widget.see(tk.END)
        messagebox.showinfo("Archivist Concluído", "Processamento de artigos finalizado! 🎉")

        nome_csv = "resumo_artigos.csv"
        df.to_csv(nome_csv, index=False, encoding='utf-8')
        output_text_widget.insert(tk.END, f"Dados salvos em '{nome_csv}' com sucesso!\n")
    else:
        output_text_widget.insert(tk.END, "\nNenhum artigo .txt ou .pdf foi encontrado ou processado com sucesso.\n")
        messagebox.showwarning("Archivist Aviso", "Nenhum artigo encontrado ou processado com sucesso. Archie está com o mapa vazio!")
        df_var.set(pd.DataFrame()) # Define como DataFrame vazio

# --- FUNÇÃO DA GUI PRINCIPAL ---

def criar_gui():
    """Cria a interface gráfica principal do Archivist."""
    root = tk.Tk()
    root.title("Archivist - Seu Assistente de Pesquisa (com Archie!)")
    root.geometry("800x600") # Tamanho inicial da janela

    # Variável para armazenar o DataFrame dos artigos (acessível globalmente na GUI)
    # df_artigos é um tipo de variável especial do Tkinter para gerenciar dados
    df_artigos_var = tk.Variable(value=pd.DataFrame())

    # --- Frame para a entrada da pasta ---
    frame_pasta = tk.Frame(root, padx=10, pady=10)
    frame_pasta.pack(pady=5, fill=tk.X)

    label_pasta = tk.Label(frame_pasta, text="Caminho da Pasta de Artigos:", font=("Arial", 10, "bold"))
    label_pasta.pack(side=tk.LEFT, padx=5)

    entry_pasta = tk.Entry(frame_pasta, width=50, font=("Arial", 10))
    entry_pasta.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
    entry_pasta.insert(0, "artigos_exemplo") # Valor padrão para a pasta

    # Botão para abrir o diálogo de seleção de pasta
    def selecionar_pasta():
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            entry_pasta.delete(0, tk.END)
            entry_pasta.insert(0, folder_selected)

    btn_selecionar_pasta = tk.Button(frame_pasta, text="Navegar", command=selecionar_pasta, font=("Arial", 10))
    btn_selecionar_pasta.pack(side=tk.LEFT, padx=5)

    # --- Botão Processar ---
    btn_processar = tk.Button(root, text="Processar Artigos (Archie em Ação!)",
                              command=lambda: processar_pasta_gui(entry_pasta, output_text, df_artigos_var),
                              font=("Arial", 12, "bold"), bg="#9370DB", fg="white",
                              activebackground="#8A2BE2", activeforeground="white")
    btn_processar.pack(pady=10)

    # --- Área de Output de Status (ScrolledText para ter scroll) ---
    output_text = scrolledtext.ScrolledText(root, width=90, height=20, wrap=tk.WORD, font=("Consolas", 9), bg="#F8F8F8", fg="#333333")
    output_text.pack(pady=10, padx=10, expand=True, fill=tk.BOTH)
    output_text.insert(tk.END, "Bem-vindo ao Archivist GUI! Archie está pronto para organizar seu conhecimento. 😊\n")

    # --- Botão Sair ---
    btn_sair = tk.Button(root, text="Sair do Archivist", command=root.quit,
                          font=("Arial", 10), bg="#FF6347", fg="white",
                          activebackground="#FF4500", activeforeground="white")
    btn_sair.pack(pady=5)

    root.mainloop() # Inicia o loop principal da GUI

# --- Ponto de Entrada do Programa (Agora chamando a GUI) ---
if __name__ == "__main__":
    criar_gui()