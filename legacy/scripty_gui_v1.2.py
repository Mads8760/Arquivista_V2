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
        # ... (seu tema de cores favorito aqui) ...
        # Exemplo: Tema "Ametista e Vinho"
        COR_FUNDO_PRINCIPAL = "#534239"
        COR_FUNDO_FRAME = "#8a715c"
        COR_TEXTO_TITULO = '#f5f5f5'
        COR_TEXTO_NORMAL = '#e0e0e0'
        COR_DESTAQUE_BOTAO = "#633939"
        COR_DESTAQUE_HOVER = "#864a4a"
        COR_TEXTO_BOTAO = '#ffffff'
        FONTE_TITULO = ("Georgia", 12, "bold")
        FONTE_NORMAL = ("Georgia", 10)
        FONTE_BOTAO = ("Georgia", 10, "bold")

        self.root.configure(background=COR_FUNDO_PRINCIPAL)
        self.style.configure('TFrame', background=COR_FUNDO_PRINCIPAL)
        self.style.configure('TLabelFrame', background=COR_FUNDO_FRAME, borderwidth=1, relief="solid")
        self.style.configure('TLabelFrame.Label', background=COR_FUNDO_PRINCIPAL, foreground=COR_TEXTO_TITULO, font=FONTE_TITULO, padding=(10, 5))
        self.style.configure('TLabel', background=COR_FUNDO_FRAME, foreground=COR_TEXTO_NORMAL, font=FONTE_NORMAL)
        self.style.configure('Header.TLabel', background=COR_FUNDO_PRINCIPAL)
        self.style.configure('TButton', background=COR_DESTAQUE_BOTAO, foreground=COR_TEXTO_BOTAO, font=FONTE_BOTAO, padding=5, borderwidth=0)
        self.style.map('TButton', background=[('active', COR_DESTAQUE_HOVER)])
        self.style.configure("Treeview", background=COR_FUNDO_FRAME, foreground=COR_TEXTO_TITULO, fieldbackground=COR_FUNDO_FRAME, rowheight=25, font=FONTE_NORMAL)
        self.style.map("Treeview", background=[('selected', COR_DESTAQUE_BOTAO)], foreground=[('selected', COR_TEXTO_BOTAO)])
        self.style.configure("Treeview.Heading", font=FONTE_BOTAO, padding=10, background=COR_FUNDO_PRINCIPAL, foreground=COR_TEXTO_TITULO, relief="raised")
        # Estilo para a Barra de Progresso
        self.style.configure("green.Horizontal.TProgressbar", background=COR_DESTAQUE_BOTAO)

    def criar_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1) 
        main_frame.rowconfigure(5, weight=3) 

        header_frame = ttk.Frame(main_frame, style='Header.TFrame')
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.columnconfigure(0, weight=1) 
        header_frame.columnconfigure(3, weight=1) 
        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            image_path = os.path.join(script_dir, "assets", "mascote.png")
            img_pil = Image.open(image_path) 
            img_pil = img_pil.resize((60, 60), Image.Resampling.LANCZOS)
            self.mascote_image = ImageTk.PhotoImage(img_pil)
            mascote_label = ttk.Label(header_frame, image=self.mascote_image, style='Header.TLabel')
            mascote_label.grid(row=0, column=1, padx=10)
        except Exception as e:
            messagebox.showwarning("Mascote não encontrado", f"Não foi possível carregar 'mascote.png'.\nErro: {e}")
        ttk.Label(header_frame, text="Agente Arquivista", font=("Georgia", 24, "bold"), foreground='#f5f5f5', anchor=tk.CENTER, style='Header.TLabel').grid(row=0, column=2)

        pasta_frame = ttk.LabelFrame(main_frame, text="1. Seleção de Pasta", padding="10")
        pasta_frame.grid(row=1, column=0, sticky="ew", pady=5)
        pasta_frame.columnconfigure(1, weight=1)
        ttk.Label(pasta_frame, text="Pasta dos PDFs:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        ttk.Entry(pasta_frame, textvariable=self.pasta_selecionada, state='readonly', width=80).grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(pasta_frame, text="Procurar", command=self.selecionar_pasta).grid(row=0, column=2, padx=5, pady=5)
        
        process_frame = ttk.LabelFrame(main_frame, text="2. Iniciar Processamento", padding="10")
        process_frame.grid(row=2, column=0, sticky="ew", pady=5)
        process_frame.columnconfigure(0, weight=1)
        self.btn_processar = ttk.Button(process_frame, text="Processar PDFs", command=self.iniciar_processamento)
        self.btn_processar.pack(pady=5)
        self.progress_bar = ttk.Progressbar(process_frame, orient='horizontal', mode='determinate', length=300, style="green.Horizontal.TProgressbar")
        ttk.Label(process_frame, text="", textvariable=self.status_processamento, wraplength=700, justify=tk.CENTER).pack(pady=5)

        # ... (O resto da criação dos widgets continua, é longo mas não tem mais mudanças) ...
        # (Copie e cole a partir da sua versão anterior para garantir que nada se perca)
        filtros_frame = ttk.LabelFrame(main_frame, text="3. Filtros de Análise", padding="10")
        filtros_frame.grid(row=3, column=0, sticky="ew", pady=5)
        filtros_frame.columnconfigure(1, weight=1)
        ttk.Label(filtros_frame, text="Título:", font=("Georgia", 10, "bold")).grid(row=0, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(filtros_frame, textvariable=self.filtro_titulo, width=50).grid(row=0, column=1, padx=5, pady=2, sticky="ew")
        ttk.Label(filtros_frame, text="Autor:", font=("Georgia", 10, "bold")).grid(row=1, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(filtros_frame, textvariable=self.filtro_autor, width=50).grid(row=1, column=1, padx=5, pady=2, sticky="ew")
        ttk.Label(filtros_frame, text="Ano:", font=("Georgia", 10, "bold")).grid(row=2, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(filtros_frame, textvariable=self.filtro_ano, width=50).grid(row=2, column=1, padx=5, pady=2, sticky="ew")
        ttk.Label(filtros_frame, text="Palavra-Chave:", font=("Georgia", 10, "bold")).grid(row=3, column=0, padx=5, pady=2, sticky="w")
        ttk.Entry(filtros_frame, textvariable=self.filtro_palavras_chave, width=50).grid(row=3, column=1, padx=5, pady=2, sticky="ew")
        botoes_filtro_frame = ttk.Frame(filtros_frame)
        botoes_filtro_frame.grid(row=0, column=2, rowspan=4, padx=10, pady=5, sticky="ns")
        ttk.Button(botoes_filtro_frame, text="Aplicar Filtros", command=self.aplicar_filtros).pack(pady=5)
        ttk.Button(botoes_filtro_frame, text="Limpar Filtros", command=self.limpar_filtros).pack(pady=5)
        self.tree_frame = ttk.LabelFrame(main_frame, text="4. Resultados", padding="10")
        self.tree_frame.grid(row=4, column=0, sticky="nsew", pady=5)
        self.tree_frame.rowconfigure(0, weight=1)
        self.tree_frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(self.tree_frame, columns=("PDF", "Título", "Autor", "Ano", "Palavras-Chave"), show="headings")
        self.tree.heading("PDF", text="Arquivo")
        self.tree.heading("Título", text="Título")
        self.tree.heading("Autor", text="Autor")
        self.tree.heading("Ano", text="Ano")
        self.tree.heading("Palavras-Chave", text="Palavras-Chave")
        self.tree.column("PDF", width=200, anchor="w")
        self.tree.column("Título", width=250, anchor="w")
        self.tree.column("Autor", width=150, anchor="w")
        self.tree.column("Ano", width=70, anchor="center")
        self.tree.column("Palavras-Chave", width=300, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.graficos_frame = ttk.LabelFrame(main_frame, text="5. Visualização de Dados", padding="10")
        self.graficos_frame.grid(row=5, column=0, sticky="nsew", pady=5)
        self.graficos_frame.columnconfigure(0, weight=1)
        self.graficos_frame.rowconfigure(0, weight=1)
        self.fig, self.ax = plt.subplots(figsize=(12, 5))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.graficos_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)
        export_frame = ttk.Frame(main_frame)
        export_frame.grid(row=6, column=0, sticky="ew", pady=5)
        export_frame.columnconfigure(0, weight=1)
        ttk.Button(export_frame, text="Exportar Resultados (CSV)", command=self.exportar_resultados).pack(pady=5)
    
    def gerar_graficos(self, df):
        self.fig.clear() 
        self.fig.patch.set_facecolor('#eef2f9') # Fundo Azul muito claro
        if df.empty:
            self.fig.text(0.5, 0.5, 'Nenhum dado para gerar gráficos.', ha='center', va='center', color='#333333', fontsize=12)
            self.canvas.draw_idle()
            return

        self.fig.subplots_adjust(left=0.3, bottom=0.2, right=0.98, top=0.9, wspace=0.8)

        ax_color = '#ffffff'
        text_color = '#333333'
        title_color = '#1e3a5f'

        # Gráfico 1: Autores
        ax1 = self.fig.add_subplot(1, 3, 1)
        ax1.set_facecolor(ax_color)
        if 'autor' in df.columns and not df['autor'].dropna().empty:
            all_authors = [author.strip() for entry in df['autor'].dropna() for author in entry.split(' | ') if author.strip()]
            if all_authors:
                top_autores = pd.Series(all_authors).value_counts().head(5)
                sns.barplot(x=top_autores.values, y=top_autores.index, hue=top_autores.index, palette='Blues_r', ax=ax1, legend=False)
                ax1.set_title('Top 5 Autores', color=title_color, fontweight='bold')
                ax1.tick_params(axis='y', labelsize=9, colors=text_color)
                ax1.tick_params(axis='x', colors=text_color)

        # Gráfico 2: Anos
        ax2 = self.fig.add_subplot(1, 3, 2)
        ax2.set_facecolor(ax_color)
        if 'ano' in df.columns and not df['ano'].dropna().empty:
            top_anos = df['ano'].dropna().astype(int).value_counts().head(5).sort_index()
            sns.barplot(x=top_anos.values, y=top_anos.index.astype(str), hue=top_anos.index.astype(str), palette='GnBu_d', ax=ax2, legend=False)
            ax2.set_title('Top 5 Anos', color=title_color, fontweight='bold')
            ax2.tick_params(axis='y', colors=text_color)
            ax2.tick_params(axis='x', colors=text_color, rotation=45)

        # Gráfico 3: Palavras-Chave
        ax3 = self.fig.add_subplot(1, 3, 3)
        ax3.set_facecolor(ax_color)
        if 'palavras_chave' in df.columns:
            all_keywords = [kw.lower() for sublist in df['palavras_chave'].dropna() if isinstance(sublist, list) for kw in sublist]
            if all_keywords:
                top_keywords = Counter(all_keywords).most_common(10)
                if top_keywords:
                    keywords_df = pd.DataFrame(top_keywords, columns=['Palavra', 'Frequência'])
                    sns.barplot(x='Frequência', y='Palavra', hue='Palavra', data=keywords_df, palette='cool', ax=ax3, legend=False)
                    ax3.set_title('Top 10 Palavras-Chave', color=title_color, fontweight='bold')
                    ax3.tick_params(axis='y', labelsize=9, colors=text_color)
                    ax3.tick_params(axis='x', colors=text_color)
                    
        self.canvas.draw_idle()
        
        
        
    def on_closing(self):
        if self._after_id:
            self.root.after_cancel(self._after_id)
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
        self.status_processamento.set("Processando PDFs... Por favor, aguarde.")
        self.limpar_resultados_e_filtros()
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
    def update_status_callback(self, message):
        self.queue.put(("status", message))
    def check_queue(self):
        try:
            while True:
                item = self.queue.get_nowait()
                msg_type, data = item[0], item[1:]
                if msg_type == "status":
                    self.status_processamento.set(data[0])
                elif msg_type == "success":
                    self.resultados_df = data[0]
                    self.df_filtrado = self.resultados_df.copy()
                    self.exibir_resultados(self.df_filtrado)
                    self.status_processamento.set(f"Processamento concluído! {len(self.resultados_df)} artigos carregados.")
                elif msg_type == "error":
                    messagebox.showerror("Erro de Processamento", f"Ocorreu um erro: {data[0]}")
                    self.status_processamento.set(f"Erro no processamento.")
                elif msg_type == "enable_button":
                    self.btn_processar.config(state="normal")
        except queue.Empty:
            pass
        finally:
            self._after_id = self.root.after(100, self.check_queue)
    def exibir_resultados(self, df):
        for item in self.tree.get_children():
            self.tree.delete(item)
        if df.empty:
            self.status_processamento.set("Nenhum resultado para exibir.")
            self.gerar_graficos(df)
            return
        for index, row in df.iterrows():
            self.tree.insert("", tk.END, values=(
                row.get('arquivo', ''), row.get('titulo', ''),
                row.get('autor', ''), row.get('ano', ''),
                ", ".join(row.get('palavras_chave', []))
            ))
        self.gerar_graficos(df)
        self.status_processamento.set(f"Exibindo {len(df)} resultados.")
    def aplicar_filtros(self):
        if self.resultados_df is None:
            messagebox.showwarning("Aviso", "Nenhum dado carregado para filtrar.")
            return
        df_temp = self.resultados_df.copy()
        try:
            titulo_val = self.filtro_titulo.get().strip()
            if titulo_val:
                df_temp = df_temp[df_temp['titulo'].str.contains(titulo_val, case=False, na=False)]
            autor_val = self.filtro_autor.get().strip()
            if autor_val:
                df_temp = df_temp[df_temp['autor'].str.contains(autor_val, case=False, na=False)]
            ano_val = self.filtro_ano.get().strip()
            if ano_val:
                df_temp = df_temp[df_temp['ano'] == int(ano_val)]
            palavras_chave_val = self.filtro_palavras_chave.get().strip()
            if palavras_chave_val:
                termos = [t.strip().lower() for t in palavras_chave_val.split(',') if t.strip()]
                if termos:
                    df_temp = df_temp[df_temp['palavras_chave'].apply(
                        lambda kws: isinstance(kws, list) and any(t in kw.lower() for kw in kws for t in termos)
                    )]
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