# ur_vm_win.py
from __future__ import annotations
import sys

import os
import tkinter as tk
from tkinter import ttk, messagebox

from PIL import Image, ImageTk

from ur_vm import (
    get_app_dir,
    find_first_vmx,
    is_windows_forbidden_name,
    make_plan,
    validate_plan,
    execute_rename,
)

def resource_path(filename: str) -> str:
    """
    Chemin robuste pour les ressources :
    - en --onefile : sys._MEIPASS
    - sinon : dossier du script / dossier de l'exe
    """
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, filename)



class URVMWindow(tk.Tk):
    def __init__(self):
        super().__init__()

        # Icône fenêtre
        icon_path = resource_path("logo_exe.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                try:
                    img = Image.open(icon_path)
                    self._icon_img = ImageTk.PhotoImage(img)  # garder une référence !
                    self.iconphoto(True, self._icon_img)
                except Exception as e:
                    print("Icon error:", e)
        else:
            print("Icon not found:", icon_path)

        self.title("Renommer VMware")
        self.geometry("660x220")
        self.resizable(False, False)

        self.app_dir = get_app_dir()
        self.vmx_path: str | None = None

        self.search_text = tk.StringVar(value="")
        self.replace_text = tk.StringVar(value="")

        self._build_ui()
        self.refresh_detection()

    def _build_ui(self):
        root = ttk.Frame(self, padding=15)
        root.pack(fill="both", expand=True)

        form = ttk.LabelFrame(
            root,
            text="Renommage de la VM",
            padding=10,
        )
        form.pack(fill="x", pady=6)

        row1 = ttk.Frame(form)
        row1.pack(fill="x", pady=4)
        ttk.Label(row1, text="Nom actuel", width=12).pack(side="left")
        entry_current = ttk.Entry(
            row1,
            textvariable=self.search_text,
            state="readonly"
        )
        entry_current.pack(side="left", fill="x", expand=True)

        row2 = ttk.Frame(form)
        row2.pack(fill="x", pady=4)
        ttk.Label(row2, text="Remplacer", width=12).pack(side="left")
        ttk.Entry(row2, textvariable=self.replace_text).pack(side="left", fill="x", expand=True)

        actions = ttk.Frame(root)
        actions.pack(fill="x", pady=(8, 0))

        ttk.Button(actions, text="Rafraîchir", command=self.refresh_detection).pack(side="left")
        ttk.Button(actions, text="Renommer", command=self.apply_rename).pack(side="right")

    def refresh_detection(self):
        """Auto-remplit 'Nom actuel' avec le nom (sans extension) du premier .vmx trouvé."""
        self.vmx_path = find_first_vmx(self.app_dir)

        if not self.vmx_path:
            self.search_text.set("")
            return

        vmx_file = os.path.basename(self.vmx_path)
        base_name, _ = os.path.splitext(vmx_file)
        self.search_text.set(base_name)

    def apply_rename(self):
        old_base = self.search_text.get().strip()
        new_base = self.replace_text.get().strip()

        if not old_base or not new_base:
            messagebox.showwarning("Champs requis", "Les champs 'Nom actuel' et 'Remplacer' sont obligatoires.")
            return

        if old_base == new_base:
            messagebox.showinfo("Info", "Ancien et nouveau nom identiques.")
            return

        if is_windows_forbidden_name(new_base):
            messagebox.showerror("Nom invalide", 'Caractères interdits : <>:"/\\|?*')
            return

        # Construire + valider plan (pour afficher le nombre de fichiers/dossiers)
        try:
            plan = make_plan(self.app_dir, old_base, new_base)
            validate_plan(plan)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
            return

        msg = (
            f"Fichiers à renommer : {len(plan.plan_files)}\n"
            f"Dossiers racine à renommer : {len(plan.plan_dirs)}\n\n"
            f"'{old_base}' → '{new_base}'\n\n"
            "Le dossier courant ne sera PAS renommé."
        )
        if not messagebox.askyesno("Confirmation", msg):
            return

        # Exécution
        try:
            result = execute_rename(self.app_dir, old_base, new_base)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
            return

        messagebox.showinfo(
            "Succès",
            f"Renommage terminé.\n"
            f"Fichiers : {result.files_renamed}\n"
            f".vmx mis à jour : {result.vmx_replacements} remplacements\n"
            f"Dossiers racine : {result.dirs_renamed}"
        )

        self.search_text.set(new_base)
        self.replace_text.set("")
        self.refresh_detection()
