EMERGENCY_BANNER_FR = (
    " En cas d'urgence, appelez maintenant : 141 (SAMU), "
    "15 (Protection civile / Pompiers) ou 112 (depuis un mobile). "
    "Mettez l'appel en haut-parleur : je continue de vous guider pendant l'appel."
)

EMERGENCY_BANNER_AR = (
    "في حالة الطوارئ اتصل الآن: 141 (سامو)، 15 (الوقاية المدنية / المطافئ) "
    "أو 112 (من الهاتف المحمول). فعّل مكبّر الصوت وسأواصل إرشادك أثناء المكالمة."
)


def get_banner(language: str) -> str:
    return EMERGENCY_BANNER_AR if language in ("ar", "darija") else EMERGENCY_BANNER_FR