# -*- coding: utf-8 -*-
"""Clipia Clean - interface graphique (Tkinter, aucun module externe).

Esprit Clipia : fond noir profond, violet, cyan, orange.
Pendant le travail, une sphere qui scanne avec des couleurs qui defilent
comme un RGB (exigence de Fab, 2026-12-19).

Lancer : python clipia_clean.py   (ou l'executable compile par PyInstaller)
"""
import colorsys, math, os, sys, threading, time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corbeille, doublons, gros_fichiers, moteur, registre

NOIR = "#07070f"
NOIR2 = "#10101e"
VIOLET = "#8b5cf6"
CYAN = "#22d3ee"
ORANGE = "#fb923c"
BLANC = "#f4f4fa"
GRIS = "#9a9ab0"


class SphereRGB(tk.Canvas):
    """Sphere qui scanne : anneaux concentriques + rayon rotatif, teinte RGB."""

    def __init__(self, parent, taille=170):
        super().__init__(parent, width=taille, height=taille,
                         bg=NOIR, highlightthickness=0)
        self.taille = taille
        self.angle = 0.0
        self.teinte = 0.0
        self.actif = False
        self._job = None

    def demarrer(self):
        if not self.actif:
            self.actif = True
            self._animer()

    def arreter(self):
        self.actif = False
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self.delete("all")
        self._dessiner_repos()

    def _rgb(self, decalage):
        r, g, b = colorsys.hsv_to_rgb((self.teinte + decalage) % 1.0, 0.85, 1.0)
        return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))

    def _dessiner_repos(self):
        c = self.taille / 2
        self.create_oval(c - 55, c - 55, c + 55, c + 55, outline=VIOLET, width=3)
        self.create_text(c, c, text="CLIPIA", fill=CYAN,
                         font=("Segoe UI", 13, "bold"))
        self.create_text(c, c + 20, text="CLEAN", fill=ORANGE,
                         font=("Segoe UI", 10, "bold"))

    def _animer(self):
        if not self.actif:
            return
        self.delete("all")
        c = self.taille / 2
        for i, rayon in enumerate((70, 54, 38)):
            self.create_oval(c - rayon, c - rayon, c + rayon, c + rayon,
                             outline=self._rgb(i * 0.12), width=3)
        x = c + 70 * math.cos(self.angle)
        y = c + 70 * math.sin(self.angle)
        self.create_line(c, c, x, y, fill=self._rgb(0.3), width=4)
        self.create_oval(c - 6, c - 6, c + 6, c + 6, fill=self._rgb(0.5), outline="")
        self.create_text(c, self.taille - 10, text="SCAN EN COURS…",
                         fill=BLANC, font=("Segoe UI", 9, "bold"))
        self.angle += 0.22
        self.teinte += 0.012
        self._job = self.after(40, self._animer)


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Clipia Clean")
        self.configure(bg=NOIR)
        self.geometry("860x620")
        self.minsize(760, 540)
        self.journal = moteur.Journal()
        self.racines = moteur.racines_par_defaut()
        self.resultats_analyse = {}
        self.groupes_doublons = []
        self.liste_gros = []
        self.elements_registre = []
        self._construire()

    # ---------- construction ----------
    def _construire(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCheckbutton", background=NOIR, foreground=BLANC,
                        font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=6)
        haut = tk.Frame(self, bg=NOIR)
        haut.pack(fill="x", padx=14, pady=10)
        self.sphere = SphereRGB(haut)
        self.sphere.pack(side="left")
        self.sphere._dessiner_repos()
        titre = tk.Frame(haut, bg=NOIR)
        titre.pack(side="left", padx=16)
        tk.Label(titre, text="CLIPIA CLEAN", bg=NOIR, fg=VIOLET,
                 font=("Segoe UI", 26, "bold")).pack(anchor="w")
        tk.Label(titre, text="Le petit nettoyeur quotidien, esprit Clipia.\n"
                             "Rapide, léger, prudent : rien d'important n'est touché.",
                 bg=NOIR, fg=GRIS, font=("Segoe UI", 10), justify="left").pack(anchor="w")
        self.statut = tk.Label(titre, text="Prêt.", bg=NOIR, fg=CYAN,
                               font=("Segoe UI", 11, "bold"))
        self.statut.pack(anchor="w", pady=8)
        self.barre = ttk.Progressbar(titre, length=380, mode="determinate")
        self.barre.pack(anchor="w")

        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True, padx=14, pady=6)
        self._onglet_nettoyage(onglets)
        self._onglet_doublons(onglets)
        self._onglet_gros(onglets)
        self._onglet_registre(onglets)
        self._onglet_journal(onglets)

    def _cadre(self, parent):
        f = tk.Frame(parent, bg=NOIR)
        f.pack(fill="both", expand=True, padx=8, pady=8)
        return f

    # ---------- onglet Nettoyage rapide ----------
    def _onglet_nettoyage(self, onglets):
        page = tk.Frame(bg=NOIR)
        onglets.add(page, text="  Nettoyage rapide  ")
        f = self._cadre(page)
        self.cases = {}
        for cle, libelle, admin in moteur.CATEGORIES:
            var = tk.BooleanVar(value=not admin)
            ligne = tk.Frame(f, bg=NOIR)
            ligne.pack(fill="x", pady=2)
            ttk.Checkbutton(ligne, text=libelle + ("  [admin]" if admin else ""),
                            variable=var).pack(side="left")
            lbl = tk.Label(ligne, text="", bg=NOIR, fg=ORANGE, font=("Segoe UI", 10))
            lbl.pack(side="right")
            self.cases[cle] = (var, lbl)
        boutons = tk.Frame(f, bg=NOIR)
        boutons.pack(fill="x", pady=12)
        tk.Button(boutons, text="Analyser", bg=VIOLET, fg="white",
                  font=("Segoe UI", 11, "bold"), relief="flat",
                  command=self._analyser).pack(side="left", padx=4)
        tk.Button(boutons, text="Nettoyer", bg=ORANGE, fg="black",
                  font=("Segoe UI", 11, "bold"), relief="flat",
                  command=self._nettoyer).pack(side="left", padx=4)
        tk.Label(f, text="Seuls des fichiers régénérables sont supprimés. "
                         "Les catégories [admin] demandent de relancer en administrateur.",
                 bg=NOIR, fg=GRIS, font=("Segoe UI", 9), wraplength=760,
                 justify="left").pack(anchor="w")

    def _analyser(self):
        self._travail("Analyse en cours…", self._analyse_fond)

    def _analyse_fond(self):
        self.resultats_analyse = moteur.analyser(self.racines)
        total = 0
        for cle, res in self.resultats_analyse.items():
            total += res["taille"]
            self.cases[cle][1].config(
                text="%d fichiers — %s" % (res["nb"], moteur.taille_humaine(res["taille"])))
        self.journal.ecrire("Analyse : %s récupérables." % moteur.taille_humaine(total))
        return "Analyse terminée : %s récupérables." % moteur.taille_humaine(total)

    def _nettoyer(self):
        cles = [c for c, (v, _l) in self.cases.items() if v.get()]
        if not cles:
            messagebox.showinfo("Clipia Clean", "Coche au moins une catégorie.")
            return
        if not messagebox.askyesno("Clipia Clean",
                                   "Nettoyer les catégories cochées ?"):
            return
        self._travail("Nettoyage en cours…", lambda: self._nettoyage_fond(cles))

    def _nettoyage_fond(self, cles):
        res = moteur.nettoyer(self.racines, cles)
        nb = sum(r["nb"] for r in res.values())
        taille = sum(r["taille"] for r in res.values())
        erreurs = sum(r["erreurs"] for r in res.values())
        self.journal.ecrire("Nettoyage : %d fichiers, %s libérés, %d ignorés (verrouillés)."
                            % (nb, moteur.taille_humaine(taille), erreurs))
        self._analyse_fond()
        return "Nettoyage terminé : %s libérés (%d fichiers, %d ignorés)." % (
            moteur.taille_humaine(taille), nb, erreurs)

    # ---------- onglet Doublons ----------
    def _onglet_doublons(self, onglets):
        page = tk.Frame(bg=NOIR)
        onglets.add(page, text="  Doublons  ")
        f = self._cadre(page)
        tk.Label(f, text="Doublons par contenu (empreinte SHA-256) dans tes dossiers "
                         "personnels. Une copie de chaque groupe est toujours conservée ; "
                         "les autres partent à la Corbeille, seulement si tu les coches.",
                 bg=NOIR, fg=GRIS, font=("Segoe UI", 9), wraplength=760,
                 justify="left").pack(anchor="w")
        tk.Button(f, text="Rechercher les doublons", bg=VIOLET, fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat",
                  command=self._chercher_doublons).pack(anchor="w", pady=8)
        self.liste_doublons = tk.Listbox(f, bg=NOIR2, fg=BLANC, height=12,
                                         font=("Consolas", 9), selectmode="multiple")
        self.liste_doublons.pack(fill="both", expand=True)
        tk.Button(f, text="Envoyer la sélection à la Corbeille", bg=ORANGE, fg="black",
                  font=("Segoe UI", 10, "bold"), relief="flat",
                  command=self._corbeille_doublons).pack(anchor="w", pady=8)
        self._lignes_doublons = []  # chemins correspondant aux lignes affichées

    def _chercher_doublons(self):
        dossiers = [os.path.expanduser("~\\Documents"), os.path.expanduser("~\\Downloads"),
                    os.path.expanduser("~\\Pictures"), os.path.expanduser("~\\Desktop")]
        dossiers = [d for d in dossiers if os.path.isdir(d)] or [os.path.expanduser("~")]
        self._travail("Recherche des doublons…",
                      lambda: self._doublons_fond(dossiers))

    def _doublons_fond(self, dossiers):
        self.groupes_doublons = doublons.chercher(dossiers, taille_min=100 * 1024)
        self.liste_doublons.delete(0, "end")
        self._lignes_doublons = []
        for g in self.groupes_doublons:
            for i, chemin in enumerate(g["fichiers"]):
                garde = " (copie conservée)" if i == 0 else ""
                self.liste_doublons.insert(
                    "end", "%s — %s%s" % (chemin, moteur.taille_humaine(g["taille"]), garde))
                self._lignes_doublons.append(None if i == 0 else chemin)
        total = sum(g["recuperable"] for g in self.groupes_doublons)
        return "%d groupes de doublons : %s récupérables." % (
            len(self.groupes_doublons), moteur.taille_humaine(total))

    def _corbeille_doublons(self):
        choix = [self._lignes_doublons[i] for i in self.liste_doublons.curselection()
                 if self._lignes_doublons[i]]
        if not choix:
            messagebox.showinfo("Clipia Clean", "Sélectionne des copies en trop "
                                    "(jamais la copie conservée).")
            return
        nb = 0
        for chemin in choix:
            if corbeille.envoyer(chemin):
                nb += 1
                self.journal.ecrire("Doublon envoyé à la Corbeille : %s" % chemin)
        messagebox.showinfo("Clipia Clean", "%d fichier(s) envoyé(s) à la Corbeille." % nb)

    # ---------- onglet Gros fichiers ----------
    def _onglet_gros(self, onglets):
        page = tk.Frame(bg=NOIR)
        onglets.add(page, text="  Gros fichiers  ")
        f = self._cadre(page)
        tk.Label(f, text="Fichiers de plus de 100 Mo dans tes dossiers personnels. "
                         "Rien n'est coché par défaut : tu choisis, puis Corbeille.",
                 bg=NOIR, fg=GRIS, font=("Segoe UI", 9), wraplength=760,
                 justify="left").pack(anchor="w")
        tk.Button(f, text="Rechercher les gros fichiers", bg=VIOLET, fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat",
                  command=self._chercher_gros).pack(anchor="w", pady=8)
        self.liste_gros_ui = tk.Listbox(f, bg=NOIR2, fg=BLANC, height=12,
                                        font=("Consolas", 9), selectmode="multiple")
        self.liste_gros_ui.pack(fill="both", expand=True)
        tk.Button(f, text="Envoyer la sélection à la Corbeille", bg=ORANGE, fg="black",
                  font=("Segoe UI", 10, "bold"), relief="flat",
                  command=self._corbeille_gros).pack(anchor="w", pady=8)

    def _chercher_gros(self):
        dossiers = [os.path.expanduser("~")]
        self._travail("Recherche des gros fichiers…",
                      lambda: self._gros_fond(dossiers))

    def _gros_fond(self, dossiers):
        self.liste_gros = gros_fichiers.chercher(dossiers)
        self.liste_gros_ui.delete(0, "end")
        for g in self.liste_gros:
            self.liste_gros_ui.insert(
                "end", "%s — %s%s" % (g["chemin"], moteur.taille_humaine(g["taille"]),
                                      "  [installateur]" if g["installateur"] else ""))
        return "%d gros fichiers trouvés." % len(self.liste_gros)

    def _corbeille_gros(self):
        choix = [self.liste_gros[i] for i in self.liste_gros_ui.curselection()]
        nb = 0
        for g in choix:
            if corbeille.envoyer(g["chemin"]):
                nb += 1
                self.journal.ecrire("Gros fichier envoyé à la Corbeille : %s (%s)"
                                    % (g["chemin"], moteur.taille_humaine(g["taille"])))
        messagebox.showinfo("Clipia Clean", "%d fichier(s) envoyé(s) à la Corbeille." % nb)

    # ---------- onglet Registre prudent ----------
    def _onglet_registre(self, onglets):
        page = tk.Frame(bg=NOIR)
        onglets.add(page, text="  Registre (prudent)  ")
        f = self._cadre(page)
        tk.Label(f, text="Analyse en LECTURE SEULE : désinstallations orphelines et "
                         "démarrages pointant vers des fichiers disparus. La suppression "
                         "exige un point de restauration ET un export .reg de secours ; "
                         "si l'export échoue, rien n'est touché.",
                 bg=NOIR, fg=ORANGE, font=("Segoe UI", 9), wraplength=760,
                 justify="left").pack(anchor="w")
        tk.Button(f, text="Analyser le registre (lecture seule)", bg=VIOLET, fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat",
                  command=self._analyser_registre).pack(anchor="w", pady=8)
        self.liste_registre = tk.Listbox(f, bg=NOIR2, fg=BLANC, height=10,
                                         font=("Consolas", 9), selectmode="multiple")
        self.liste_registre.pack(fill="both", expand=True)
        tk.Button(f, text="Supprimer la sélection (avec toutes les gardes)",
                  bg=ORANGE, fg="black", font=("Segoe UI", 10, "bold"), relief="flat",
                  command=self._supprimer_registre).pack(anchor="w", pady=8)

    def _analyser_registre(self):
        self._travail("Analyse du registre…", self._registre_fond)

    def _registre_fond(self):
        self.elements_registre = registre.analyser()
        self.liste_registre.delete(0, "end")
        for e in self.elements_registre:
            self.liste_registre.insert("end", "[%s] %s" % (e["type"], e["detail"]))
        if not moteur.IS_WIN:
            return "Registre : disponible sous Windows uniquement."
        return "%d élément(s) signalé(s), lecture seule." % len(self.elements_registre)

    def _supprimer_registre(self):
        choix = [self.elements_registre[i] for i in self.liste_registre.curselection()]
        if not choix:
            messagebox.showinfo("Clipia Clean", "Sélectionne d'abord un élément signalé.")
            return
        if not messagebox.askyesno(
                "Clipia Clean",
                "Un point de restauration va être créé, puis chaque clé sera exportée "
                "en .reg avant suppression. Continuer ?"):
            return

        def fond():
            ok_point = registre.creer_point_restauration()
            if not ok_point:
                return "Point de restauration impossible (droits admin ?) : rien n'a été touché."
            dossier = os.path.join(os.path.dirname(self.journal.chemin), "exports-reg")
            messages = []
            for e in choix:
                ok, raison = registre.supprimer_element(
                    e, dossier, journal=self.journal, point_restauration_ok=ok_point)
                messages.append("%s : %s" % (e["detail"], raison))
            self._registre_fond()
            return " | ".join(messages)
        self._travail("Nettoyage du registre (avec gardes)…", fond)

    # ---------- onglet Journal ----------
    def _onglet_journal(self, onglets):
        page = tk.Frame(bg=NOIR)
        onglets.add(page, text="  Journal  ")
        f = self._cadre(page)
        self.texte_journal = tk.Text(f, bg=NOIR2, fg=BLANC, font=("Consolas", 9))
        self.texte_journal.pack(fill="both", expand=True)
        tk.Button(f, text="Recharger le journal", bg=VIOLET, fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat",
                  command=self._charger_journal).pack(anchor="w", pady=6)
        self._charger_journal()

    def _charger_journal(self):
        self.texte_journal.delete("1.0", "end")
        try:
            with open(self.journal.chemin, encoding="utf-8") as fh:
                self.texte_journal.insert("1.0", fh.read())
        except OSError:
            self.texte_journal.insert("1.0", "Journal vide pour le moment.")

    # ---------- exécution en arrière-plan + sphère ----------
    def _travail(self, message, fonction):
        self.statut.config(text=message)
        self.barre.config(mode="indeterminate")
        self.barre.start(12)
        self.sphere.demarrer()

        def run():
            try:
                fin = fonction()
            except Exception as exc:  # jamais de plantage silencieux
                fin = "Erreur : %s" % exc
            self.after(0, lambda: self._travail_fini(fin))
        threading.Thread(target=run, daemon=True).start()

    def _travail_fini(self, message):
        self.barre.stop()
        self.barre.config(mode="determinate", value=100)
        self.sphere.arreter()
        self.statut.config(text=message)
        self._charger_journal()


if __name__ == "__main__":
    Application().mainloop()
