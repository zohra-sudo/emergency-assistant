
import re
import unicodedata


def clean_text(text: str, source: str = "") -> str:

    # 1. Normaliser les caractères Unicode
    text = unicodedata.normalize("NFKC", text)

    # 2. Supprimer certains caractères invisibles
    text = text.replace("\u200b", "")
    text = text.replace("\ufeff", "")
    text = text.replace("\u00ad", "")

    # 3. Corriger les mots coupés en fin de ligne
    # Exemple : respira-
    #           tion -> respiration
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)

    # 4. Supprimer les pieds de page du document GES
    if "GES" in source.upper():
        text = re.sub(
            r"Le secourisme et les gestes élémentaires de survie\s*\d*",
            "",
            text,
            flags=re.IGNORECASE
        )

    # 5. Supprimer les pieds de page du document IFRC
    if "IFRC" in source.upper():
        text = re.sub(
            r"International first aid, resuscitation and education guidelines 2025",
            "",
            text,
            flags=re.IGNORECASE
        )
        # Supprimer les pieds de page IFRC
        text = re.sub(
            r"(?im)^\s*FIRST\s+AID\s*\|\s*\d+\s*$",
            "",
            text
        )

    # 6. Supprimer les espaces multiples
    text = re.sub(r"[ \t]+", " ", text)

    # 7. Nettoyer les lignes
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(lines)

    # 8. Réduire les sauts de ligne excessifs
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()
