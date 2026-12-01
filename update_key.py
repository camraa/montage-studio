"""Clé PUBLIQUE de signature des mises à jour (intégrée à l'exe quand GitHub le compile).

Vide : les mises à jour ne sont pas signées (ancien fonctionnement).
Remplie : l'app refuse toute mise à jour qui n'est pas signée par TA clé privée.
Pour la créer : PUBLIER_MAJ.bat --nouvelle-cle (voir README, « Mises à jour signées »).
"""
PUBLIC_KEY = ""
