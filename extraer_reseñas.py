# Entrada: https://isoto-mondragon.github.io/puzztime-resenas/
# Salida: data/resenas_puzztime.csv

from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

class ErrorDescargaResenas(Exception):
    """Indica que no se pudo descargar una página de reseñas."""


def descargar_html(url):
    """Descarga el HTML de una página.

    :param url: Dirección de la página.
    :return: Contenido HTML de la respuesta.
    :raises ErrorDescargaResenas: Si falla la petición HTTP.
    """
    try:
        respuesta = requests.get(url, timeout=30)
        respuesta.raise_for_status()
    except requests.RequestException as error:
        raise ErrorDescargaResenas(
            f"No se pudo descargar la página {url}: {error}"
        ) from error

    return respuesta.text

# Descargamos la portada y buscamos los enlaces a los meses.
url = "https://isoto-mondragon.github.io/puzztime-resenas/"

sopa = BeautifulSoup(descargar_html(url), "html.parser")
enlaces_meses = sopa.select("a.mes")

print("Meses encontrados:", len(enlaces_meses))
assert enlaces_meses, "No se encontraron enlaces a los meses"

resenas_totales = []
control_meses = []

# Abrimos cada mes y buscamos el enlace a su primera página.
for enlace_mes in enlaces_meses:
    mes = enlace_mes["data-mes"]
    esperadas = int(enlace_mes["data-total"])
    url_mes = urljoin(url, enlace_mes["href"])

    sopa_mes = BeautifulSoup(descargar_html(url_mes), "html.parser")

    primera_pagina = sopa_mes.select_one("a.primera-pagina")
    assert primera_pagina is not None, f"Falta la primera página de {mes}"

    url_actual = urljoin(url_mes, primera_pagina["href"])
    resenas_mes = []
    numero_pagina = 1

    # Recorremos las páginas del mes hasta que se acabe el enlace «Siguiente».
    while url_actual is not None:
        print(f"Descargando {mes}, página {numero_pagina}...", flush=True)
        sopa_pagina = BeautifulSoup(descargar_html(url_actual), "html.parser")
        sopa_pagina = BeautifulSoup(descargar_html(url_actual), "html.parser")

        resenas_pagina = sopa_pagina.select("article.resena")

        # Miramos cuántas reseñas trae cada página de septiembre de 2026.
        if mes == "2026-09":
            print(f"Septiembre, página {numero_pagina}: {len(resenas_pagina)} reseñas")

        # Extraemos los campos de cada reseña.
        for resena in resenas_pagina:
            estrellas = resena.select_one("span.estrellas")
            fecha_envio = resena.select_one("time.fecha-envio")
            comentario = resena.select_one("p.texto")
            idioma = resena.select_one("dd.idioma")
            version = resena.select_one("dd.version")
            dispositivo = resena.select_one("dd.dispositivo")

            datos_resena = {
                "id_resena": resena.get("id"),
                "estrellas": int(estrellas["data-rating"]) if estrellas else None,
                "fecha_envio": fecha_envio.get("datetime") if fecha_envio else None,
                "comentario": comentario.get_text(strip=True) if comentario else None,
                "idioma": idioma.get_text(strip=True) if idioma else None,
                "version": version.get_text(strip=True) if version else None,
                "dispositivo": dispositivo.get_text(strip=True) if dispositivo else None,
                "mes_web": mes,
            }
            resenas_mes.append(datos_resena)

        siguiente = sopa_pagina.select_one('a[rel="next"]')
        url_actual = urljoin(url_actual, siguiente["href"]) if siguiente else None
        numero_pagina += 1

    # Miramos las reseñas de junio de 2025, el mes que usamos para la primera prueba.
    if mes == "2025-06":
        print("\nEjemplo de junio de 2025:")
        print(pd.DataFrame(resenas_mes).head(1).to_string(index=False))

    control_meses.append({
        "mes": mes,
        "esperadas": esperadas,
        "extraidas": len(resenas_mes),
    })
    resenas_totales.extend(resenas_mes)

# Comprobamos que el recuento de cada mes coincide con el anunciado en la web.
df_control = pd.DataFrame(control_meses)
print("\nRecuentos por mes:")
print(df_control.to_string(index=False))

assert df_control["extraidas"].eq(df_control["esperadas"]).all(), (
    "Hay meses cuyo recuento no coincide"
)

# Revisamos los IDs, las estrellas, las fechas y los comentarios.
df_resenas = pd.DataFrame(resenas_totales)

ids = df_resenas["id_resena"]
ids_ausentes = ids.isna() | ids.eq("")
ids_repetidos = ids[~ids_ausentes].duplicated()

print("\nIDs ausentes:", ids_ausentes.sum())
print("IDs repetidos:", ids_repetidos.sum())
print("Reseñas sin comentario:", df_resenas["comentario"].fillna("").eq("").sum())

assert not ids_ausentes.any(), "Hay IDs ausentes"
assert not ids_repetidos.any(), "Hay IDs repetidos"
assert df_resenas["estrellas"].isin([1, 2, 3, 4, 5]).all(), (
    "Hay valoraciones ausentes o fuera del rango 1–5"
)

fechas = pd.to_datetime(df_resenas["fecha_envio"], utc=True, errors="coerce")
assert fechas.notna().all(), "Hay fechas de envío ausentes o inválidas"

# Guardamos todas las reseñas, incluidas las valoraciones sin comentario.
df_resenas.to_csv("data/resenas_puzztime.csv", index=False, encoding="utf-8")
print(f"\nCSV guardado: data/resenas_puzztime.csv ({len(df_resenas):,} reseñas)")