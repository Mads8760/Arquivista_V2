import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns
import threading
import queue
import os
import sys
import subprocess
from collections import Counter
from pdf_processador import processar_pasta_pdfs

class AppArquivista:
    def __init__(self, root):
        self.root = root
        self.root.title("Agente Arquivista")
        self.root.geometry("1200x900")
        self.root.minsize(1000, 700)
        
        self._after_id = None
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.pasta_selecionada = tk.StringVar()
        self.status_processamento = tk.StringVar(value="Aguardando seleção de pasta...")
        self.resultados_df = None
        self.df_filtrado = None
        self.queue = queue.Queue()
        
        self.ultima_coluna_ordenada = None
        self.ordem_reversa = False

        self.filtro_titulo = tk.StringVar()
        self.filtro_autor = tk.StringVar()
        self.filtro_ano = tk.StringVar()
        self.filtro_palavras_chave = tk.StringVar()

        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.configurar_estilos()
        self.criar_widgets()

        self._after_id = self.root.after(100, self.check_queue)

    def configurar_estilos(self):
        """Define todos os estilos personalizados para a aplicação."""
        COR_FUNDO_PRINCIPAL = "#8D704E"
        COR_FUNDO_FRAME = "#8B7461"
        COR_FUNDO_ABA = "#997c57"
        COR_TEXTO_TITULO = "#DAD6D6"
        COR_TEXTO_NORMAL = "#EEEEEE"
        COR_DESTAQUE_BOTAO = "#8B703A"
        COR_DESTAQUE_HOVER = "#927845"
        COR_TEXTO_BOTAO = "#000000"
        
        FONTE_TITULO_APP = ("Georgia", 24, "bold")
        FONTE_TITULO_SECUNDARIO = ("Georgia", 13, "bold")
        FONTE_NORMAL = ("Georgia", 10)
        FONTE_BOTAO = ("Georgia", 10, "bold")
        self.FONTE_LEMA = ("Georgia", 8, "italic")

        self.root.configure(background=COR_FUNDO_PRINCIPAL)
        self.style.configure('TFrame', background=COR_FUNDO_PRINCIPAL)
        self.style.configure('TLabelFrame', background=COR_FUNDO_FRAME, borderwidth=1, relief="solid")
        self.style.configure('TLabelFrame.Label', background=COR_FUNDO_PRINCIPAL, foreground=COR_TEXTO_TITULO, font=FONTE_TITULO_SECUNDARIO, padding=(10, 5))
        self.style.configure('TLabel', background=COR_FUNDO_FRAME, foreground=COR_TEXTO_NORMAL, font=FONTE_NORMAL)
        self.style.configure('Header.TLabel', background=COR_FUNDO_PRINCIPAL)
        self.style.configure('Tab.TLabel', background=COR_FUNDO_ABA, foreground=COR_TEXTO_TITULO, font=FONTE_NORMAL)
        self.style.configure('TButton', background=COR_DESTAQUE_BOTAO, foreground=COR_TEXTO_BOTAO, font=FONTE_BOTAO, padding=5, borderwidth=0)
        self.style.map('TButton', background=[('active', COR_DESTAQUE_HOVER)])
        self.style.configure("Treeview", background=COR_FUNDO_FRAME, foreground=COR_TEXTO_TITULO, fieldbackground=COR_FUNDO_FRAME, rowheight=25, font=FONTE_NORMAL)
        self.style.map("Treeview", background=[('selected', COR_DESTAQUE_BOTAO)], foreground=[('selected', COR_TEXTO_BOTAO)])
        self.style.configure("Treeview.Heading", font=FONTE_BOTAO, padding=10, background=COR_FUNDO_PRINCIPAL, foreground=COR_TEXTO_TITULO, relief="raised")
        self.style.map("Treeview.Heading", background=[('active', '#7e6ba9')])
        self.style.configure('TNotebook', background=COR_FUNDO_PRINCIPAL, borderwidth=0)
        self.style.configure('TNotebook.Tab', background=COR_FUNDO_ABA, foreground=COR_TEXTO_NORMAL, font=FONTE_NORMAL, padding=[15, 5])
        self.style.map('TNotebook.Tab', background=[('selected', COR_FUNDO_FRAME)], foreground=[('selected', 'white')])
        self.style.configure("green.Horizontal.TProgressbar", background=COR_DESTAQUE_BOTAO)

    def criar_widgets(self):
        """Cria e posiciona todos os widgets na janela principal."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)

        # CABEÇALHO
        header_frame = ttk.Frame(main_frame, style='Header.TFrame')
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.columnconfigure(0, weight=1) 
        header_frame.columnconfigure(3, weight=1) 

        # --- MUDANÇA DE LAYOUT: Textos à esquerda, imagem à direita ---
        mascote_frame = ttk.Frame(header_frame, style='Header.TFrame')
        mascote_frame.grid(row=0, column=1, padx=10)

        # Textos do mascote (agora na coluna 0)
        ttk.Label(mascote_frame, text="Archie", font=("Georgia", 12, "bold"), foreground='#f5f5f5', style='Header.TLabel').grid(row=0, column=0, padx=5, sticky='se')
        ttk.Label(mascote_frame, text='"O conhecimento é a maior arma que temos"', font=self.FONTE_LEMA, foreground='#e0e0e0', style='Header.TLabel').grid(row=1, column=0, padx=5, sticky='ne')

        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            image_path = os.path.join(script_dir, "assets", "mascote.png")
            img_pil = Image.open(image_path) 
            img_pil = img_pil.resize((60, 60), Image.Resampling.LANCZOS)
            self.mascote_image = ImageTk.PhotoImage(img_pil)
            # Imagem do mascote (agora na coluna 1)
            mascote_label = ttk.Label(mascote_frame, image=self.mascote_image, style='Header.TLabel')
            mascote_label.grid(row=0, column=1, rowspan=2, padx=5)
        except Exception as e:
            messagebox.showwarning("Mascote não encontrado", f"Não foi possível carregar 'mascote.png' da pasta 'assets'.\n\nErro: {e}")
        
        # Título principal da aplicação
        ttk.Label(header_frame, text="Agente Arquivista", font=("Georgia", 24, "bold"), foreground='#f5f5f5', anchor=tk.CENTER, style='Header.TLabel').grid(row=0, column=2)

        # NOTEBOOK DE CONTROLES
        notebook_controles = ttk.Notebook(main_frame)
        notebook_controles.grid(row=1, column=0, sticky='ew', pady=5)
        frame_aba_pasta = ttk.Frame(notebook_controles, padding=10)
        frame_aba_processamento = ttk.Frame(notebook_controles, padding=10)
        frame_aba_filtros = ttk.Frame(notebook_controles, padding=10)
        notebook_controles.add(frame_aba_pasta, text='   1. Seleção de Pasta   ')
        notebook_controles.add(frame_aba_processamento, text='   2. Processamento   ')
        notebook_controles.add(frame_aba_filtros, text='   3. Filtros de Análise   ')
        
        # Conteúdo da Aba 1: Seleção de Pasta
        frame_aba_pasta.columnconfigure(1, weight=1)
        ttk.Label(frame_aba_pasta, text="Pasta dos PDFs:", style='Tab.TLabel').grid(row=0, column=0, padx=5, pady=5, sticky="w")
        ttk.Entry(frame_aba_pasta, textvariable=self.pasta_selecionada, state='readonly', width=80).grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(frame_aba_pasta, text="Procurar", command=self.selecionar_pasta).grid(row=0, column=2, padx=5, pady=5)
        
        # Conteúdo da Aba 2: Processamento
        frame_aba_processamento.columnconfigure(0, weight=1)
        self.btn_processar = ttk.Button(frame_aba_processamento, text="Processar PDFs", command=self.iniciar_processamento)
        self.btn_processar.pack(pady=5)
        self.progress_bar = ttk.Progressbar(frame_aba_processamento, orient='horizontal', mode='determinate', length=300, style="green.Horizontal.TProgressbar")
        status_label = ttk.Label(frame_aba_processamento, textvariable=self.status_processamento, wraplength=700, justify=tk.CENTER, style='Tab.TLabel')
        status_label.pack(pady=5)
        
        # Conteúdo da Aba 3: Filtros
        frame_aba_filtros.columnconfigure(1, weight=1)
        ttk.Label(frame_aba_filtros, text="Título:", font=("Georgia", 10, "bold"), style='Tab.TLabel').grid(row=0, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(frame_aba_filtros, textvariable=self.filtro_titulo, width=50).grid(row=0, column=1, padx=5, pady=2, sticky="ew")
        ttk.Label(frame_aba_filtros, text="Autor:", font=("Georgia", 10, "bold"), style='Tab.TLabel').grid(row=1, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(frame_aba_filtros, textvariable=self.filtro_autor, width=50).grid(row=1, column=1, padx=5, pady=2, sticky="ew")
        ttk.Label(frame_aba_filtros, text="Ano:", font=("Georgia", 10, "bold"), style='Tab.TLabel').grid(row=2, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(frame_aba_filtros, textvariable=self.filtro_ano, width=50).grid(row=2, column=1, padx=5, pady=2, sticky="ew")
        ttk.Label(frame_aba_filtros, text="Palavra-Chave:", font=("Georgia", 10, "bold"), style='Tab.TLabel').grid(row=3, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(frame_aba_filtros, textvariable=self.filtro_palavras_chave, width=50).grid(row=3, column=1, padx=5, pady=2, sticky="ew")
        botoes_filtro_frame = ttk.Frame(frame_aba_filtros)
        botoes_filtro_frame.grid(row=0, column=2, rowspan=4, padx=20, pady=5)
        ttk.Button(botoes_filtro_frame, text="Aplicar Filtros", command=self.aplicar_filtros).pack(fill='x', pady=5)
        ttk.Button(botoes_filtro_frame, text="Limpar Filtros", command=self.limpar_filtros).pack(fill='x', pady=5)

        # NOTEBOOK DE DADOS
        notebook_dados = ttk.Notebook(main_frame)
        notebook_dados.grid(row=2, column=0, sticky='nsew', pady=5)
        
        aba_tabela = ttk.Frame(notebook_dados, padding=10)
        notebook_dados.add(aba_tabela, text='   Tabela de Resultados   ')
        aba_tabela.rowconfigure(0, weight=1)
        aba_tabela.columnconfigure(0, weight=1)
        
        self.colunas_tabela = {"arquivo": "Arquivo", "titulo": "Título", "autor": "Autor", "ano": "Ano"}
        self.tree = ttk.Treeview(aba_tabela, columns=list(self.colunas_tabela.keys()), show="headings")
        self.tree.bind("<Double-1>", self.abrir_pdf_selecionado)
        for col, nome_exibido in self.colunas_tabela.items():
            self.tree.heading(col, text=nome_exibido, command=lambda c=col: self.ordenar_por_coluna(c))
        self.tree.column("arquivo", width=200, anchor="w")
        self.tree.column("titulo", width=250, anchor="w")
        self.tree.column("autor", width=150, anchor="w")
        self.tree.column("ano", width=70, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(aba_tabela, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        aba_graficos = ttk.Frame(notebook_dados, padding=10)
        notebook_dados.add(aba_graficos, text='   Visualização Gráfica   ')
        aba_graficos.rowconfigure(0, weight=1)
        aba_graficos.columnconfigure(0, weight=1)
        
        self.fig, self.ax = plt.subplots(figsize=(12, 5))
        self.canvas = FigureCanvasTkAgg(self.fig, master=aba_graficos)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        # Seção de Exportar
        export_frame = ttk.Frame(main_frame)
        export_frame.grid(row=3, column=0, sticky="e", pady=5, padx=5)
        ttk.Button(export_frame, text="Exportar Resultados para CSV", command=self.exportar_resultados).pack()

    def on_closing(self):
        if self._after_id: self.root.after_cancel(self._after_id)
        self.root.destroy()

    def selecionar_pasta(self):
        pasta = filedialog.askdirectory()
        if pasta:
            self.pasta_selecionada.set(pasta)
            self.status_processamento.set(f"Pasta selecionada. Clique para processar.")
            self.limpar_resultados_e_filtros()
            
    def iniciar_processamento(self):
        pasta = self.pasta_selecionada.get()
        if not pasta or not os.path.isdir(pasta):
            messagebox.showwarning("Aviso", "Por favor, selecione uma pasta válida primeiro.")
            return
        self.status_processamento.set("Preparando para processar...")
        self.progress_bar.pack(pady=10, fill='x', padx=20)
        self.root.update_idletasks()
        self.btn_processar.config(state="disabled")
        thread = threading.Thread(target=self.processar_pdfs_thread, args=(pasta,))
        thread.daemon = True
        thread.start()

    def processar_pdfs_thread(self, pasta):
        try:
            df_resultados = processar_pasta_pdfs(pasta, update_status_callback=self.update_status_callback)
            self.queue.put(("success", df_resultados))
        except Exception as e:
            self.queue.put(("error", str(e)))
        finally:
            self.queue.put(("enable_button",))
            
    def update_status_callback(self, message_tuple):
        self.queue.put(message_tuple)
        
    def check_queue(self):
        try:
            while True:
                item = self.queue.get_nowait()
                msg_type = item[0]
                data = item[1:]
                if msg_type == "progress":
                    current, total, filename = data
                    progress_value = (current / total) * 100
                    self.progress_bar['value'] = progress_value
                    self.status_processamento.set(f"Processando [{current}/{total}]: {filename}")
                elif msg_type == "status":
                    self.status_processamento.set(data[0])
                elif msg_type == "success":
                    self.progress_bar.pack_forget()
                    self.resultados_df = data[0]
                    self.df_filtrado = self.resultados_df.copy()
                    self.exibir_resultados(self.df_filtrado)
                    self.status_processamento.set(f"Processamento concluído! {len(self.resultados_df)} artigos carregados.")
                elif msg_type == "error":
                    self.progress_bar.pack_forget()
                    messagebox.showerror("Erro de Processamento", f"Ocorreu um erro: {data[0]}")
                    self.status_processamento.set(f"Erro no processamento.")
                elif msg_type == "enable_button":
                    self.btn_processar.config(state="normal")
        except queue.Empty:
            pass
        finally:
            self._after_id = self.root.after(100, self.check_queue)
    
    def exibir_resultados(self, df):
        self.atualizar_tabela(df)
        self.gerar_graficos(df)
        if len(df) > 0:
            self.status_processamento.set(f"Exibindo {len(df)} resultados.")

    def atualizar_tabela(self, df):
        for item in self.tree.get_children():
            self.tree.delete(item)
        if df.empty:
            return
        for index, row in df.iterrows():
            valores = [row.get(col, '') for col in self.colunas_tabela]
            self.tree.insert("", tk.END, values=valores)
            
    def ordenar_por_coluna(self, col):
        if self.df_filtrado is None or self.df_filtrado.empty:
            return
        if col == self.ultima_coluna_ordenada:
            self.ordem_reversa = not self.ordem_reversa
        else:
            self.ultima_coluna_ordenada = col
            self.ordem_reversa = False
        try:
            df_ordenado = self.df_filtrado.sort_values(by=col, ascending=not self.ordem_reversa, na_position='last', key=lambda x: x.astype(str))
            self.atualizar_tabela(df_ordenado)
        except Exception as e:
            messagebox.showerror("Erro de Ordenação", f"Não foi possível ordenar por esta coluna.\nErro: {e}")

    def abrir_pdf_selecionado(self, event):
        item_id = self.tree.focus()
        if not item_id: return
        try:
            item_values = self.tree.item(item_id, 'values')
            nome_arquivo = item_values[0]
            pasta_base = self.pasta_selecionada.get()
            if not pasta_base or not nome_arquivo:
                messagebox.showwarning("Aviso", "Caminho da pasta ou nome do arquivo inválido.")
                return
            caminho_completo = os.path.join(pasta_base, nome_arquivo)
            if not os.path.exists(caminho_completo):
                messagebox.showerror("Erro", f"Arquivo não encontrado:\n{caminho_completo}")
                return
            if sys.platform == "win32":
                os.startfile(caminho_completo)
            elif sys.platform == "darwin":
                subprocess.run(["open", caminho_completo], check=True)
            else:
                subprocess.run(["xdg-open", caminho_completo], check=True)
        except Exception as e:
            messagebox.showerror("Erro ao Abrir Arquivo", f"Não foi possível abrir o PDF.\nErro: {e}")
            
    def aplicar_filtros(self):
        if self.resultados_df is None: return
        df_temp = self.resultados_df.copy()
        try:
            if self.filtro_titulo.get(): df_temp = df_temp[df_temp['titulo'].str.contains(self.filtro_titulo.get(), case=False, na=False)]
            if self.filtro_autor.get(): df_temp = df_temp[df_temp['autor'].str.contains(self.filtro_autor.get(), case=False, na=False)]
            if self.filtro_ano.get(): df_temp = df_temp[df_temp['ano'] == int(self.filtro_ano.get())]
            if self.filtro_palavras_chave.get():
                termos = [t.strip().lower() for t in self.filtro_palavras_chave.get().split(',') if t.strip()]
                if termos: df_temp = df_temp[df_temp['palavras_chave'].apply(lambda kws: isinstance(kws, list) and any(t in kw.lower() for kw in kws for t in termos))]
            self.df_filtrado = df_temp
            self.exibir_resultados(self.df_filtrado)
        except Exception as e:
            messagebox.showerror("Erro ao Filtrar", f"Ocorreu um erro ao aplicar os filtros: {e}")

    def limpar_filtros(self):
        self.filtro_titulo.set("")
        self.filtro_autor.set("")
        self.filtro_ano.set("")
        self.filtro_palavras_chave.set("")
        if self.resultados_df is not None:
            self.df_filtrado = self.resultados_df.copy()
            self.exibir_resultados(self.df_filtrado)
    
    def limpar_resultados_e_filtros(self):
        self.limpar_filtros()
        for item in self.tree.get_children():
            self.tree.delete(item)
        if hasattr(self, 'fig'):
            self.fig.clear()
            self.canvas.draw_idle()
        self.resultados_df = None
        self.df_filtrado = None
        self.status_processamento.set("Aguardando seleção de pasta...")

    def gerar_graficos(self, df):
        self.fig.clear() 
        self.fig.patch.set_facecolor("#c0ac8d")
        if df.empty:
            self.fig.text(0.5, 0.5, 'Nenhum dado para gerar gráficos.', ha='center', va='center', color='#f5f5f5', fontsize=12)
            self.canvas.draw_idle()
            return
        
        self.fig.subplots_adjust(left=0.3, bottom=0.2, right=0.98, top=0.85, wspace=0.8)
        ax_color = "#ffffff"
        text_color = "#fafafa"
        title_font = {'family': 'Georgia', 'color': "#464646", 'weight': 'bold', 'size': 14}
        ax1 = self.fig.add_subplot(1, 3, 1)
        ax1.set_facecolor(ax_color)
        if 'autor' in df.columns and not df['autor'].dropna().empty:
            all_authors = [author.strip() for entry in df['autor'].dropna() for author in entry.split(' | ') if author.strip()]
            if all_authors:
                top_autores = pd.Series(all_authors).value_counts().head(5)
                sns.barplot(x=top_autores.values, y=top_autores.index, hue=top_autores.index, palette='magma', ax=ax1, legend=False)
                ax1.set_title('Top 5 Autores', fontdict=title_font)
                ax1.tick_params(axis='y', labelsize=10, colors=text_color)
                ax1.tick_params(axis='x', labelsize=10, colors=text_color)
        ax2 = self.fig.add_subplot(1, 3, 2)
        ax2.set_facecolor(ax_color)
        if 'ano' in df.columns and not df['ano'].dropna().empty:
            top_anos = df['ano'].dropna().astype(int).value_counts().head(5).sort_index()
            sns.barplot(x=top_anos.values, y=top_anos.index.astype(str), hue=top_anos.index.astype(str), palette='plasma', ax=ax2, legend=False)
            ax2.set_title('Top 5 Anos', fontdict=title_font)
            ax2.tick_params(axis='y', labelsize=10, colors=text_color)
            ax2.tick_params(axis='x', labelsize=10, colors=text_color, rotation=45)
        ax3 = self.fig.add_subplot(1, 3, 3)
        ax3.set_facecolor(ax_color)
        if 'palavras_chave' in df.columns:
            all_keywords = [kw.lower() for sublist in df['palavras_chave'].dropna() if isinstance(sublist, list) for kw in sublist]
            if all_keywords:
                top_keywords = Counter(all_keywords).most_common(10)
                if top_keywords:
                    keywords_df = pd.DataFrame(top_keywords, columns=['Palavra', 'Frequência'])
                    sns.barplot(x='Frequência', y='Palavra', hue='Palavra', data=keywords_df, palette='viridis', ax=ax3, legend=False)
                    ax3.set_title('Top 10 Palavras-Chave', fontdict=title_font)
                    ax3.tick_params(axis='y', labelsize=10, colors=text_color)
                    ax3.tick_params(axis='x', labelsize=10, colors=text_color)
        self.canvas.draw_idle()

    def exportar_resultados(self):
        df_to_export = self.df_filtrado if self.df_filtrado is not None else self.resultados_df
        if df_to_export is None or df_to_export.empty:
            messagebox.showwarning("Aviso", "Não há resultados para exportar.")
            return
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("Arquivos CSV", "*.csv")], title="Salvar Resultados Como")
        if file_path:
            try:
                df_export_copy = df_to_export.copy()
                if 'palavras_chave' in df_export_copy.columns:
                    df_export_copy['palavras_chave'] = df_export_copy['palavras_chave'].apply(lambda x: ", ".join(x) if isinstance(x, list) else "")
                df_export_copy.to_csv(file_path, index=False, encoding='utf-8-sig')
                messagebox.showinfo("Sucesso", f"Resultados exportados para:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Erro ao Exportar", f"Ocorreu um erro ao salvar o arquivo: {e}")

if __name__ == "__main__":
    plt.switch_backend('TkAgg')
    root = tk.Tk()
    app = AppArquivista(root)
    root.mainloop()