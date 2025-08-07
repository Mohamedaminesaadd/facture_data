import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext, Toplevel
from PIL import Image, ImageTk
import pytesseract
import os
import re
import json
from datetime import datetime
from threading import Thread
from fuzzywuzzy import fuzz
from transformers import DonutProcessor, VisionEncoderDecoderModel
import torch

# Configuration Tesseract
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if not os.path.exists(TESSERACT_PATH):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Tesseract non trouvé",
        "Le programme Tesseract-OCR n'est pas installé.\n\n"
        "Téléchargez-le ici :\nhttps://github.com/tesseract-ocr/tesseract\n\n"
        "Installez-le dans le chemin par défaut :\nC:\\Program Files\\Tesseract-OCR\\"
    )
    raise FileNotFoundError("Tesseract n'est pas installé.")

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

# Mots-clés pour l'extraction des données (comme dans le code 1)
keywords = {
    "facture": ["facture", "Facture", "FACTURE", "fact ure", "fact.ure", "fact-ure", "factur", "factr", "factue", "factuer"],
    "date": ["date", "Date", "DATE", "dte", "dat", "dt", "dare", "datte", "dalte", "daae"],
    "total": ["total", "Total", "TOTAL", "totale", "montant total", "montant", "totl", "tota", "ttc", "tttal"],
    "tva": ["tva", "TVA", "tVa", "tv4", "tva.", "valeur ajoutée", "tva%", "txa", "tma", "taxe"],
    "fournisseur": ["fournisseur", "Fournisseur", "FOURNISSEUR", "fornisseur", "founiseur", "fourniseeur", "forniseur"],
    "client": ["client", "Client", "CLIENT", "cliient", "clint", "clien", "cli ent", "cli@nt", "client final"],
    "paiement": ["paiement", "mode de paiement", "payment", "payement", "moyen de paiement"],
    "iban": ["iban", "IBAN", "i.b.a.n", "compte bancaire", "rib", "RIB", "r.i.b", "numéro de compte"]
}

def is_similar(text, keywords_list, threshold=80):
    return any(fuzz.partial_ratio(text.lower(), kw.lower()) >= threshold for kw in keywords_list)

# Palette de couleurs modernes
COLORS = {
    'background': '#f5f6fa',
    'primary': '#3498db',
    'primary_dark': '#2980b9',
    'accent': '#2ecc71',
    'accent_dark': '#27ae60',
    'text': '#2c3e50',
    'text_light': '#7f8c8d',
    'white': '#ffffff',
    'panel': '#ecf0f1',
    'border': '#dfe6e9',
    'success': '#27ae60',
    'error': '#e74c3c'
}

class ModernButton(ttk.Button):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style = ttk.Style()
        self.style.configure('Modern.TButton', 
                           font=('Segoe UI', 10, 'bold'),
                           borderwidth=0,
                           relief='flat',
                           padding=8,
                           foreground=COLORS['white'],
                           background=COLORS['primary'],
                           bordercolor=COLORS['primary'])
        self.configure(style='Modern.TButton')

class CombinedOCRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Système Intelligent d'Extraction de Factures (Tesseract + Donut)")
        self.root.geometry("1200x900")
        self.root.minsize(1000, 800)
        self.style = ttk.Style()
        
        # Configuration du thème moderne
        self.root.configure(bg=COLORS['background'])
        self.style.theme_use('clam')
        self.configure_styles()
        
        self.create_widgets()
        self.extracted_data = {}
        self.history = []
        self.update_clock()
        
        # Chargement du modèle Donut
        self.load_donut_model()
        
    def load_donut_model(self):
        """Charge le modèle Donut de manière asynchrone"""
        self.status_bar.config(text="Chargement du modèle Donut...")
        self.root.update()
        
        try:
            self.donut_processor = DonutProcessor.from_pretrained("naver-clova-ix/donut-base-finetuned-cord-v2", use_fast=False)
            self.donut_model = VisionEncoderDecoderModel.from_pretrained(
                "naver-clova-ix/donut-base-finetuned-cord-v2",
                use_safetensors=True
            )
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.donut_model.to(self.device)
            self.donut_loaded = True
            self.status_bar.config(text=f"Modèle Donut chargé sur {self.device}")
        except Exception as e:
            self.donut_loaded = False
            messagebox.showwarning("Attention", f"Le modèle Donut n'a pas pu être chargé. Seul Tesseract sera utilisé.\nErreur: {str(e)}")
            self.status_bar.config(text="Modèle Donut non chargé - Utilisation de Tesseract uniquement")

    def configure_styles(self):
        # Configuration des styles (identique au code 1)
        self.style.configure('TFrame', background=COLORS['background'])
        self.style.configure('TLabel', background=COLORS['background'], font=('Segoe UI', 10))
        self.style.configure('TButton', font=('Segoe UI', 10), padding=6)
        self.style.configure('Title.TLabel', font=('Segoe UI', 18, 'bold'), foreground=COLORS['text'])
        self.style.configure('Header.TLabel', font=('Segoe UI', 12, 'bold'), foreground=COLORS['text'])
        self.style.configure('Success.TLabel', foreground=COLORS['success'])
        self.style.configure('Error.TLabel', foreground=COLORS['error'])
        self.style.configure('Data.TLabel', font=('Consolas', 10), foreground=COLORS['text'])
        
        # Style des panneaux
        self.style.configure('Panel.TFrame', background=COLORS['white'], borderwidth=1, relief='solid', bordercolor=COLORS['border'])
        self.style.configure('Panel.TLabelframe', background=COLORS['white'], borderwidth=0)
        self.style.configure('Panel.TLabelframe.Label', background=COLORS['white'], font=('Segoe UI', 11, 'bold'), foreground=COLORS['text'])
        
        # Boutons modernes
        self.style.configure('Primary.TButton', 
                           font=('Segoe UI', 10, 'bold'),
                           borderwidth=0,
                           relief='flat',
                           padding=8,
                           foreground=COLORS['white'],
                           background=COLORS['primary'],
                           bordercolor=COLORS['primary'])
        self.style.map('Primary.TButton',
                      background=[('active', COLORS['primary_dark'])])
        
        self.style.configure('Accent.TButton', 
                           font=('Segoe UI', 10, 'bold'),
                           borderwidth=0,
                           relief='flat',
                           padding=8,
                           foreground=COLORS['white'],
                           background=COLORS['accent'],
                           bordercolor=COLORS['accent'])
        self.style.map('Accent.TButton',
                      background=[('active', COLORS['accent_dark'])])
        
        # Style de l'entrée
        self.style.configure('Modern.TEntry',
                           fieldbackground=COLORS['white'],
                           foreground=COLORS['text'],
                           padding=5,
                           bordercolor=COLORS['border'],
                           lightcolor=COLORS['border'],
                           darkcolor=COLORS['border'])
        
        # Style de l'arbre
        self.style.configure('Treeview', 
                           font=('Segoe UI', 9),
                           rowheight=25,
                           background=COLORS['white'],
                           fieldbackground=COLORS['white'],
                           foreground=COLORS['text'],
                           bordercolor=COLORS['border'],
                           borderwidth=0)
        self.style.configure('Treeview.Heading', 
                           font=('Segoe UI', 9, 'bold'),
                           background=COLORS['panel'],
                           foreground=COLORS['text'],
                           relief='flat')
        self.style.map('Treeview', 
                      background=[('selected', COLORS['primary'])],
                      foreground=[('selected', COLORS['white'])])

    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root, style='Panel.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        # Header
        header_frame = ttk.Frame(main_frame, style='Panel.TFrame')
        header_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(header_frame, text="Système Intelligent d'Extraction de Factures (Tesseract + Donut)", 
                 style='Title.TLabel').pack(side=tk.LEFT, padx=10)
        
        # Time frame
        info_frame = ttk.Frame(header_frame, style='Panel.TFrame')
        info_frame.pack(side=tk.RIGHT, padx=10)
        
        self.time_label = ttk.Label(info_frame, font=('Segoe UI', 9), style='Header.TLabel')
        self.time_label.pack(side=tk.LEFT, padx=5)
        
        # Actions frame
        actions_frame = ttk.Frame(main_frame, style='Panel.TFrame')
        actions_frame.pack(fill=tk.X, pady=(0, 15))
        
        ModernButton(actions_frame, text="Charger une facture", 
                   command=self.load_image, style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        
        ModernButton(actions_frame, text="Exporter en JSON", 
                   command=self.export_json, style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        
        ModernButton(actions_frame, text="Historique", 
                   command=self.show_history, style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        
        # Extraction method selection
        self.method_var = tk.StringVar(value="donut")  # Par défaut, priorité à Donut
        method_frame = ttk.Frame(actions_frame)
        method_frame.pack(side=tk.RIGHT, padx=10)
        ttk.Radiobutton(method_frame, text="Donut", variable=self.method_var, value="donut").pack(side=tk.LEFT)
        ttk.Radiobutton(method_frame, text="Tesseract", variable=self.method_var, value="tesseract").pack(side=tk.LEFT)
        ttk.Radiobutton(method_frame, text="Automatique", variable=self.method_var, value="auto").pack(side=tk.LEFT)
        
        # Image and data display
        display_frame = ttk.Frame(main_frame)
        display_frame.pack(fill=tk.BOTH, expand=True)
        
        # Image panel
        image_panel = ttk.LabelFrame(display_frame, text="Aperçu de la facture", style='Panel.TLabelframe')
        image_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.image_label = ttk.Label(image_panel, background=COLORS['white'])
        self.image_label.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        # Data panel
        data_panel = ttk.LabelFrame(display_frame, text="Données extraites", style='Panel.TLabelframe')
        data_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)
        
        self.data_text = scrolledtext.ScrolledText(data_panel, wrap=tk.WORD, 
                                                 font=('Consolas', 10), 
                                                 padx=10, pady=10,
                                                 bg=COLORS['white'], fg=COLORS['text'],
                                                 insertbackground=COLORS['primary'],
                                                 selectbackground=COLORS['primary'],
                                                 selectforeground=COLORS['white'],
                                                 relief='flat',
                                                 borderwidth=1)
        self.data_text.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_bar = ttk.Label(main_frame, text="Prêt", relief='flat', 
                                  style='Header.TLabel', background=COLORS['panel'])
        self.status_bar.pack(fill=tk.X, pady=(10, 0))

    def update_clock(self):
        now = datetime.now().strftime("%H:%M:%S - %d/%m/%Y")
        self.time_label.config(text=now)
        self.root.after(1000, self.update_clock)

    def load_image(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tiff")])
        if not filepath:
            return

        self.status_bar.config(text=f"Traitement de l'image: {os.path.basename(filepath)}...")
        self.root.update()

        self.data_text.config(state=tk.NORMAL)
        self.data_text.delete(1.0, tk.END)
        self.data_text.insert(tk.END, f"=== Facture: {os.path.basename(filepath)} ===\n\n", 'header')

        try:
            img = Image.open(filepath)
            img.thumbnail((500, 500))
            self.tk_image = ImageTk.PhotoImage(img)
            self.image_label.config(image=self.tk_image)

            # Démarrer l'extraction selon la méthode choisie
            method = self.method_var.get()
            
            if method == "donut" and self.donut_loaded:
                self.run_donut_ocr(filepath)
            elif method == "tesseract":
                self.run_tesseract_ocr(filepath)
            else:  # mode auto
                if self.donut_loaded:
                    self.run_donut_ocr(filepath)
                    if not self.extracted_data or not any(self.extracted_data.values()):
                        self.run_tesseract_ocr(filepath)
                else:
                    self.run_tesseract_ocr(filepath)

            self.status_bar.config(text=f"Terminé: {os.path.basename(filepath)}", style='Success.TLabel')
            self.add_to_history(filepath)
            
        except Exception as e:
            self.status_bar.config(text=f"Erreur: {str(e)}", style='Error.TLabel')
            messagebox.showerror("Erreur", f"Impossible de traiter l'image:\n{e}")
        finally:
            self.data_text.config(state=tk.DISABLED)

    def run_donut_ocr(self, image_path):
        """Exécute l'extraction avec Donut"""
        try:
            self.status_bar.config(text="Extraction avec Donut en cours...")
            self.root.update()
            
            image = Image.open(image_path).convert("RGB")
            pixel_values = self.donut_processor(image, return_tensors="pt").pixel_values.to(self.device)

            task_prompt = "<s_cord-v2>"
            decoder_input_ids = self.donut_processor.tokenizer(
                task_prompt, add_special_tokens=False, return_tensors="pt"
            ).input_ids.to(self.device)

            outputs = self.donut_model.generate(
                pixel_values,
                decoder_input_ids=decoder_input_ids,
                max_length=self.donut_model.decoder.config.max_position_embeddings,
                pad_token_id=self.donut_processor.tokenizer.pad_token_id,
                eos_token_id=self.donut_processor.tokenizer.eos_token_id,
                bad_words_ids=[[self.donut_processor.tokenizer.unk_token_id]],
                return_dict_in_generate=True,
            )

            sequence = self.donut_processor.batch_decode(outputs.sequences)[0]
            sequence = sequence.replace(self.donut_processor.tokenizer.eos_token, "").replace(self.donut_processor.tokenizer.pad_token, "")
            donut_data = self.donut_processor.token2json(sequence)
            
            # Convertir les données Donut au même format que Tesseract
            self.extracted_data = self.parse_donut_data(donut_data)
            
            self.data_text.insert(tk.END, "=== Extraction Donut ===\n", 'header')
            self.display_extracted_data()
            
        except Exception as e:
            self.data_text.insert(tk.END, f"\nErreur Donut: {str(e)}\n", 'error')
            return False
        return True

    def parse_donut_data(self, donut_data):
        """Convertit les données Donut au format standard"""
        parsed = {
            "date": "",
            "total": "",
            "tva": "",
            "numero_facture": "",
            "fournisseur": "",
            "client": "",
            "mode_paiement": "",
            "iban_rib": ""
        }
        
        try:
            menu = donut_data.get("menu", [])
            sub_total = donut_data.get("sub_total", {})
            total = donut_data.get("total", {})

            # Fournisseur
            if len(menu) > 0:
                parsed["fournisseur"] = menu[0].get("nm", "")
                parsed["numero_facture"] = menu[1].get("price", "") if len(menu) > 1 else ""
            
            # Montants
            parsed["total"] = total.get("total_price", "")
            parsed["tva"] = sub_total.get("tax_price", "")
            
            # Paiement
            parsed["mode_paiement"] = total.get("creditcardprice", "")
            
        except Exception as e:
            self.data_text.insert(tk.END, f"\nErreur conversion Donut: {str(e)}\n", 'error')
        
        return parsed

    def run_tesseract_ocr(self, image_path):
        """Exécute l'extraction avec Tesseract"""
        try:
            self.status_bar.config(text="Extraction avec Tesseract en cours...")
            self.root.update()
            
            img = Image.open(image_path)
            raw_text = pytesseract.image_to_string(img, lang="fra")
            
            self.data_text.insert(tk.END, "\n=== Extraction Tesseract ===\n", 'header')
            self.data_text.insert(tk.END, "=== Texte brut extrait ===\n", 'header')
            self.data_text.insert(tk.END, raw_text + "\n\n", 'data')
            
            self.extract_fields_tesseract(raw_text.split("\n"))
            
        except Exception as e:
            self.data_text.insert(tk.END, f"\nErreur Tesseract: {str(e)}\n", 'error')

    def extract_fields_tesseract(self, lines):
        """Extrait les champs avec Tesseract (comme dans le code 1)"""
        self.extracted_data = {
            "date": "",
            "total": "",
            "tva": "",
            "numero_facture": "",
            "fournisseur": "",
            "client": "",
            "mode_paiement": "",
            "iban_rib": ""
        }

        # Liste des mois en français (minuscules)
        mois_fr = [
            "janvier", "février", "fevrier", "mars", "avril", "mai", "juin", "juillet",
            "août", "aout", "septembre", "octobre", "novembre", "décembre", "decembre"
        ]

        # Dictionnaire pour convertir mois en numéro
        mois_to_num = {
            "janvier": "01", "février": "02", "fevrier": "02", "mars": "03", "avril": "04", "mai": "05", "juin": "06",
            "juillet": "07", "août": "08", "aout": "08", "septembre": "09", "octobre": "10", "novembre": "11", "décembre": "12", "decembre": "12"
        }

        for line in lines:
            line = re.sub(r'[^\w\s:/.-]', '', line.strip())
            if not line:
                continue
            line_lower = line.lower()

            # Extraction de la date
            if not self.extracted_data["date"]:
                # Test format numérique classique jj/mm/aaaa ou jj-mm-aaaa
                m = re.search(r"\b(\d{2}[/-]\d{2}[/-]\d{4})\b", line)
                if m:
                    self.extracted_data["date"] = m.group(1)
                else:
                    # Recherche format jj mois aaaa
                    for mois in mois_fr:
                        pattern = rf"\b(\d{{1,2}})\s+{mois}\s+(\d{{4}})\b"
                        m2 = re.search(pattern, line_lower)
                        if m2:
                            jour = m2.group(1).zfill(2)
                            mois_num = mois_to_num[mois]
                            annee = m2.group(2)
                            date_formatee = f"{jour}/{mois_num}/{annee}"
                            self.extracted_data["date"] = date_formatee
                            break

            # Extraction du numéro de facture
            if not self.extracted_data["numero_facture"] and is_similar(line_lower, keywords["facture"]):
                m = re.search(r"\b\d{4,}\b", line)
                if m:
                    self.extracted_data["numero_facture"] = m.group()

            # Extraction du montant total
            if not self.extracted_data["total"] and is_similar(line_lower, keywords["total"]):
                m = re.findall(r"\d+[.,]?\d*\s?(?:€|eur|dt|dhs)?", line)
                if m:
                    montant = re.findall(r"\d+[.,]?\d*", m[-1])
                    self.extracted_data["total"] = (montant[-1] if montant else "") + " €"

            # Extraction du taux de TVA
            if not self.extracted_data["tva"] and is_similar(line_lower, keywords["tva"]):
                m = re.search(r"\d{1,2}[.,]?\d{0,2}\s?%", line)
                if m:
                    self.extracted_data["tva"] = m.group()

            # Extraction du fournisseur
            if not self.extracted_data["fournisseur"] and is_similar(line_lower, keywords["fournisseur"]):
                self.extracted_data["fournisseur"] = line

            # Extraction du client
            if not self.extracted_data["client"] and is_similar(line_lower, keywords["client"]):
                self.extracted_data["client"] = line

            # Extraction du mode de paiement
            if not self.extracted_data["mode_paiement"] and is_similar(line_lower, keywords["paiement"]):
                paiement_mots = ["virement", "chèque", "cheque", "carte", "espèces", "especes", 
                               "prélèvement", "prelevement", "paypal", "mandat"]
                for mot in paiement_mots:
                    if mot in line_lower:
                        self.extracted_data["mode_paiement"] = mot.capitalize()
                        break

            # Extraction de l'IBAN/RIB
            if not self.extracted_data["iban_rib"] and is_similar(line_lower, keywords["iban"]):
                iban_pattern = r"\b[A-Z]{2}\d{2}\s?(?:\d{4}\s?){2,}\d{1,4}\b"
                m = re.search(iban_pattern, line.replace(" ", ""))
                if m:
                    self.extracted_data["iban_rib"] = m.group()
                else:
                    rib_pattern = r"\b(?:\d{4}\s?\d{2}\s?\d{3}\s?\d{9}\s?\d{2})\b"
                    m = re.search(rib_pattern, line)
                    if m:
                        self.extracted_data["iban_rib"] = m.group()

        self.display_extracted_data()

    def display_extracted_data(self):
        self.data_text.config(state=tk.NORMAL)
        self.data_text.insert(tk.END, "\n=== Données structurées ===\n", 'header')
        
        for key, value in self.extracted_data.items():
            label = key.replace("_", " ").title() + ":"
            self.data_text.insert(tk.END, f"{label:<20}", 'bold')
            self.data_text.insert(tk.END, f"{value or 'Non trouvé(e)'}\n", 'data')
        
        self.data_text.insert(tk.END, "\n")
        self.data_text.config(state=tk.DISABLED)

    def add_to_history(self, filepath):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.history.append({
            "file": os.path.basename(filepath),
            "path": filepath,
            "time": timestamp,
            "data": self.extracted_data.copy(),
            "method": self.method_var.get()
        })

    def show_history(self):
        history_window = Toplevel(self.root)
        history_window.title("Historique des factures")
        history_window.geometry("900x600")
        history_window.configure(bg=COLORS['background'])
        
        main_frame = ttk.Frame(history_window, style='Panel.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        tree_frame = ttk.Frame(main_frame, style='Panel.TFrame')
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        tree = ttk.Treeview(tree_frame, columns=('Date', 'Fichier', 'Méthode', 'Numéro', 'Total'), show='headings')
        
        # Style des colonnes
        tree.heading('Date', text='Date/Heure', anchor=tk.W)
        tree.heading('Fichier', text='Fichier', anchor=tk.W)
        tree.heading('Méthode', text='Méthode', anchor=tk.W)
        tree.heading('Numéro', text='Numéro Facture', anchor=tk.W)
        tree.heading('Total', text='Montant Total', anchor=tk.W)
        
        tree.column('Date', width=150)
        tree.column('Fichier', width=200)
        tree.column('Méthode', width=100)
        tree.column('Numéro', width=150)
        tree.column('Total', width=100)
        
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        for item in reversed(self.history):
            tree.insert('', 'end', values=(
                item['time'],
                item['file'],
                item['method'].capitalize(),
                item['data'].get('numero_facture', ''),
                item['data'].get('total', '')
            ))
        
        btn_frame = ttk.Frame(main_frame, style='Panel.TFrame')
        btn_frame.pack(fill=tk.X, pady=(5, 0))
        
        ModernButton(btn_frame, text="Voir les détails", 
                    command=lambda: self.show_history_details(tree), 
                    style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        
        ModernButton(btn_frame, text="Fermer", 
                    command=history_window.destroy,
                    style='Primary.TButton').pack(side=tk.RIGHT, padx=5)

    def show_history_details(self, tree):
        selected = tree.focus()
        if not selected:
            return
        item_data = tree.item(selected)
        index = len(self.history) - 1 - tree.index(selected)
        history_item = self.history[index]
        
        detail_window = Toplevel(self.root)
        detail_window.title(f"Détails: {history_item['file']}")
        detail_window.geometry("700x500")
        detail_window.configure(bg=COLORS['background'])
        
        main_frame = ttk.Frame(detail_window, style='Panel.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        text = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD, 
                                       font=('Consolas', 10),
                                       bg=COLORS['white'], fg=COLORS['text'],
                                       padx=10, pady=10)
        text.pack(fill=tk.BOTH, expand=True)
        
        text.tag_configure('header', font=('Segoe UI', 11, 'bold'), foreground=COLORS['text'])
        text.tag_configure('bold', font=('Segoe UI', 10, 'bold'), foreground=COLORS['text'])
        text.tag_configure('data', font=('Consolas', 10), foreground=COLORS['text'])
        
        text.insert(tk.END, f"Fichier: {history_item['file']}\n", 'bold')
        text.insert(tk.END, f"Date de traitement: {history_item['time']}\n", 'bold')
        text.insert(tk.END, f"Méthode d'extraction: {history_item['method'].capitalize()}\n\n", 'bold')
        
        text.insert(tk.END, "Données extraites:\n", 'header')
        for key, value in history_item['data'].items():
            label = key.replace("_", " ").title() + ":"
            text.insert(tk.END, f"{label:<20}", 'bold')
            text.insert(tk.END, f"{value or 'Non trouvé(e)'}\n", 'data')
        
        text.config(state=tk.DISABLED)
        
        btn_frame = ttk.Frame(main_frame, style='Panel.TFrame')
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        ModernButton(btn_frame, text="Fermer", 
                    command=detail_window.destroy,
                    style='Primary.TButton').pack(side=tk.RIGHT)

    def export_json(self):
        if not self.extracted_data or not any(self.extracted_data.values()):
            messagebox.showwarning("Export", "Aucune donnée à exporter. Chargez d'abord une facture.")
            return
            
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("Fichier JSON", "*.json")],
            initialfile=f"facture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
            
        if not filepath:
            return
            
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.extracted_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("Export réussi", f"Données exportées avec succès dans:\n{filepath}")
            self.status_bar.config(text=f"Exporté: {os.path.basename(filepath)}", style='Success.TLabel')
        except Exception as e:
            messagebox.showerror("Erreur d'export", f"Erreur lors de l'export:\n{e}")
            self.status_bar.config(text=f"Erreur d'export: {str(e)}", style='Error.TLabel')

if __name__ == "__main__":
    root = tk.Tk()
    
    try:
        root.iconbitmap('favicon.ico')
    except:
        pass
    
    app = CombinedOCRApp(root)
    
    # Configurer les balises de texte
    app.data_text.tag_configure('header', font=('Segoe UI', 11, 'bold'), foreground=COLORS['text'])
    app.data_text.tag_configure('bold', font=('Segoe UI', 10, 'bold'), foreground=COLORS['text'])
    app.data_text.tag_configure('data', font=('Consolas', 10), foreground=COLORS['text'])
    app.data_text.tag_configure('error', foreground=COLORS['error'])
    
    root.mainloop()