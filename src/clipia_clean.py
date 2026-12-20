# -*- coding: utf-8 -*-
"""Clipia Clean - interface graphique (Tkinter, aucun module externe).

Esprit Clipia : fond noir profond, violet, cyan, orange.
Design professionnel v1.2.0 : logo Clipia Clean central et bien visible ;
pendant le travail, ses anneaux de scan tournent avec des couleurs qui
defilent comme un RGB (exigence de Fab, 2026-12-19, design renforce le
2026-12-20 sans changer le moteur de nettoyage).

Lancer : python clipia_clean.py   (ou l'executable compile par PyInstaller)
"""
import colorsys, math, os, sys, threading, time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corbeille, doublons, gros_fichiers, moteur, registre

NOIR = "#050510"
NOIR2 = "#0b0b18"
PANEL = "#0d0d1f"
HERO = "#0a0618"
BORDURE = "#2b2145"
VIOLET = "#8b5cf6"
VIOLET_CLAIR = "#a78bfa"
CYAN = "#22d3ee"
ORANGE = "#fb923c"
BLANC = "#f4f4fa"
GRIS = "#a7a7bb"


def chemin_ressource(nom):
    """Retrouve un visuel, en développement comme dans l'exe PyInstaller."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, nom)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", nom)


# GUID des dossiers connus Windows (SHGetKnownFolderPath) : ils donnent le
# VRAI emplacement, y compris quand Windows l'a déplacé vers OneDrive.
_GUIDS_DOSSIERS = {
    "Documents": "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}",
    "Téléchargements": "{374DE290-123F-4565-9164-39C4925E467B}",
    "Images": "{33E28130-4E1E-4676-835A-98395C3BC3BB}",
    "Vidéos": "{18989B1D-99B5-455B-841C-AB7C74E4DDFC}",
    "Musique": "{4BD8D571-6D19-48D3-BE97-422220080E43}",
    "Bureau": "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}",
}


def dossiers_personnels():
    """Les dossiers personnels réels de l'utilisateur, comme Net Fab.

    Net Fab passe par les dossiers connus de Windows
    ([Environment]::GetFolderPath) : il trouve les fichiers là où ils
    sont vraiment. L'ancienne version de Clipia Clean devinait
    « ~\\Documents » — dossier souvent vide quand Windows a déplacé les
    bibliothèques vers OneDrive, d'où des recherches de doublons qui ne
    trouvaient rien chez Fab (corrigé le 2026-12-20).
    """
    trouves = []
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                            ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

            shell32 = ctypes.windll.shell32
            ole32 = ctypes.windll.ole32
            for guid_txt in _GUIDS_DOSSIERS.values():
                guid = GUID()
                if ole32.CLSIDFromString(guid_txt, ctypes.byref(guid)) != 0:
                    continue
                ptr = ctypes.c_wchar_p()
                if shell32.SHGetKnownFolderPath(
                        ctypes.byref(guid), 0, None, ctypes.byref(ptr)) == 0 and ptr.value:
                    trouves.append(ptr.value)
                    ole32.CoTaskMemFree(ptr)
        except Exception:
            trouves = []
    if not trouves:
        for nom in ("Documents", "Downloads", "Pictures", "Videos", "Music", "Desktop"):
            trouves.append(os.path.expanduser(os.path.join("~", nom)))
    return [d for d in dict.fromkeys(trouves) if d and os.path.isdir(d)]


class LogoSphere(tk.Canvas):
    """Logo central Clipia Clean entouré de la sphère de scan RGB.

    Au repos, le logo reste parfaitement net, avec un fin anneau Clipia.
    Pendant un travail, les anneaux tournent autour du logo et changent de
    couleur façon RGB ; le logo lui-même ne bouge pas, pour rester lisible
    et professionnel.
    """

    def __init__(self, parent, taille=190):
        super().__init__(parent, width=taille, height=taille,
                         bg=HERO, highlightthickness=0)
        self.taille = taille
        self.angle = 0.0
        self.teinte = 0.0
        self.actif = False
        self._job = None
        self.image_logo = None
        try:
            # Version 190 px préparée pour l'interface : nette et légère.
            self.image_logo = tk.PhotoImage(
                file=chemin_ressource("logo-clipia-clean-ui.png"))
        except tk.TclError:
            self.image_logo = None
        self._dessiner_repos()

    def demarrer(self):
        if not self.actif:
            self.actif = True
            self._animer()

    def arreter(self):
        self.actif = False
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self._dessiner_repos()

    def _rgb(self, decalage):
        r, g, b = colorsys.hsv_to_rgb((self.teinte + decalage) % 1.0, 0.85, 1.0)
        return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))

    def _logo(self):
        c = self.taille / 2
        if self.image_logo:
            self.create_image(c, c, image=self.image_logo)
        else:
            # Repli intégré si le visuel est absent : jamais d'écran vide.
            self.create_oval(c - 62, c - 62, c + 62, c + 62,
                             outline=VIOLET, width=5)
            self.create_text(c, c - 8, text="C", fill=BLANC,
                             font=("Segoe UI", 54, "bold"))
            self.create_text(c, c + 48, text="CLIPIA CLEAN", fill=CYAN,
                             font=("Segoe UI", 10, "bold"))

    def _dessiner_repos(self):
        self.delete("all")
        c = self.taille / 2
        r = 84
        self.create_arc(c - r, c - r, c + r, c + r, start=18, extent=118,
                        style="arc", outline=VIOLET, width=3)
        self.create_arc(c - r, c - r, c + r, c + r, start=205, extent=92,
                        style="arc", outline=CYAN, width=3)
        self.create_arc(c - r, c - r, c + r, c + r, start=318, extent=28,
                        style="arc", outline=ORANGE, width=3)
        self._logo()

    def _animer(self):
        if not self.actif:
            return
        self.delete("all")
        c = self.taille / 2
        for i, rayon in enumerate((88, 81)):
            depart = math.degrees(self.angle) + i * 57
            self.create_arc(c - rayon, c - rayon, c + rayon, c + rayon,
                            start=depart, extent=112 - i * 24, style="arc",
                            outline=self._rgb(i * 0.16), width=4)
        x = c + 88 * math.cos(self.angle)
        y = c + 88 * math.sin(self.angle)
        self.create_oval(x - 5, y - 5, x + 5, y + 5,
                         fill=self._rgb(0.45), outline="")
        self._logo()
        self.create_text(c, self.taille - 7, text="SCAN EN COURS…",
                         fill=BLANC, font=("Segoe UI", 8, "bold"))
        self.angle += 0.19
        self.teinte += 0.011
        self._job = self.after(40, self._animer)


# Compatibilité avec l'ancien nom utilisé par le reste de l'interface.
SphereRGB = LogoSphere


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Clipia Clean — Clipia Studio")
        self.configure(bg=NOIR)
        self.geometry("1000x740")
        self.minsize(880, 620)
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
        style.configure("TCheckbutton", background="#121226", foreground=BLANC,
                        font=("Segoe UI", 10), focuscolor="#121226")
        style.map("TCheckbutton", background=[("active", "#121226")],
                  foreground=[("active", BLANC)])
        style.configure("TNotebook", background=NOIR, borderwidth=0)
        style.configure("TNotebook.Tab", background="#17122b", foreground=GRIS,
                        font=("Segoe UI", 10, "bold"), padding=(16, 9),
                        borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", VIOLET), ("active", "#241845")],
                  foreground=[("selected", "white"), ("active", BLANC)])
        style.configure("Clipia.Horizontal.TProgressbar", troughcolor="#17122b",
                        background=CYAN, bordercolor="#17122b",
                        lightcolor=CYAN, darkcolor=CYAN, thickness=8)

        # --- Hero : le logo est la pièce centrale de l'écran d'accueil. ---
        hero = tk.Frame(self, bg=HERO, highlightbackground=BORDURE,
                        highlightthickness=1)
        hero.pack(fill="x", padx=14, pady=(14, 8))
        barre_marque = tk.Frame(hero, bg=HERO)
        barre_marque.pack(fill="x", padx=16, pady=(10, 0))
        tk.Label(barre_marque, text="CLIPIA STUDIO", bg=HERO, fg=CYAN,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(barre_marque, text="NETTOYAGE  •  SIMPLICITÉ  •  PRUDENCE",
                 bg=HERO, fg=GRIS, font=("Segoe UI", 8, "bold")).pack(side="right")

        # Bandeau en trois zones : les informations entourent le logo,
        # qui reste seul au centre et bien visible, sans écraser la suite.
        bande = tk.Frame(hero, bg=HERO)
        bande.pack(fill="x", padx=18, pady=(2, 10))
        bande.grid_columnconfigure(0, weight=1)
        bande.grid_columnconfigure(1, weight=0)
        bande.grid_columnconfigure(2, weight=1)

        gauche = tk.Frame(bande, bg=HERO)
        gauche.grid(row=0, column=0, sticky="w")
        tk.Label(gauche, text="Un nettoyage maîtrisé", bg=HERO, fg=BLANC,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(8, 7))
        for texte in ("✓ Léger sur petite machine", "✓ Aperçu avant nettoyage",
                      "✓ Journal complet"):
            tk.Label(gauche, text=texte, bg="#17102e", fg="#ddd6fe",
                     font=("Segoe UI", 8, "bold"), padx=9, pady=4).pack(
                         anchor="w", pady=2)

        centre = tk.Frame(bande, bg=HERO)
        centre.grid(row=0, column=1, padx=12)
        self.sphere = LogoSphere(centre)
        self.sphere.pack()
        if self.sphere.image_logo:
            try:
                self.iconphoto(True, self.sphere.image_logo)
            except tk.TclError:
                pass
        ligne_titre = tk.Frame(centre, bg=HERO)
        ligne_titre.pack(pady=(0, 0))
        tk.Label(ligne_titre, text="CLIPIA", bg=HERO, fg=VIOLET_CLAIR,
                 font=("Segoe UI", 24, "bold")).pack(side="left")
        tk.Label(ligne_titre, text=" CLEAN", bg=HERO, fg=CYAN,
                 font=("Segoe UI", 24, "bold")).pack(side="left")
        tk.Label(centre, text="Le nettoyeur Windows léger, clair et prudent.",
                 bg=HERO, fg="#d9d9e8", font=("Segoe UI", 9)).pack()

        droite = tk.Frame(bande, bg=HERO)
        droite.grid(row=0, column=2, sticky="e")
        tk.Label(droite, text="ÉTAT", bg=HERO, fg=GRIS,
                 font=("Segoe UI", 8, "bold")).pack(anchor="e", pady=(8, 3))
        self.statut = tk.Label(droite, text="Prêt.", bg=HERO, fg=CYAN,
                               font=("Segoe UI", 11, "bold"), justify="right",
                               wraplength=230)
        self.statut.pack(anchor="e")
        self.barre = ttk.Progressbar(droite, length=230, mode="determinate",
                                     style="Clipia.Horizontal.TProgressbar")
        self.barre.pack(anchor="e", pady=(8, 7))
        tk.Label(droite, text="Pendant le travail, les anneaux\n"
                              "du logo scannent en couleurs RGB.",
                 bg=HERO, fg=GRIS, font=("Segoe UI", 8),
                 justify="right").pack(anchor="e")

        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True, padx=14, pady=4)
        self._onglet_nettoyage(onglets)
        self._onglet_doublons(onglets)
        self._onglet_gros(onglets)
        self._onglet_registre(onglets)
        self._onglet_journal(onglets)
        tk.Label(self, text="Clipia Clean  •  Conçu par Clipia Studio  •  "
                            "Pensé pour rester léger, même sur un petit PC.",
                 bg=NOIR, fg="#68687e", font=("Segoe UI", 8)).pack(pady=(1, 7))

    def _cadre(self, parent):
        f = tk.Frame(parent, bg=PANEL, highlightbackground=BORDURE,
                     highlightthickness=1)
        f.pack(fill="both", expand=True, padx=8, pady=8)
        return f

    def _bouton(self, parent, texte, commande, fond=VIOLET, texte_fg="white"):
        return tk.Button(parent, text=texte, bg=fond, fg=texte_fg,
                         activebackground=fond, activeforeground=texte_fg,
                         font=("Segoe UI", 10, "bold"), relief="flat",
                         padx=16, pady=8, cursor="hand2", command=commande)

    # ---------- onglet Nettoyage rapide ----------
    def _onglet_nettoyage(self, onglets):
        page = tk.Frame(bg=PANEL)
        onglets.add(page, text="  Nettoyage rapide  ")
        f = self._cadre(page)
        tk.Label(f, text="Nettoyage rapide", bg=PANEL, fg=BLANC,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(f, text="Analyse d’abord, choisis ensuite. Rien ne part sans ton accord.",
                 bg=PANEL, fg=GRIS, font=("Segoe UI", 9)).pack(anchor="w", pady=(1, 9))
        self.cases = {}
        grille = tk.Frame(f, bg=PANEL)
        grille.pack(fill="x")
        grille.grid_columnconfigure(0, weight=1)
        grille.grid_columnconfigure(1, weight=1)
        for i, (cle, libelle, admin) in enumerate(moteur.CATEGORIES):
            var = tk.BooleanVar(value=not admin)
            ligne = tk.Frame(grille, bg="#121226",
                             highlightbackground="#241b3d", highlightthickness=1)
            ligne.grid(row=i // 2, column=i % 2, sticky="ew", padx=3, pady=2)
            ttk.Checkbutton(ligne, text=libelle + ("  [admin]" if admin else ""),
                            variable=var).pack(side="left", padx=8, pady=2)
            lbl = tk.Label(ligne, text="", bg="#121226", fg=ORANGE, font=("Segoe UI", 10))
            lbl.pack(side="right", padx=10)
            self.cases[cle] = (var, lbl)
        boutons = tk.Frame(f, bg=PANEL)
        boutons.pack(fill="x", pady=12)
        self._bouton(boutons, "Analyser", self._analyser).pack(side="left", padx=4)
        self._bouton(boutons, "Nettoyer", self._nettoyer,
                     fond=ORANGE, texte_fg="black").pack(side="left", padx=4)
        tk.Label(f, text="Seuls des fichiers régénérables sont supprimés. "
                         "Les catégories [admin] demandent de relancer en administrateur.",
                 bg=PANEL, fg="#c9c9d8", font=("Segoe UI", 9), wraplength=760,
                 justify="left").pack(anchor="w")

    def _analyser(self):
        self._travail("Analyse en cours…", self._analyse_fond,
                      apres=self._afficher_analyse)

    def _analyse_fond(self):
        # Données seulement (thread d'arrière-plan) ; l'affichage des
        # étiquettes se fait dans _afficher_analyse, thread principal.
        self.resultats_analyse = moteur.analyser(self.racines)
        total = sum(res["taille"] for res in self.resultats_analyse.values())
        self.journal.ecrire("Analyse : %s récupérables." % moteur.taille_humaine(total))
        return "Analyse terminée : %s récupérables." % moteur.taille_humaine(total)

    def _afficher_analyse(self):
        for cle, res in self.resultats_analyse.items():
            if cle in self.cases:
                self.cases[cle][1].config(
                    text="%d fichiers — %s" % (res["nb"], moteur.taille_humaine(res["taille"])))

    def _nettoyer(self):
        cles = [c for c, (v, _l) in self.cases.items() if v.get()]
        if not cles:
            messagebox.showinfo("Clipia Clean", "Coche au moins une catégorie.")
            return
        if not messagebox.askyesno("Clipia Clean",
                                   "Nettoyer les catégories cochées ?"):
            return
        self._travail("Nettoyage en cours…", lambda: self._nettoyage_fond(cles),
                      apres=self._afficher_analyse)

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
        page = tk.Frame(bg=PANEL)
        onglets.add(page, text="  Doublons  ")
        f = self._cadre(page)
        tk.Label(f, text="Doublons", bg=PANEL, fg=BLANC,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 5))
        tk.Label(f, text="Doublons par contenu (empreinte SHA-256). Une copie de "
                         "chaque groupe est toujours conservée ; les autres partent "
                         "à la Corbeille, seulement si tu les coches.",
                 bg=PANEL, fg="#c9c9d8", font=("Segoe UI", 9), wraplength=880,
                 justify="left").pack(anchor="w")
        # Dossiers explorés : pré-remplis avec les vrais dossiers Windows
        # (OneDrive compris), modifiables comme dans Net Fab.
        tk.Label(f, text="Dossiers à explorer :", bg=PANEL, fg=BLANC,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 2))
        zone_dossiers = tk.Frame(f, bg=PANEL)
        zone_dossiers.pack(fill="x")
        self.liste_dossiers = tk.Listbox(
            zone_dossiers, bg=NOIR2, fg=BLANC, height=3, font=("Consolas", 9),
            relief="flat", highlightthickness=1, highlightbackground=BORDURE,
            selectbackground=VIOLET, selectforeground="white", activestyle="none")
        self.liste_dossiers.pack(side="left", fill="x", expand=True)
        for d in dossiers_personnels():
            self.liste_dossiers.insert("end", d)
        boutons_dossiers = tk.Frame(zone_dossiers, bg=PANEL)
        boutons_dossiers.pack(side="left", padx=(8, 0))
        self._bouton(boutons_dossiers, "Ajouter un dossier…",
                     self._ajouter_dossier).pack(anchor="w", pady=(0, 4))
        self._bouton(boutons_dossiers, "Retirer",
                     self._retirer_dossier, fond="#241845").pack(anchor="w")
        ligne_recherche = tk.Frame(f, bg=PANEL)
        ligne_recherche.pack(fill="x", pady=8)
        self._bouton(ligne_recherche, "Rechercher les doublons",
                     self._chercher_doublons).pack(side="left")
        tk.Label(ligne_recherche, text="Ignorer les fichiers de moins de (Ko) :",
                 bg=PANEL, fg="#c9c9d8", font=("Segoe UI", 9)).pack(
                     side="left", padx=(14, 4))
        self.seuil_doublons = tk.Spinbox(
            ligne_recherche, from_=0, to=1000000, width=8,
            bg=NOIR2, fg=BLANC, font=("Consolas", 10), relief="flat",
            highlightthickness=1, highlightbackground=BORDURE,
            buttonbackground="#241845", insertbackground=BLANC)
        self.seuil_doublons.delete(0, "end")
        self.seuil_doublons.insert(0, "100")
        self.seuil_doublons.pack(side="left")
        # Le bouton Corbeille est placé en bas AVANT la liste : il reste
        # toujours visible, la liste prend la place du milieu.
        self._bouton(f, "Envoyer la sélection à la Corbeille",
                     self._corbeille_doublons, fond=ORANGE,
                     texte_fg="black").pack(side="bottom", anchor="w", pady=(8, 0))
        self.liste_doublons = tk.Listbox(
            f, bg=NOIR2, fg=BLANC, height=5, font=("Consolas", 9),
            selectmode="multiple", relief="flat", highlightthickness=1,
            highlightbackground=BORDURE, selectbackground=VIOLET,
            selectforeground="white", activestyle="none")
        self.liste_doublons.pack(fill="both", expand=True)
        self._lignes_doublons = []  # chemins correspondant aux lignes affichées

    def _ajouter_dossier(self):
        choix = filedialog.askdirectory(title="Choisis un dossier à explorer")
        if choix:
            choix = os.path.normpath(choix)
            if choix not in self.liste_dossiers.get(0, "end"):
                self.liste_dossiers.insert("end", choix)

    def _retirer_dossier(self):
        for i in reversed(self.liste_dossiers.curselection()):
            self.liste_dossiers.delete(i)

    def _chercher_doublons(self):
        dossiers = [d for d in self.liste_dossiers.get(0, "end")
                    if os.path.isdir(d)]
        if not dossiers:
            messagebox.showinfo("Clipia Clean", "Ajoute au moins un dossier à explorer.")
            return
        try:
            seuil = max(0, int(self.seuil_doublons.get())) * 1024
        except ValueError:
            seuil = 100 * 1024
        self._travail("Recherche des doublons…",
                      lambda: self._doublons_fond(dossiers, seuil),
                      apres=self._afficher_doublons)

    def _doublons_fond(self, dossiers, seuil):
        # Thread d'arrière-plan : AUCUN accès aux widgets ici (Tkinter
        # exige le thread principal, sinon l'affichage peut ne jamais
        # arriver sous Windows). On ne remplit que des données ; la mise
        # à jour de la liste se fait dans _afficher_doublons, thread
        # principal, via le paramètre apres de _travail.
        self.groupes_doublons = doublons.chercher(dossiers, taille_min=seuil)
        total = sum(g["recuperable"] for g in self.groupes_doublons)
        return "%d groupes de doublons : %s récupérables." % (
            len(self.groupes_doublons), moteur.taille_humaine(total))

    def _afficher_doublons(self):
        self.liste_doublons.delete(0, "end")
        self._lignes_doublons = []
        for g in self.groupes_doublons:
            for i, chemin in enumerate(g["fichiers"]):
                garde = " (copie conservée)" if i == 0 else ""
                self.liste_doublons.insert(
                    "end", "%s — %s%s" % (chemin, moteur.taille_humaine(g["taille"]), garde))
                self._lignes_doublons.append(None if i == 0 else chemin)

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
        page = tk.Frame(bg=PANEL)
        onglets.add(page, text="  Gros fichiers  ")
        f = self._cadre(page)
        tk.Label(f, text="Gros fichiers", bg=PANEL, fg=BLANC,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 5))
        tk.Label(f, text="Gros fichiers dans les dossiers à explorer de l'onglet "
                         "Doublons (même liste que Net Fab). Rien n'est coché par "
                         "défaut : tu choisis, puis Corbeille.",
                 bg=PANEL, fg="#c9c9d8", font=("Segoe UI", 9), wraplength=880,
                 justify="left").pack(anchor="w")
        ligne_gros = tk.Frame(f, bg=PANEL)
        ligne_gros.pack(fill="x", pady=8)
        self._bouton(ligne_gros, "Rechercher les gros fichiers",
                     self._chercher_gros).pack(side="left")
        tk.Label(ligne_gros, text="Seuil (Mo) :", bg=PANEL, fg="#c9c9d8",
                 font=("Segoe UI", 9)).pack(side="left", padx=(14, 4))
        self.seuil_gros = tk.Spinbox(
            ligne_gros, from_=1, to=100000, width=8,
            bg=NOIR2, fg=BLANC, font=("Consolas", 10), relief="flat",
            highlightthickness=1, highlightbackground=BORDURE,
            buttonbackground="#241845", insertbackground=BLANC)
        self.seuil_gros.delete(0, "end")
        self.seuil_gros.insert(0, "100")
        self.seuil_gros.pack(side="left")
        self._bouton(f, "Envoyer la sélection à la Corbeille",
                     self._corbeille_gros, fond=ORANGE,
                     texte_fg="black").pack(side="bottom", anchor="w", pady=(8, 0))
        self.liste_gros_ui = tk.Listbox(
            f, bg=NOIR2, fg=BLANC, height=12, font=("Consolas", 9),
            selectmode="multiple", relief="flat", highlightthickness=1,
            highlightbackground=BORDURE, selectbackground=VIOLET,
            selectforeground="white", activestyle="none")
        self.liste_gros_ui.pack(fill="both", expand=True)

    def _chercher_gros(self):
        # Même liste de dossiers que l'onglet Doublons (comme Net Fab).
        # Avant : tout le dossier utilisateur (~), AppData compris — long
        # sur une petite machine et plein de fichiers système proposés
        # à la corbeille, alors que l'étiquette disait « dossiers
        # personnels ». Corrigé le 2026-12-20.
        dossiers = [d for d in self.liste_dossiers.get(0, "end")
                    if os.path.isdir(d)]
        if not dossiers:
            messagebox.showinfo("Clipia Clean",
                                "Ajoute au moins un dossier dans l'onglet Doublons.")
            return
        try:
            seuil = max(1, int(self.seuil_gros.get())) * 1024 * 1024
        except ValueError:
            seuil = 100 * 1024 * 1024
        self._travail("Recherche des gros fichiers…",
                      lambda: self._gros_fond(dossiers, seuil),
                      apres=self._afficher_gros)

    def _gros_fond(self, dossiers, seuil):
        self.liste_gros = gros_fichiers.chercher(dossiers, seuil=seuil)
        return "%d gros fichiers trouvés." % len(self.liste_gros)

    def _afficher_gros(self):
        self.liste_gros_ui.delete(0, "end")
        for g in self.liste_gros:
            self.liste_gros_ui.insert(
                "end", "%s — %s%s" % (g["chemin"], moteur.taille_humaine(g["taille"]),
                                      "  [installateur]" if g["installateur"] else ""))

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
        page = tk.Frame(bg=PANEL)
        onglets.add(page, text="  Registre (prudent)  ")
        f = self._cadre(page)
        tk.Label(f, text="Registre prudent", bg=PANEL, fg=BLANC,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 5))
        tk.Label(f, text="Analyse en LECTURE SEULE : désinstallations orphelines et "
                         "démarrages pointant vers des fichiers disparus. La suppression "
                         "exige un point de restauration ET un export .reg de secours ; "
                         "si l'export échoue, rien n'est touché.",
                 bg="#21130b", fg=ORANGE, font=("Segoe UI", 9), wraplength=880,
                 justify="left", padx=10, pady=8).pack(fill="x", anchor="w")
        self._bouton(f, "Analyser le registre (lecture seule)",
                     self._analyser_registre).pack(anchor="w", pady=8)
        self.liste_registre = tk.Listbox(
            f, bg=NOIR2, fg=BLANC, height=10, font=("Consolas", 9),
            selectmode="multiple", relief="flat", highlightthickness=1,
            highlightbackground=BORDURE, selectbackground=VIOLET,
            selectforeground="white", activestyle="none")
        self.liste_registre.pack(fill="both", expand=True)
        self._bouton(f, "Supprimer la sélection (avec toutes les gardes)",
                     self._supprimer_registre, fond=ORANGE,
                     texte_fg="black").pack(anchor="w", pady=8)

    def _analyser_registre(self):
        self._travail("Analyse du registre…", self._registre_fond,
                      apres=self._afficher_registre)

    def _registre_fond(self):
        self.elements_registre = registre.analyser()
        if not moteur.IS_WIN:
            return "Registre : disponible sous Windows uniquement."
        return "%d élément(s) signalé(s), lecture seule." % len(self.elements_registre)

    def _afficher_registre(self):
        self.liste_registre.delete(0, "end")
        for e in self.elements_registre:
            self.liste_registre.insert("end", "[%s] %s" % (e["type"], e["detail"]))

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
                # Causes réelles, par fréquence : protection système
                # désactivée (cas par défaut sur beaucoup de Windows),
                # point déjà créé il y a moins de 24 h (limite Windows),
                # droits admin manquants. On les dit toutes, clairement.
                return ("Point de restauration refusé par Windows : rien n'a été touché. "
                        "Causes possibles : protection système désactivée (Panneau de "
                        "configuration > Récupération > Configurer la restauration du "
                        "système), point déjà créé il y a moins de 24 h, ou droits "
                        "administrateur manquants (relance Clipia Clean en administrateur).")
            dossier = os.path.join(os.path.dirname(self.journal.chemin), "exports-reg")
            messages = []
            for e in choix:
                ok, raison = registre.supprimer_element(
                    e, dossier, journal=self.journal, point_restauration_ok=ok_point)
                messages.append("%s : %s" % (e["detail"], raison))
            self._registre_fond()
            return " | ".join(messages)
        self._travail("Nettoyage du registre (avec gardes)…", fond,
                      apres=self._afficher_registre)

    # ---------- onglet Journal ----------
    def _onglet_journal(self, onglets):
        page = tk.Frame(bg=PANEL)
        onglets.add(page, text="  Journal  ")
        f = self._cadre(page)
        tk.Label(f, text="Journal", bg=PANEL, fg=BLANC,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 5))
        self._bouton(f, "Recharger le journal",
                     self._charger_journal).pack(side="bottom", anchor="w", pady=(6, 0))
        self.texte_journal = tk.Text(
            f, bg=NOIR2, fg=BLANC, font=("Consolas", 9), relief="flat",
            highlightthickness=1, highlightbackground=BORDURE,
            insertbackground=BLANC, padx=8, pady=8)
        self.texte_journal.pack(fill="both", expand=True)
        self._charger_journal()

    def _charger_journal(self):
        self.texte_journal.delete("1.0", "end")
        try:
            with open(self.journal.chemin, encoding="utf-8") as fh:
                self.texte_journal.insert("1.0", fh.read())
        except OSError:
            self.texte_journal.insert("1.0", "Journal vide pour le moment.")

    # ---------- exécution en arrière-plan + sphère ----------
    def _travail(self, message, fonction, apres=None):
        """Lance `fonction` en arrière-plan (données seulement), puis
        `apres` dans le thread principal pour l'affichage : Tkinter
        n'accepte les widgets que depuis son thread principal."""
        self.statut.config(text=message)
        self.barre.config(mode="indeterminate")
        self.barre.start(12)
        self.sphere.demarrer()

        def run():
            try:
                fin = fonction()
            except Exception as exc:  # jamais de plantage silencieux
                fin = "Erreur : %s" % exc
            self.after(0, lambda: self._travail_fini(fin, apres))
        threading.Thread(target=run, daemon=True).start()

    def _travail_fini(self, message, apres=None):
        self.barre.stop()
        self.barre.config(mode="determinate", value=100)
        self.sphere.arreter()
        if apres:
            try:
                apres()
            except Exception as exc:
                message = "Erreur d'affichage : %s" % exc
        self.statut.config(text=message)
        self._charger_journal()


if __name__ == "__main__":
    Application().mainloop()
