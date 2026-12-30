"""Menú principal: textos en español y navegación hacia los tres juegos."""
import pytest

JUEGOS = [
    ("Abrir App 1", "Abrir App 1: Crucigramas", "/juegos/crucigramas/interfaz/"),
    ("Abrir App 2", "Abrir App 2: Diferencias", "/juegos/diferencias/juego/"),
    ("Abrir App 3", "Abrir App 3: Sopa de letras", "/juegos/sopa-de-letras/"),
]


def test_raiz_redirige_al_menu(pagina, base):
    pagina.goto(base + "/")
    assert pagina.url == base + "/launcher/web/"


def test_menu_en_espanol(pagina, base):
    pagina.goto(base + "/launcher/web/")
    assert pagina.locator("html").get_attribute("lang") == "es"
    assert pagina.locator("h1").inner_text() == "JUEGOS EN ESPAÑOL"
    assert pagina.title() == "Juegos en español · Menú principal"
    assert pagina.get_by_role("navigation", name="Juegos disponibles").count() == 1


def test_menu_tiene_tres_botones(pagina, base):
    pagina.goto(base + "/launcher/web/")
    botones = pagina.locator("a.btn-grande")
    assert botones.count() == 3
    for i, (texto, etiqueta, _) in enumerate(JUEGOS):
        assert botones.nth(i).inner_text().strip() == texto
        assert botones.nth(i).get_attribute("aria-label") == etiqueta


@pytest.mark.parametrize("indice", range(3))
def test_cada_boton_abre_su_juego(pagina, base, indice):
    pagina.goto(base + "/launcher/web/")
    pagina.locator("a.btn-grande").nth(indice).click()
    pagina.wait_for_load_state()
    assert pagina.url.startswith(base + JUEGOS[indice][2])
    assert pagina.locator("html").get_attribute("lang") == "es"
