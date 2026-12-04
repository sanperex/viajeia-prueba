"""Construcción reproducible de los datasets turísticos de Colombia.

Genera dos archivos en ``data/processed/``:

* ``destinos_colombia.csv``: 118 destinos reales de Colombia con costo diario
  estimado por persona en COP (alojamiento medio + comida + transporte local).
* ``hoteles_colombia.csv``: más de 300 hoteles / eco-lodges con nombre de referencia
  real, precios por noche en COP, puntajes por aspecto y reseñas.

IMPORTANTE (datos de demostración): los nombres de destinos y hoteles son
reales, pero los precios, puntajes y reseñas son sintéticos, generados con una
semilla fija para fines académicos. No representan opiniones reales.

Uso:
    python -m src.ml_core.build_datasets
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import pandas as pd

from src.ml_core.catalog_extra import EXTRA_ACTIVIDADES, EXTRA_HOTELES, NEW_DESTINOS

ROOT_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Banco de imágenes reales de Unsplash (IDs verificados en unsplash.com)
# ---------------------------------------------------------------------------
UNSPLASH_PREFIX = "https://images.unsplash.com/"
UNSPLASH_SUFFIX = "?auto=format&fit=crop&w=900&q=80"

IMAGE_POOLS: dict[str, list[str]] = {
    "cartagena": [
        "photo-1534943441045-1009d7cb0bb9", "photo-1536308037887-165852797016",
        "photo-1714686495394-73e2bb1bbd39", "photo-1715503485452-89d50b42ff5d",
        "photo-1633394027858-fff49145f120", "photo-1715503486591-39e62f58a7b3",
        "photo-1560242374-ca6dd3434522",
    ],
    "medellin": [
        "photo-1512250431446-d0b4b57b27ec", "photo-1515366974328-f1181eb25189",
        "photo-1715503234327-b57d32e5da0f", "photo-1548397968-8790c49522db",
        "photo-1590598016835-83cf3357ebc5",
    ],
    "guatape": [
        "photo-1582568742002-499ac33758ce", "photo-1598028060898-c117093edfcb",
        "photo-1764815538777-8eb62197eabd", "photo-1578113391880-e36a0b4f7cbb",
    ],
    "cafetero": [
        "photo-1570197820006-3e46f5ee01bb", "photo-1568489711036-9c94a7d5aea6",
        "photo-1613498248726-8922766cebdb", "photo-1578398192993-b64a40ecb690",
        "photo-1693357483341-204143afdeb7", "photo-1611781638782-0d3cae1cd22e",
        "photo-1714924734087-a2d9d456cce6", "photo-1649616549847-d74c98f36edd",
    ],
    "bogota": [
        "photo-1568632234157-ce7aecd03d0d", "photo-1681145553138-816eb004b846",
        "photo-1720067392108-89b9485aa090", "photo-1568632234165-47bb34c35708",
        "photo-1759375253713-bde59f4f5596",
    ],
    "colonial": [
        "photo-1680552507798-d046e6180ead", "photo-1610396774961-7426ecd9346c",
        "photo-1604074154455-2e5cf522b36c", "photo-1603730646974-96e9be8c25bf",
        "photo-1700107415046-abfb2feb7d9c", "photo-1683688169514-9cabb6e23007",
        "photo-1658369933888-8182ff7b3d46", "photo-1683688169623-8ac1fdd70417",
        "photo-1645740047020-5bd2fbbabe84",
    ],
    "playa": [
        "photo-1649509906219-2f7ce71e938f", "photo-1604343403128-932fdf2a395b",
        "photo-1587369403245-a10d1784662f", "photo-1612815867823-85cf0957890b",
        "photo-1681854534969-80bfa03152dd", "photo-1708716174800-978f0f2762ae",
        "photo-1635079552384-dd8adecd8a7c", "photo-1653407505060-01a86b9e3596",
        "photo-1564399331650-bbfe2aac0a04", "photo-1626837539054-aed20229a83d",
        "photo-1576475510454-b0af18970e6d", "photo-1635519810080-c6da52d4bf75",
    ],
    "isla": [
        "photo-1706219723950-5160b385e91e", "photo-1700188223536-18e8fd260661",
        "photo-1700188223446-883d92810f38", "photo-1700188223509-61a63952a5bc",
    ],
    "ciudad_calida": ["photo-1728588519059-a62e06050425", "photo-1606602842475-a5852a58b399"],
    "selva": [
        "photo-1742648601638-c3062e720d29", "photo-1649346877374-64bad508ca25",
        "photo-1704827466385-0dcf2c0b7965", "photo-1515444347446-4380c4d8a6ed",
    ],
    "desierto": [
        "photo-1585070078219-ac47a0b6cf35", "photo-1571664347345-2ebc72ec4633",
        "photo-1617868340390-bfe0a4b13f4b", "photo-1642714388405-8bf285f6e677",
    ],
    "pacifico": ["photo-1484330191673-3354ce741b46", "photo-1643234874280-69fd18e21cc0"],
    "montana": [
        "photo-1486787284432-3749cdce2660", "photo-1672851612770-f969b3efc02d",
        "photo-1657070174017-cf076ecbc19f", "photo-1657070174397-569b53c68e29",
    ],
    "cascada": [
        "photo-1679534211899-3ebb5ab42a7f", "photo-1611611327080-5f8a43ecdb27",
        "photo-1662998807121-f587253d6adb", "photo-1584372748073-37e042d86a11",
    ],
    "llanos": [
        "photo-1543462496-404f9de5dcb8", "photo-1722894519711-d4e215fdd27e",
        "photo-1623040449684-400d0a6cb178", "photo-1587490743575-e3dd769c28a6",
    ],
    "hotel_room": [
        "photo-1711059985570-4c32ed12a12c", "photo-1578683010236-d716f9a3f461",
        "photo-1631049552057-403cdb8f0658", "photo-1582719478250-c89cae4dc85b",
        "photo-1566665797739-1674de7a421a", "photo-1568495248636-6432b97bd949",
        "photo-1576354302919-96748cb8299e", "photo-1512918728675-ed5a9ecdebfd",
        "photo-1737517302831-e7b8a8eaa97c", "photo-1549638441-b787d2e11f14",
    ],
    "hotel_boutique": [
        "photo-1551882547-ff40c63fe5fa", "photo-1759472659432-3232e42d04d2",
        "photo-1629140727571-9b5c6f6267b4", "photo-1761828122922-5a839ada5b76",
        "photo-1445019980597-93fa8acb246c", "photo-1584132967334-10e028bd69f7",
        "photo-1761039265583-9489b4246454", "photo-1573052905904-34ad8c27f0cc",
    ],
    "hotel_eco": [
        "photo-1754078219069-7565df2033b0", "photo-1772703003096-fe4096559f81",
        "photo-1759150594951-f251de68986b", "photo-1671739961763-c673b8c87d5b",
        "photo-1789930153694-14f21db66d1d", "photo-1775195560641-4fee7a5a7bfe",
        "photo-1789930153509-2c8a0c3ccec4", "photo-1684226910423-a4eb43a03257",
    ],
}


def build_image_url(photo_id: str) -> str:
    """Arma la URL pública de Unsplash optimizada para tarjetas (900 px)."""
    return f"{UNSPLASH_PREFIX}{photo_id}{UNSPLASH_SUFFIX}"


# ---------------------------------------------------------------------------
# Catálogo de destinos: (nombre, departamento, region, costo_diario_cop, clima,
# estilo_tags, descripcion, actividades, mejor_temporada, pool_imagen, hoteles)
# hoteles = lista de (nombre_hotel, tipo)
# ---------------------------------------------------------------------------
DESTINOS: list[tuple] = [
    # ---------------- Caribe ----------------
    ("Cartagena de Indias", "Bolívar", "Caribe", 380000, "cálido",
     "playa|cultura|gastronomía|historia|romántico|fiesta",
     "Ciudad amurallada patrimonio de la humanidad, con calles coloniales llenas de flores, plazas vibrantes y atardeceres frente al mar Caribe.",
     "Recorrer la ciudad amurallada|Visitar el Castillo San Felipe|Caminar por Getsemaní|Paseo en chiva rumbera|Atardecer en el Café del Mar",
     "diciembre a abril", "cartagena",
     [("Sofitel Legend Santa Clara", "lujo"), ("Casa San Agustín", "lujo"), ("Hotel Charleston Santa Teresa", "lujo"),
      ("Bastión Luxury Hotel", "boutique"), ("Hotel Caribe by Faranda", "resort"), ("Selina Cartagena", "hostal"),
      ("Movich Hotel Cartagena de Indias", "boutique"), ("Hotel Casa del Coliseo", "boutique")]),
    ("Islas del Rosario", "Bolívar", "Caribe", 450000, "cálido",
     "playa|descanso|buceo|naturaleza|romántico",
     "Archipiélago de aguas cristalinas y arrecifes coralinos dentro de un parque nacional natural, a una hora en lancha de Cartagena.",
     "Snorkel en arrecifes de coral|Visitar el Oceanario|Plancton luminiscente de noche|Kayak entre manglares",
     "diciembre a abril", "playa",
     [("Hotel San Pedro de Majagua", "eco"), ("Isla del Pirata Hotel", "eco")]),
    ("Playa Blanca, Barú", "Bolívar", "Caribe", 290000, "cálido",
     "playa|descanso|fiesta",
     "Playa de arena blanca y mar turquesa en la península de Barú, ideal para desconectarse en cabañas frente al mar.",
     "Nadar en mar turquesa|Paseo a las islas cercanas|Comer pescado frito con patacón|Dormir en hamaca frente al mar",
     "diciembre a abril", "playa",
     [("Calablanca Beach Resort", "resort"), ("Hotel Las Islas", "lujo")]),
    ("Mompox", "Bolívar", "Caribe", 180000, "cálido",
     "cultura|historia|descanso|gastronomía",
     "Pueblo patrimonio a orillas del río Magdalena, famoso por su filigrana en oro, su Semana Santa y su atmósfera de realismo mágico.",
     "Taller de filigrana momposina|Paseo en lancha por la ciénaga de Pijiño|Recorrer la Albarrada al atardecer|Probar el queso de capa",
     "marzo a abril y diciembre", "colonial",
     [("Hotel Bioma Mompox", "boutique"), ("Hotel Casa Amarilla", "familiar")]),
    ("San Basilio de Palenque", "Bolívar", "Caribe", 150000, "cálido",
     "cultura|historia|gastronomía",
     "Primer pueblo libre de América, patrimonio inmaterial de la humanidad, donde se conservan la lengua palenquera, la música y los dulces tradicionales.",
     "Recorrido cultural con guía palenquero|Clase de champeta y bullerengue|Probar dulces de coco y alegrías|Visitar la estatua de Benkos Biohó",
     "octubre (Festival de Tambores)", "ciudad_calida",
     [("Hostal Casa Palenquera", "hostal")]),
    ("Santa Marta", "Magdalena", "Caribe", 250000, "cálido",
     "playa|cultura|aventura|familia",
     "La ciudad más antigua de Colombia, puerta de entrada al Tayrona y a la Sierra Nevada, con bahías tranquilas y vida nocturna en el centro histórico.",
     "Visitar la Quinta de San Pedro Alejandrino|Playa de Bahía Concha|Atardecer en el Camellón|Tour gastronómico en el Parque de los Novios",
     "diciembre a abril y junio a agosto", "playa",
     [("Hotel Boutique Don Pepe", "boutique"), ("Irotama Resort", "resort"), ("Zuana Beach Resort", "resort"),
      ("Masaya Santa Marta", "hostal")]),
    ("Parque Nacional Natural Tayrona", "Magdalena", "Caribe", 280000, "cálido",
     "playa|naturaleza|aventura|senderismo",
     "Parque natural donde la selva tropical llega hasta playas vírgenes custodiadas por enormes rocas, territorio sagrado de los pueblos de la Sierra.",
     "Caminata a Cabo San Juan|Nadar en La Piscina|Visitar Pueblito Chairama|Avistamiento de monos y aves",
     "diciembre a abril (cerrado en febrero por descanso ecológico)", "playa",
     [("Ecohabs Tayrona", "eco"), ("Playa Brava Teyumakke", "eco")]),
    ("Minca", "Magdalena", "Caribe", 170000, "templado",
     "naturaleza|montaña|aventura|café|descanso",
     "Pueblo de montaña en la Sierra Nevada de Santa Marta, rodeado de cascadas, fincas cafeteras y miradores con vista al mar.",
     "Cascadas de Marinka|Tour de café orgánico|Avistamiento de aves endémicas|Hamacas gigantes en Casa Elemento",
     "diciembre a marzo", "cascada",
     [("Casa Elemento", "eco"), ("Casa Loma Minca", "eco")]),
    ("Taganga", "Magdalena", "Caribe", 190000, "cálido",
     "playa|buceo|aventura|fiesta",
     "Pueblo de pescadores en una bahía protegida, uno de los centros de buceo más económicos del Caribe colombiano.",
     "Curso de buceo PADI|Paseo en lancha a Playa Grande|Snorkel en Bahía de Taganga|Atardecer en el malecón",
     "diciembre a abril", "playa",
     [("Divanga B&B", "boutique"), ("Hotel Ballena Azul", "familiar")]),
    ("Ciudad Perdida (Teyuna)", "Magdalena", "Caribe", 350000, "cálido",
     "aventura|senderismo|historia|naturaleza",
     "Trekking de varios días por la selva de la Sierra Nevada hasta las terrazas de piedra de una ciudad tayrona más antigua que Machu Picchu.",
     "Trekking de 4 a 6 días|Cruzar ríos de montaña|Conocer comunidades kogui|Subir las 1.200 escaleras de piedra",
     "diciembre a marzo", "cascada",
     [("Campamento Paraíso Teyuna", "glamping"), ("Campamento Mumake", "glamping")]),
    ("Palomino", "La Guajira", "Caribe", 200000, "cálido",
     "playa|descanso|naturaleza|aventura",
     "Playa salvaje donde el río Palomino desemboca en el mar, perfecta para bajar en neumático entre la selva y descansar en eco-hoteles.",
     "Tubing por el río Palomino|Yoga en la playa|Visitar comunidades arhuacas|Paseo a caballo por la costa",
     "diciembre a abril", "playa",
     [("Aite Eco Resort", "eco"), ("Dreamer Palomino", "hostal")]),
    ("Cabo de la Vela", "La Guajira", "Caribe", 220000, "desértico",
     "aventura|playa|cultura|naturaleza",
     "Rincón desértico donde el desierto se encuentra con el mar, sagrado para el pueblo wayuu y meca del kitesurf.",
     "Atardecer en el Pilón de Azúcar|Kitesurf|Dormir en chinchorro en ranchería wayuu|Visitar el Ojo de Agua",
     "diciembre a abril y julio a agosto", "desierto",
     [("Ranchería Utta", "eco"), ("Hospedaje Jarrinapi", "hostal")]),
    ("Punta Gallinas", "La Guajira", "Caribe", 320000, "desértico",
     "aventura|naturaleza|playa",
     "El punto más al norte de Sudamérica, con dunas gigantes de Taroa que caen directamente al mar Caribe.",
     "Dunas de Taroa|Faro de Punta Gallinas|Bahía Hondita y flamencos|Recorrido 4x4 por el desierto",
     "diciembre a abril", "desierto",
     [("Hospedaje Luzmila", "hostal"), ("Hospedaje Alexandra", "hostal")]),
    ("Riohacha", "La Guajira", "Caribe", 190000, "cálido",
     "cultura|playa|gastronomía",
     "Capital guajira con un malecón frente al mar, mochilas wayuu artesanales y acceso al Santuario de Flamencos.",
     "Santuario de Fauna y Flora Los Flamencos|Comprar mochilas wayuu en el malecón|Muelle turístico al atardecer|Probar friche guajiro",
     "diciembre a abril", "desierto",
     [("Hotel Taroa Riohacha", "familiar"), ("Hotel Waya Guajira", "resort")]),
    ("Barranquilla", "Atlántico", "Caribe", 230000, "cálido",
     "cultura|gastronomía|fiesta|ciudad",
     "Puerta de oro de Colombia, sede del Carnaval patrimonio de la humanidad, con el Gran Malecón del río Magdalena y gran oferta gastronómica.",
     "Gran Malecón del Río|Museo del Carnaval|Ventana al Mundo|Comer arepa de huevo y butifarra",
     "febrero (Carnaval) y todo el año", "ciudad_calida",
     [("Hotel El Prado", "boutique"), ("Movich Buró 51", "boutique"), ("Dann Carlton Barranquilla", "lujo")]),
    ("Valledupar", "Cesar", "Caribe", 190000, "cálido",
     "cultura|música|gastronomía|fiesta",
     "Cuna del vallenato al pie de la Sierra Nevada, con el río Guatapurí y el famoso Festival de la Leyenda Vallenata.",
     "Balneario Hurtado en el río Guatapurí|Plaza Alfonso López|Casa de la cultura vallenata|Pueblo de Nabusímake",
     "abril (Festival Vallenato)", "ciudad_calida",
     [("Sonesta Hotel Valledupar", "lujo"), ("Hotel Vajamar", "familiar")]),
    ("Tolú y Coveñas", "Sucre", "Caribe", 180000, "cálido",
     "playa|familia|descanso",
     "Golfo de Morrosquillo con playas tranquilas y económicas, ideales para viajes en familia y paseos en bicitaxi por el malecón.",
     "Paseo a islas de San Bernardo|Manglares en la ciénaga de La Caimanera|Malecón de Tolú en bicitaxi|Playas de Coveñas",
     "diciembre a enero y junio a julio", "playa",
     [("Hotel Coveñas Plaza", "familiar"), ("Hotel Mar Adentro Tolú", "familiar")]),
    ("Islas de San Bernardo", "Sucre", "Caribe", 330000, "cálido",
     "playa|buceo|descanso|romántico",
     "Archipiélago con islas como Múcura y Santa Cruz del Islote, la isla más densamente poblada del mundo, rodeadas de agua turquesa.",
     "Visitar Santa Cruz del Islote|Snorkel en Múcura|Kayak en manglares|Playa Tintipán",
     "diciembre a abril", "isla",
     [("Decameron Isla Palma", "resort"), ("Punta Norte Isla Múcura", "eco")]),
    ("Capurganá", "Chocó", "Caribe", 260000, "cálido",
     "playa|naturaleza|buceo|descanso|aventura",
     "Pueblo sin carros en el Darién, entre selva y mar Caribe, con caminatas hasta piscinas naturales y la frontera con Panamá.",
     "Caminata a Sapzurro|El Cielo y sus cascadas en la selva|Buceo en arrecifes|Playa Aguacate",
     "diciembre a abril", "playa",
     [("Hotel Tacarcuna Lodge", "eco"), ("Bahía Lodge Capurganá", "eco")]),
    ("Sapzurro", "Chocó", "Caribe", 230000, "cálido",
     "playa|naturaleza|descanso",
     "Diminuta bahía en el límite con Panamá, rodeada de selva y con aguas cristalinas ideales para nadar con calma.",
     "Cruzar a La Miel (Panamá)|Mirador de la frontera|Snorkel en la bahía|Caminata por la selva",
     "diciembre a abril", "playa",
     [("Cabañas Sapzurro", "eco")]),
    ("Necoclí", "Antioquia", "Caribe", 170000, "cálido",
     "playa|descanso|familia",
     "Playas del Urabá antioqueño con volcán de lodo y ambiente tranquilo, muy accesible para viajes económicos.",
     "Volcán de lodo|Playa del Pescador|Paseo en lancha a San Juan de Urabá|Festival del bullerengue",
     "diciembre a abril", "playa",
     [("Hotel Plaza Necoclí", "familiar")]),
    ("Aracataca", "Magdalena", "Caribe", 140000, "cálido",
     "cultura|historia",
     "Pueblo natal de Gabriel García Márquez, el Macondo real, con la Casa Museo y la estación del tren amarillo.",
     "Casa Museo Gabriel García Márquez|Estación del tren|Telegrafía de Gabriel Eligio|Recorrido macondiano",
     "marzo (aniversario de Gabo)", "colonial",
     [("Hotel Gabriela Aracataca", "familiar")]),
    # ---------------- Insular ----------------
    ("San Andrés", "San Andrés y Providencia", "Insular", 420000, "cálido",
     "playa|buceo|descanso|familia|fiesta",
     "La isla del mar de los siete colores, con playas de arena blanca, cayos cercanos y cultura raizal.",
     "Johnny Cay y Acuario|Buceo en West View|Vuelta a la isla en mula|Hoyo Soplador",
     "enero a abril y julio", "isla",
     [("Decameron Aquarium", "resort"), ("Hotel Casablanca San Andrés", "lujo"), ("Sol Caribe San Andrés", "resort"),
      ("Hotel Lord Pierre", "familiar")]),
    ("Providencia", "San Andrés y Providencia", "Insular", 480000, "cálido",
     "playa|buceo|naturaleza|descanso|romántico",
     "Isla volcánica de montañas verdes y la tercera barrera de coral más grande del mundo, con ambiente tranquilo y raizal.",
     "Cayo Cangrejo|Puente de los Enamorados|Buceo en el Parque McBean Lagoon|Caminata al Peak",
     "enero a abril", "isla",
     [("Deep Blue Hotel Providencia", "boutique"), ("Posada Sirius", "eco")]),
    # ---------------- Antioquia ----------------
    ("Medellín", "Antioquia", "Andina", 260000, "templado",
     "cultura|gastronomía|ciudad|fiesta|innovación",
     "La ciudad de la eterna primavera, transformada por la innovación urbana, el metrocable, sus parques y una vibrante vida nocturna.",
     "Graffitour en la Comuna 13|Metrocable a Parque Arví|Plaza Botero|Vida nocturna en El Poblado|Museo de Antioquia",
     "todo el año; agosto (Feria de las Flores)", "medellin",
     [("The Charlee Hotel", "lujo"), ("Hotel Dann Carlton Medellín", "lujo"), ("Diez Hotel Categoría Colombia", "boutique"),
      ("Selina Medellín", "hostal"), ("Hotel Poblado Plaza", "boutique"), ("Patio del Mundo Hostel", "hostal")]),
    ("Guatapé", "Antioquia", "Andina", 220000, "templado",
     "naturaleza|aventura|descanso|cultura|familia",
     "Pueblo de zócalos coloridos junto al embalse de El Peñol, con la icónica Piedra del Peñol y deportes acuáticos.",
     "Subir los 740 escalones de la Piedra del Peñol|Paseo en lancha por el embalse|Calle de los Zócalos|Jet ski y kayak",
     "diciembre a marzo", "guatape",
     [("Hotel Los Recuerdos", "familiar"), ("Bosko Glamping", "glamping"), ("Mi Casa Guatapé", "hostal")]),
    ("Jardín", "Antioquia", "Andina", 180000, "templado",
     "naturaleza|café|cultura|descanso",
     "Uno de los pueblos más bonitos de Colombia, con casas de colores, plaza con basílica de piedra y montañas cafeteras.",
     "Cueva del Esplendor|Garrucha al Cerro Cristo Rey|Finca cafetera|Gallito de roca en reserva natural",
     "diciembre a marzo", "cafetero",
     [("Hotel Hacienda Balandú", "boutique"), ("Casa Passiflora", "hostal")]),
    ("Santa Fe de Antioquia", "Antioquia", "Andina", 200000, "cálido",
     "cultura|historia|descanso|familia",
     "Ciudad colonial de calles empedradas y clima cálido, a una hora de Medellín, con el Puente de Occidente sobre el río Cauca.",
     "Puente colgante de Occidente|Museo Juan del Corral|Piscinas en hoteles campestres|Probar pulpa de tamarindo",
     "diciembre a marzo", "colonial",
     [("Hotel Mariscal Robledo", "boutique"), ("Hotel Caserón Plaza", "familiar")]),
    ("Jericó", "Antioquia", "Andina", 170000, "templado",
     "cultura|naturaleza|descanso",
     "Pueblo patrimonio del suroeste antioqueño, cuna de la santa Laura Montoya, famoso por sus carrieles y miradores.",
     "Cerro Las Nubes|Jardín Botánico|Museo MAJA|Cable aéreo al Cristo Rey",
     "diciembre a marzo", "cafetero",
     [("Hotel Portón de Jericó", "boutique"), ("Hotel Santa Laura Jericó", "familiar")]),
    ("Reserva Río Claro", "Antioquia", "Andina", 230000, "cálido",
     "naturaleza|aventura|ríos",
     "Cañón de mármol con un río de aguas cristalinas entre la selva del Magdalena Medio, ideal para rafting y espeleología.",
     "Rafting suave en el cañón|Caverna de los guácharos|Canopy|Nadar en aguas de mármol",
     "diciembre a marzo", "cascada",
     [("Reserva Natural Cañón del Río Claro", "eco")]),
    ("San Rafael", "Antioquia", "Andina", 150000, "cálido",
     "naturaleza|ríos|descanso|aventura",
     "Municipio de charcos de agua cristalina y cascadas en el oriente antioqueño, perfecto para planes económicos.",
     "Charco El Encanto|Río Guatapé|Cascada de la Guarnición|Caminatas ecológicas",
     "diciembre a marzo", "cascada",
     [("Hotel Los Charcos San Rafael", "familiar")]),
    ("Támesis", "Antioquia", "Andina", 160000, "templado",
     "naturaleza|aventura|café|cultura",
     "Pueblo del suroeste antioqueño con petroglifos, parapente y paisaje cafetero entre montañas.",
     "Ruta de los petroglifos|Parapente|Tour de café|Charco del Tigre",
     "diciembre a marzo", "cafetero",
     [("Hotel Campestre Támesis", "familiar")]),
    # ---------------- Eje Cafetero ----------------
    ("Salento y Valle de Cocora", "Quindío", "Andina", 200000, "templado",
     "naturaleza|montaña|café|senderismo|descanso",
     "Pueblo colorido del Paisaje Cultural Cafetero y puerta al Valle de Cocora, hogar de la palma de cera, el árbol nacional.",
     "Caminata en el Valle de Cocora|Tour de café en finca|Calle Real y Mirador de Salento|Jugar tejo",
     "diciembre a marzo y julio a agosto", "cafetero",
     [("Hotel Salento Real", "familiar"), ("Bioma Salento Boutique", "boutique"), ("Hostal Ciudad de Segorbe", "hostal"),
      ("Glamping Cocora Wild", "glamping")]),
    ("Filandia", "Quindío", "Andina", 180000, "templado",
     "café|cultura|descanso|naturaleza",
     "Pueblo cafetero de balcones de colores, cestería artesanal y el mirador Colina Iluminada con vista a tres departamentos.",
     "Mirador Colina Iluminada|Cestería en bejuco|Café de origen en la plaza|Bosque de niebla de Barbas Bremen",
     "diciembre a marzo", "cafetero",
     [("Hotel Boutique Casa Mía Filandia", "boutique"), ("Hostal Tibouchina", "hostal")]),
    ("Armenia y Parque del Café", "Quindío", "Andina", 240000, "templado",
     "familia|aventura|café|diversión",
     "Capital del Quindío y base para visitar el Parque del Café, el Jardín Botánico y las haciendas cafeteras.",
     "Parque Nacional del Café|Jardín Botánico del Quindío y mariposario|Museo del Oro Quimbaya|Recorrido en Willys",
     "junio a agosto y diciembre", "cafetero",
     [("Hotel Armenia", "lujo"), ("Hacienda Combia", "boutique"), ("Decameron Las Heliconias", "resort")]),
    ("Panaca y Quimbaya", "Quindío", "Andina", 230000, "templado",
     "familia|naturaleza|diversión",
     "Parque temático agropecuario y fincas campestres con piscina, ideal para viajar con niños en el Eje Cafetero.",
     "Panaca (parque agropecuario)|Show de caballos|Alumbrado de Quimbaya|Fincas con piscina",
     "diciembre y junio a julio", "cafetero",
     [("Hotel Decameron Panaca", "resort"), ("Finca Hotel El Delirio", "finca")]),
    ("Pereira", "Risaralda", "Andina", 210000, "templado",
     "ciudad|café|gastronomía|cultura",
     "Ciudad cafetera y cálida, con el Bolívar Desnudo, el viaducto y acceso rápido a termales y reservas naturales.",
     "Bolívar Desnudo en la plaza|Bioparque Ukumarí|Parque Consotá|Avistamiento de aves en Otún Quimbaya",
     "todo el año", "cafetero",
     [("Movich Hotel de Pereira", "lujo"), ("Hotel Sonesta Pereira", "lujo")]),
    ("Termales de Santa Rosa de Cabal", "Risaralda", "Andina", 260000, "templado",
     "descanso|termales|naturaleza|romántico",
     "Aguas termales naturales rodeadas de cascadas y bosque andino, el plan de descanso por excelencia del Eje Cafetero.",
     "Termales de Santa Rosa|Termales San Vicente|Cascada de 170 metros|Probar chorizo santarrosano",
     "todo el año", "cascada",
     [("Hotel Termales Santa Rosa de Cabal", "resort"), ("Termales San Vicente Cabañas", "eco")]),
    ("Manizales", "Caldas", "Andina", 220000, "frío",
     "cultura|café|montaña|ciudad",
     "Ciudad universitaria de montaña con vista al Nevado del Ruiz, miradores, cable aéreo y la Feria de Manizales.",
     "Torre al Cielo en Chipre|Recinto del Pensamiento|Catedral Basílica|Hacienda Venecia",
     "enero (Feria de Manizales)", "cafetero",
     [("Hotel Estelar Las Colinas", "lujo"), ("Hacienda Venecia", "finca")]),
    ("Parque Nacional Natural Los Nevados", "Caldas", "Andina", 300000, "frío",
     "montaña|aventura|frío|naturaleza|senderismo",
     "Páramos y volcanes nevados a más de 4.000 metros, con frailejones, lagunas glaciares y el imponente Nevado del Ruiz.",
     "Ascenso al Nevado Santa Isabel|Laguna del Otún|Frailejones del páramo|Termales del Ruiz",
     "diciembre a febrero", "montana",
     [("Hotel Termales del Ruiz", "eco"), ("Refugio El Cisne", "eco")]),
    ("Salamina", "Caldas", "Andina", 160000, "templado",
     "cultura|historia|descanso",
     "Pueblo patrimonio de arquitectura de colonización antioqueña, con balcones tallados y el valle de la samaria.",
     "Basílica Menor|Valle de la Samaria (palmas de cera)|Casas de bahareque|Noche de velitas",
     "diciembre", "colonial",
     [("Hotel Casa de Lola Salamina", "boutique")]),
    # ---------------- Santanderes ----------------
    ("San Gil", "Santander", "Andina", 190000, "cálido",
     "aventura|naturaleza|deportes extremos",
     "La capital del turismo de aventura en Colombia: rafting en el río Suárez, parapente, torrentismo y cascadas.",
     "Rafting en el río Suárez|Parapente sobre el cañón|Parque El Gallineral|Cascadas de Juan Curí",
     "diciembre a marzo y julio a agosto", "cascada",
     [("Hotel Bella Isla", "familiar"), ("Macondo Guesthouse", "hostal")]),
    ("Barichara", "Santander", "Andina", 210000, "templado",
     "cultura|descanso|romántico|historia",
     "Considerado el pueblo más bonito de Colombia, con calles de piedra, casas blancas de tapia y el Camino Real a Guane.",
     "Camino Real a Guane|Mirador Salto del Mico|Taller de papel de fique|Hormigas culonas",
     "diciembre a marzo", "colonial",
     [("Hotel Terrazas de Barichara", "boutique"), ("Color de Hormiga Hostel", "hostal")]),
    ("Cañón del Chicamocha", "Santander", "Andina", 230000, "cálido",
     "aventura|naturaleza|familia",
     "Uno de los cañones más profundos de Sudamérica, con un teleférico de 6 km y el Parque Nacional del Chicamocha.",
     "Teleférico del Chicamocha|Parque Panachi|Columpio extremo|Mirador de la Mesa de los Santos",
     "diciembre a marzo", "desierto",
     [("Hotel Refugio La Roca", "eco"), ("Hotel Mesa de los Santos", "finca")]),
    ("Bucaramanga", "Santander", "Andina", 200000, "cálido",
     "ciudad|gastronomía|cultura",
     "La ciudad bonita de los parques, con gastronomía santandereana y cerca de la Mesa de los Santos.",
     "Parque García Rovira|Comer mute y cabrito|Mirador de Piedecuesta|Ecoparque Cerro del Santísimo",
     "todo el año", "colonial",
     [("Hotel Dann Carlton Bucaramanga", "lujo"), ("Hotel Chicamocha", "boutique")]),
    ("Girón", "Santander", "Andina", 160000, "cálido",
     "cultura|historia|gastronomía",
     "Pueblo colonial de casas blancas junto a Bucaramanga, con la Basílica de San Juan Bautista y puentes de piedra.",
     "Basílica de San Juan Bautista|Malecón de Girón|Puentes coloniales|Gastronomía en la plaza",
     "diciembre", "colonial",
     [("Hotel Las Nieves Girón", "familiar")]),
    ("Zapatoca", "Santander", "Andina", 150000, "templado",
     "descanso|cultura|naturaleza",
     "Pueblo de clima perfecto y aire puro a orillas del embalse Topocoro, famoso por su tranquilidad y sus cuevas.",
     "Cueva del Nitro|Mirador Embalse Topocoro|Camino de los Santos|Dulces zapatocas",
     "diciembre a marzo", "colonial",
     [("Hotel Bosques del Mohán", "finca")]),
    ("Curití", "Santander", "Andina", 150000, "cálido",
     "aventura|naturaleza|cultura",
     "Pueblo de artesanías en fique y pozos naturales de agua cristalina, vecino de San Gil.",
     "Pozo Azul|Cueva de la Vaca|Talleres de fique|Quebrada Curití",
     "diciembre a marzo", "cascada",
     [("Hotel Pozo Azul", "familiar")]),
    ("Pamplona", "Norte de Santander", "Andina", 160000, "frío",
     "cultura|historia|frío|gastronomía",
     "Ciudad estudiantil de clima frío, con iglesias coloniales, Semana Santa tradicional y los famosos pasteles de garbanzo.",
     "Semana Santa de Pamplona|Museo Arquidiocesano|Probar pastel de garbanzo|Páramo de Santurbán",
     "marzo a abril", "colonial",
     [("Hotel Cariongo Plaza", "familiar"), ("Hotel El Álamo Pamplona", "familiar")]),
    ("Ocaña y Los Estoraques", "Norte de Santander", "Andina", 140000, "templado",
     "naturaleza|cultura|historia",
     "Formaciones de arenisca del Área Natural Única Los Estoraques y el pueblo de Playa de Belén, patrimonio nacional.",
     "Área Natural Única Los Estoraques|Playa de Belén|Complejo histórico de la Gran Convención|Columnas de arenisca",
     "diciembre a marzo", "desierto",
     [("Hotel Hacaritama Ocaña", "familiar")]),
    # ---------------- Boyacá ----------------
    ("Villa de Leyva", "Boyacá", "Andina", 220000, "frío",
     "cultura|historia|descanso|romántico|frío",
     "Pueblo colonial con una de las plazas empedradas más grandes de América, viñedos, fósiles y cielos despejados.",
     "Plaza Mayor|Museo del Fósil|Pozos Azules|Casa Terracota|Festival de Cometas en agosto",
     "diciembre a marzo y agosto", "colonial",
     [("Hotel Plazuela de San Agustín", "boutique"), ("Hotel Duruelo", "lujo"), ("Hostería del Molino La Mesopotamia", "boutique"),
      ("Renacer Guesthouse", "hostal")]),
    ("Lago de Tota", "Boyacá", "Andina", 180000, "frío",
     "naturaleza|frío|descanso|aventura",
     "El lago natural más grande de Colombia, con Playa Blanca de arena a 3.000 metros, trucha fresca y paisajes de cebolla larga.",
     "Playa Blanca de Tota|Kayak en el lago|Trucha en Aquitania|Mirador del Santuario",
     "diciembre a marzo", "montana",
     [("Hotel Rancho Santa Inés", "finca"), ("Glamping Lago de Tota", "glamping")]),
    ("Monguí", "Boyacá", "Andina", 150000, "frío",
     "cultura|senderismo|frío|naturaleza",
     "Pueblo patrimonio fabricante de balones artesanales, puerta al Páramo de Ocetá, uno de los más bellos del mundo.",
     "Caminata al Páramo de Ocetá|Puente Real de Calicanto|Fábricas de balones|Basílica de Monguí",
     "diciembre a marzo", "montana",
     [("Hotel La Casona de Monguí", "boutique"), ("Hostal Calicanto Real", "hostal")]),
    ("Sierra Nevada del Cocuy", "Boyacá", "Andina", 280000, "frío",
     "montaña|aventura|senderismo|frío",
     "La mayor masa glaciar de Colombia, con picos de más de 5.000 metros, lagunas y frailejones en Güicán y El Cocuy.",
     "Caminata al Pan de Azúcar|Laguna Grande de la Sierra|Púlpito del Diablo|Pueblo de El Cocuy",
     "diciembre a marzo", "montana",
     [("Cabañas Kanwara", "eco"), ("Hotel Casa Muñoz El Cocuy", "familiar")]),
    ("Paipa", "Boyacá", "Andina", 230000, "frío",
     "termales|descanso|familia|frío",
     "Destino de aguas termales y lago Sochagota, cerca del Pantano de Vargas y su monumento a los Lanceros.",
     "Termales de Paipa|Lago Sochagota|Pantano de Vargas|Probar almojábanas y queso paipa",
     "todo el año", "colonial",
     [("Estelar Paipa Hotel & Centro de Convenciones", "resort"), ("Hotel Casona del Salitre", "boutique")]),
    ("Ráquira", "Boyacá", "Andina", 140000, "frío",
     "cultura|artesanías|frío",
     "La capital de la artesanía en barro de Colombia, con fachadas coloridas y el Desierto de la Candelaria cerca.",
     "Talleres de cerámica|Convento de la Candelaria|Compras de artesanías|Fachadas de colores",
     "diciembre a marzo", "colonial",
     [("Hostería Nemqueteba", "familiar")]),
    ("Tunja", "Boyacá", "Andina", 170000, "frío",
     "cultura|historia|frío",
     "Ciudad colonial con algunas de las iglesias más ricas de América y cercana al Puente de Boyacá.",
     "Puente de Boyacá|Casa del Fundador|Iglesia de Santo Domingo|Festival Internacional de la Cultura",
     "agosto y diciembre", "colonial",
     [("Hotel Hunza", "lujo"), ("Hotel Boutique Casa Real Tunja", "boutique")]),
    ("Iza", "Boyacá", "Andina", 150000, "frío",
     "termales|gastronomía|descanso|frío",
     "Pequeño pueblo de postres en la plaza y piscinas termales, uno de los más lindos de Boyacá.",
     "Plaza de los postres|Termales de Iza|Mirador del pueblo|Caminata al valle del Cusagüí",
     "todo el año", "colonial",
     [("Hotel Iza Real", "familiar"), ("Termales Erika Iza", "eco")]),
    ("Chiquinquirá", "Boyacá", "Andina", 140000, "frío",
     "cultura|religioso|historia",
     "Capital religiosa de Colombia, sede de la Basílica de Nuestra Señora del Rosario, patrona del país.",
     "Basílica de Chiquinquirá|Mercado de artesanías en tagua|Museo de la Virgen|Laguna de Fúquene",
     "diciembre (peregrinaciones)", "colonial",
     [("Hotel Sarabita", "familiar")]),
    # ---------------- Cundinamarca / Bogotá ----------------
    ("Bogotá", "Cundinamarca", "Andina", 280000, "frío",
     "cultura|gastronomía|ciudad|museos|fiesta",
     "Capital cosmopolita a 2.600 metros, con La Candelaria colonial, Monserrate, museos de clase mundial y escena gastronómica.",
     "Subir a Monserrate|Museo del Oro|Recorrer La Candelaria|Mercado de Paloquemao|Ciclovía dominical",
     "todo el año", "bogota",
     [("Four Seasons Casa Medina", "lujo"), ("Hotel de la Ópera", "boutique"), ("Hotel Tequendama", "lujo"),
      ("Selina La Candelaria", "hostal"), ("Hotel B3 Virrey", "boutique"), ("Casa Deco", "boutique")]),
    ("Zipaquirá", "Cundinamarca", "Andina", 180000, "frío",
     "cultura|familia|historia|frío",
     "Hogar de la Catedral de Sal, una catedral subterránea tallada en una mina de sal a 180 metros de profundidad.",
     "Catedral de Sal|Centro histórico|Tren turístico de la Sabana|Museo de la Salmuera",
     "todo el año", "colonial",
     [("Hotel Cacique Real", "familiar"), ("Hotel Casa Grande Zipaquirá", "boutique")]),
    ("Guatavita", "Cundinamarca", "Andina", 170000, "frío",
     "cultura|naturaleza|historia|frío",
     "Pueblo blanco junto al embalse de Tominé y la laguna sagrada muisca donde nació la leyenda de El Dorado.",
     "Laguna Sagrada de Guatavita|Embalse de Tominé|Pueblo colonial reconstruido|Velerismo",
     "diciembre a marzo", "montana",
     [("Hotel Boutique Guatavita", "boutique"), ("Hotel Montaña Guatavita", "familiar")]),
    ("Suesca", "Cundinamarca", "Andina", 160000, "frío",
     "aventura|escalada|naturaleza|frío",
     "Meca de la escalada en roca en Colombia, con paredes de arenisca junto al río Bogotá y la laguna verde.",
     "Escalada en las Rocas de Suesca|Laguna de Suesca|Ciclismo de montaña|Rappel",
     "diciembre a marzo", "montana",
     [("Hostal Suesca Rocas", "hostal"), ("Glamping Suesca Valle Verde", "glamping")]),
    ("La Vega", "Cundinamarca", "Andina", 190000, "cálido",
     "descanso|familia|piscina",
     "Escapada de clima cálido a 2 horas de Bogotá, con fincas de piscina, la Laguna del Tabacal y fiestas los fines de semana.",
     "Laguna del Tabacal|Fincas con piscina|Cascadas de Tobia cercanas|Parapente",
     "todo el año (fines de semana)", "cascada",
     [("Hotel Campestre La Vega", "familiar"), ("Hotel Ecopark La Vega", "finca")]),
    ("Villeta", "Cundinamarca", "Andina", 170000, "cálido",
     "descanso|naturaleza|familia",
     "Pueblo panelero de clima cálido con cascadas Los Salto de los Micos y fincas de descanso.",
     "Salto de los Micos|Fiestas de la panela|Piscinas termales|Trapiche panelero",
     "todo el año", "cascada",
     [("Hotel Mediterráneo Villeta", "familiar"), ("Hotel Colonial Plaza Villeta", "familiar")]),
    ("Girardot", "Cundinamarca", "Andina", 210000, "cálido",
     "descanso|familia|piscina|fiesta",
     "Ciudad de clima cálido a orillas del río Magdalena, con grandes condominios, piscinas y el puente férreo histórico.",
     "Piscinas y parques acuáticos|Puente Férreo|Paseo en lancha por el Magdalena|Fiestas del Reinado",
     "todo el año", "ciudad_calida",
     [("Hotel Lagomar El Peñón", "resort"), ("Hotel Waikiki Girardot", "familiar")]),
    ("Parque Natural Chicaque", "Cundinamarca", "Andina", 200000, "templado",
     "naturaleza|senderismo|descanso",
     "Bosque de niebla a 45 minutos de Bogotá, con senderos, refugio de montaña y avistamiento de aves.",
     "Senderismo en bosque de niebla|Cabalgatas|Avistamiento de aves|Noche en el refugio",
     "todo el año", "cascada",
     [("Refugio Chicaque", "eco")]),
    ("Tobia", "Cundinamarca", "Andina", 180000, "cálido",
     "aventura|rafting|naturaleza",
     "Inspección de Nimaima a orillas del río Negro, destino de rafting, torrentismo y canopy cerca de Bogotá.",
     "Rafting en el río Negro|Torrentismo|Canopy|Cabalgatas",
     "todo el año", "cascada",
     [("Hotel Tobia Aventura", "eco")]),
    ("Choachí", "Cundinamarca", "Andina", 170000, "frío",
     "termales|descanso|naturaleza|frío",
     "Pueblo detrás de los cerros orientales con aguas termales y la cascada La Chorrera, la más alta de Colombia.",
     "Cascada La Chorrera|Termales Santa Mónica|Ruta de los páramos|Gastronomía campesina",
     "diciembre a marzo", "cascada",
     [("Termales Santa Mónica", "eco")]),
    # ---------------- Huila / Tolima ----------------
    ("San Agustín", "Huila", "Andina", 170000, "templado",
     "cultura|historia|arqueología|naturaleza",
     "El parque arqueológico más importante de Colombia, con estatuas milenarias, el estrecho del Magdalena y cascadas.",
     "Parque Arqueológico de San Agustín|Estrecho del Magdalena|Salto de Bordones|Cabalgata a La Chaquira",
     "junio a septiembre y diciembre", "cascada",
     [("Hotel Yalconia", "familiar"), ("Finca El Maco", "eco")]),
    ("Desierto de la Tatacoa", "Huila", "Andina", 180000, "desértico",
     "aventura|astronomía|naturaleza|descanso",
     "Bosque seco tropical de laberintos rojos y grises con uno de los cielos más limpios del país para observar estrellas.",
     "Observatorio astronómico|Laberintos del Cuzco|Piscina natural de Los Hoyos|Ciclismo en el desierto",
     "junio a septiembre y diciembre a enero", "desierto",
     [("Hotel Bethel Tatacoa", "glamping"), ("Noches de Saturno", "eco")]),
    ("Tierradentro", "Cauca", "Andina", 150000, "templado",
     "cultura|arqueología|historia|naturaleza",
     "Parque arqueológico de hipogeos (tumbas subterráneas pintadas) en territorio nasa, patrimonio de la humanidad.",
     "Hipogeos de Segovia|Alto del Aguacate|Museo etnográfico|Caminata por montañas nasas",
     "junio a agosto", "montana",
     [("Hotel El Refugio Tierradentro", "eco"), ("Hospedaje Lucerna Tierradentro", "hostal")]),
    ("Honda", "Tolima", "Andina", 170000, "cálido",
     "cultura|historia|descanso",
     "La ciudad de los puentes, antiguo puerto colonial del río Magdalena con calles empedradas y la subienda del bocachico.",
     "Calle de las Trampas|Museo del Río Magdalena|Puente Navarro|Subienda en febrero",
     "febrero y diciembre", "colonial",
     [("Hotel Casa Belle Epoque", "boutique"), ("Hotel Posada Las Trampas", "boutique")]),
    ("Melgar", "Tolima", "Andina", 220000, "cálido",
     "familia|piscina|descanso|fiesta",
     "La ciudad de las piscinas, el plan clásico de clima cálido para familias desde Bogotá.",
     "Parques acuáticos|Piscinas de hoteles|Río Sumapaz|Vida nocturna",
     "todo el año", "ciudad_calida",
     [("Hotel Las Palmas Melgar", "resort"), ("Cafam Melgar", "resort")]),
    ("Ibagué y Cañón del Combeima", "Tolima", "Andina", 170000, "templado",
     "naturaleza|música|montaña|cultura",
     "Capital musical de Colombia y puerta al Cañón del Combeima, con vista al Nevado del Tolima y termales de El Rancho.",
     "Cañón del Combeima|Termales El Rancho|Jardín Botánico San Jorge|Festival Folclórico",
     "junio (Festival Folclórico)", "montana",
     [("Hotel Estelar Altamira", "lujo"), ("Hotel Combeima", "familiar")]),
    # ---------------- Valle / Cauca / Nariño ----------------
    ("Cali", "Valle del Cauca", "Andina", 240000, "cálido",
     "cultura|salsa|gastronomía|fiesta|ciudad",
     "Capital mundial de la salsa, con cultura afro-pacífica, el barrio San Antonio, el Gato del Río y la Feria de Cali.",
     "Clases de salsa caleña|Barrio San Antonio|Cristo Rey|Zoológico de Cali|Feria de Cali en diciembre",
     "diciembre (Feria de Cali)", "ciudad_calida",
     [("Hotel Spiwak Chipichape", "lujo"), ("Hotel Intercontinental Cali", "lujo"), ("Hotel San Antonio Cali", "boutique"),
      ("Selina Cali", "hostal")]),
    ("Buga", "Valle del Cauca", "Andina", 160000, "cálido",
     "cultura|religioso|historia",
     "Ciudad señora del Valle, con la Basílica del Señor de los Milagros, centro de peregrinación nacional.",
     "Basílica del Señor de los Milagros|Laguna de Sonso|Centro histórico|Manjar blanco bugueño",
     "septiembre y Semana Santa", "colonial",
     [("Hotel Guadalajara de Buga", "familiar"), ("Hotel Buga Plaza", "familiar")]),
    ("Lago Calima", "Valle del Cauca", "Andina", 220000, "templado",
     "deportes acuáticos|descanso|aventura|naturaleza",
     "Embalse con vientos constantes, uno de los mejores lugares del mundo para kitesurf y windsurf.",
     "Kitesurf y windsurf|Paseo en velero|Restaurantes campestres|Museo Calima",
     "julio a septiembre", "montana",
     [("Hotel Los Veleros Calima", "familiar"), ("Glamping Calima", "glamping")]),
    ("San Cipriano", "Valle del Cauca", "Pacífico", 140000, "cálido",
     "naturaleza|ríos|aventura",
     "Reserva natural de ríos cristalinos a la que se llega en las famosas brujitas, motos sobre los rieles del tren.",
     "Viaje en brujita por la vía férrea|Tubing en río cristalino|Charcos naturales|Avistamiento de ranas",
     "diciembre a marzo", "selva",
     [("Hospedaje San Cipriano", "hostal")]),
    ("Popayán", "Cauca", "Andina", 180000, "templado",
     "cultura|historia|gastronomía|religioso",
     "La ciudad blanca, ciudad UNESCO de la gastronomía, con procesiones de Semana Santa patrimonio de la humanidad.",
     "Procesiones de Semana Santa|Morro de Tulcán|Probar empanadas de pipián|Puente del Humilladero",
     "marzo a abril", "colonial",
     [("Hotel Dann Monasterio", "boutique"), ("Hotel Camino Real Popayán", "boutique")]),
    ("Silvia", "Cauca", "Andina", 140000, "frío",
     "cultura|indígena|frío",
     "Pueblo de la comunidad misak (guambiana), con su mercado de los martes y paisajes de montaña.",
     "Mercado misak de los martes|Laguna de Ñimbe|Artesanías tejidas|Cabalgatas",
     "todo el año", "montana",
     [("Hotel Casa Turística Silvia", "familiar")]),
    ("Pasto", "Nariño", "Andina", 170000, "frío",
     "cultura|gastronomía|carnaval|frío",
     "Ciudad sorpresa de Colombia, sede del Carnaval de Negros y Blancos y del barniz de Pasto, al pie del volcán Galeras.",
     "Carnaval de Negros y Blancos|Museo del Carnaval|Taller de barniz de Pasto|Probar cuy asado",
     "enero (Carnaval)", "montana",
     [("Hotel Fernando Plaza", "familiar"), ("Hotel Cuellar's", "boutique")]),
    ("Santuario de Las Lajas", "Nariño", "Andina", 150000, "frío",
     "cultura|religioso|historia|frío",
     "Basílica neogótica construida sobre un puente en el cañón del río Guáitara, cerca de Ipiales.",
     "Basílica de Las Lajas|Teleférico de Las Lajas|Ipiales y frontera|Mercado de artesanías",
     "todo el año", "montana",
     [("Hotel Mueses Ipiales", "familiar")]),
    ("Laguna de la Cocha", "Nariño", "Andina", 170000, "frío",
     "naturaleza|frío|descanso|gastronomía",
     "Segundo lago más grande de Colombia, con casas suizas de colores en El Encano y la Isla La Corota.",
     "Paseo en lancha|Santuario Isla La Corota|Trucha arcoíris|Casas de colores de El Encano",
     "diciembre a marzo", "montana",
     [("Hotel Sindamanoy", "eco"), ("Chalet Guamuez", "familiar")]),
    # ---------------- Pacífico ----------------
    ("Nuquí", "Chocó", "Pacífico", 380000, "tropical húmedo",
     "naturaleza|avistamiento|playa|aventura|ballenas",
     "Costa pacífica de selva virgen y playas negras, donde llegan las ballenas jorobadas entre julio y octubre.",
     "Avistamiento de ballenas jorobadas|Termales de Jurubirá|Cascada del Amor|Surf en Playa Olímpica",
     "julio a octubre", "pacifico",
     [("El Cantil Ecolodge", "eco"), ("Morromico Ecolodge", "eco")]),
    ("Bahía Solano", "Chocó", "Pacífico", 360000, "tropical húmedo",
     "naturaleza|ballenas|pesca|playa",
     "Pueblo pacífico frente al Parque Nacional Utría, ideal para pesca deportiva, buceo y avistamiento de ballenas.",
     "Parque Nacional Utría|Pesca deportiva|Playa Huina|Buceo en el barco hundido Sebastián de Belalcázar",
     "julio a octubre", "pacifico",
     [("Playa de Oro Lodge", "eco"), ("Hotel Balboa Plaza Bahía Solano", "familiar")]),
    ("Juanchaco y Ladrilleros", "Valle del Cauca", "Pacífico", 230000, "tropical húmedo",
     "playa|ballenas|naturaleza|fiesta",
     "Playas del Pacífico vallecaucano cerca de Buenaventura, con acantilados, manglares y ballenas en temporada.",
     "Avistamiento de ballenas|Playa de Ladrilleros|La Barra|Esteros y manglares",
     "julio a octubre", "pacifico",
     [("Hotel Palma Real Ladrilleros", "familiar"), ("Cabañas La Barra Ladrilleros", "eco")]),
    ("Isla Gorgona", "Cauca", "Pacífico", 520000, "tropical húmedo",
     "buceo|naturaleza|aventura",
     "Antigua isla prisión convertida en parque nacional, con buceo junto a tiburones, tortugas y ballenas.",
     "Buceo de clase mundial|Ruta de la antigua prisión|Avistamiento de ballenas|Senderos de selva",
     "julio a octubre", "pacifico",
     [("Cabañas Parque Nacional Gorgona", "eco")]),
    ("Tumaco", "Nariño", "Pacífico", 190000, "cálido",
     "playa|gastronomía|cultura",
     "La perla del Pacífico, con playas del Morro, cultura afro y una de las cocinas de mar más ricas de Colombia.",
     "Playa El Morro|Arco del Morro|Gastronomía de mariscos|Marimba de chonta",
     "diciembre a abril", "pacifico",
     [("Hotel Los Corales Tumaco", "familiar"), ("Hotel Villa del Mar Tumaco", "familiar")]),
    ("Guapi", "Cauca", "Pacífico", 210000, "tropical húmedo",
     "cultura|naturaleza|música",
     "Pueblo del Pacífico caucano cuna de la marimba y los cantos tradicionales, base para visitar Gorgona.",
     "Música de marimba|Manglares en lancha|Artesanías de fibras|Ruta hacia Gorgona",
     "julio a octubre", "pacifico",
     [("Hotel Río Guapi", "familiar")]),
    # ---------------- Orinoquía / Llanos ----------------
    ("Villavicencio", "Meta", "Orinoquía", 190000, "cálido",
     "gastronomía|llanos|cultura|naturaleza",
     "Puerta del llano, con la carne a la llanera, el joropo y parques temáticos a pocas horas de Bogotá.",
     "Parque Los Fundadores|Bioparque Los Ocarros|Carne a la llanera|Ruta del Piedemonte",
     "todo el año", "llanos",
     [("Hotel Del Llano", "familiar"), ("Hotel Campestre Mi Llanura", "finca")]),
    ("Caño Cristales (La Macarena)", "Meta", "Orinoquía", 450000, "cálido",
     "naturaleza|aventura|senderismo",
     "El río de los cinco colores, con plantas acuáticas rojas, amarillas y verdes en la Serranía de La Macarena.",
     "Caño Cristales|Raudal de Angosturas|Cristalitos|Avistamiento de aves",
     "junio a noviembre", "llanos",
     [("Hotel La Macarena Caño Cristales", "eco"), ("Hotel Punto Verde La Macarena", "familiar")]),
    ("Puerto López", "Meta", "Orinoquía", 170000, "cálido",
     "llanos|naturaleza|descanso",
     "Municipio llanero con el Obelisco que marca el centro geográfico de Colombia y paisajes de sabana infinita.",
     "Obelisco Ombligo de Colombia|Río Meta|Hatos llaneros|Atardecer en la sabana",
     "diciembre a marzo", "llanos",
     [("Hotel Mirador Puerto López", "familiar")]),
    ("Hato La Aurora (Paz de Ariporo)", "Casanare", "Orinoquía", 260000, "cálido",
     "naturaleza|avistamiento|llanos|aventura",
     "Reserva natural en los llanos del Casanare, el Serengueti colombiano, con chigüiros, venados y anacondas.",
     "Safari llanero|Avistamiento de chigüiros y babillas|Cabalgata con vaqueros|Ordeño tradicional",
     "diciembre a abril", "llanos",
     [("Hato La Aurora Ecolodge", "eco")]),
    ("San José del Guaviare", "Guaviare", "Amazonía", 230000, "cálido",
     "naturaleza|arte rupestre|aventura",
     "Transición entre llanos y selva, con pinturas rupestres milenarias, la Puerta de Orión y la Laguna Damas del Nare.",
     "Pinturas rupestres de Cerro Azul|Puerta de Orión|Delfines rosados en Damas del Nare|Pozos naturales",
     "diciembre a marzo", "selva",
     [("Hotel Aves de Paraíso Guaviare", "eco")]),
    ("Parque Nacional El Tuparro", "Vichada", "Orinoquía", 380000, "cálido",
     "naturaleza|aventura|ríos",
     "Remoto parque de sabanas y raudales en el río Orinoco, con playas de río y atardeceres sobre la frontera venezolana.",
     "Raudal de Maipures|Playas del Orinoco|Pesca deportiva|Avistamiento de toninas",
     "diciembre a abril", "llanos",
     [("Ecolodge Puerto Carreño", "eco")]),
    # ---------------- Amazonía ----------------
    ("Leticia", "Amazonas", "Amazonía", 320000, "tropical húmedo",
     "naturaleza|selva|aventura|cultura",
     "Puerta de la selva amazónica en la triple frontera con Brasil y Perú, con delfines rosados y comunidades ticuna.",
     "Navegar el río Amazonas|Isla de los Micos|Delfines rosados|Comunidades ticuna|Parque Santander al atardecer",
     "julio a noviembre", "selva",
     [("Decameron Decalodge Ticuna", "resort"), ("Hotel Waira Selva", "boutique"), ("Omshanty Jungle Lodge", "eco")]),
    ("Puerto Nariño", "Amazonas", "Amazonía", 300000, "tropical húmedo",
     "naturaleza|delfines|descanso|selva",
     "Pueblo ecológico sin carros a orillas del Amazonas, rodeado de lagos de Tarapoto con delfines rosados.",
     "Lagos de Tarapoto|Fundación Natutama|Mirador del pueblo|Caminatas por la selva",
     "julio a noviembre", "selva",
     [("Hotel Casa Selva", "eco"), ("Hospedaje Las Margaritas", "hostal")]),
    ("Mocoa", "Putumayo", "Amazonía", 170000, "tropical húmedo",
     "naturaleza|cascadas|aventura",
     "Ciudad amazónica rodeada de cascadas, famosa por la caminata al Fin del Mundo y el Ojo de Dios.",
     "Cascada Fin del Mundo|Ojo de Dios|Cascada de los Indios|Bosques de piedemonte",
     "diciembre a marzo", "cascada",
     [("Hotel Mocoa Plaza", "familiar"), ("Dantayaco Eco Lodge", "eco")]),
    ("Florencia", "Caquetá", "Amazonía", 160000, "tropical húmedo",
     "naturaleza|aventura|ríos",
     "Puerta de oro de la Amazonía colombiana, con ríos, cascadas y la Serranía de Chiribiquete en el horizonte.",
     "Río Hacha|Cascadas de la Avispa|Sobrevuelo a Chiribiquete|Avistamiento de aves",
     "diciembre a marzo", "selva",
     [("Hotel Caquetá Real", "familiar")]),
]

# ---------------------------------------------------------------------------
# Plantillas de reseñas (positivas / negativas) por aspecto.
# Se usan para generar reseñas sintéticas coherentes con los puntajes.
# ---------------------------------------------------------------------------
# Destinos nuevos al final para no cambiar los id existentes.
DESTINOS = DESTINOS + NEW_DESTINOS

REVIEW_TEMPLATES: dict[str, dict[str, list[str]]] = {
    "ubicacion": {
        "pos": ["La ubicación es perfecta, cerca de todo.", "Excelente ubicación, se puede caminar a los mejores sitios.",
                "Queda muy bien ubicado, a pocos pasos de la plaza.", "La vista desde la habitación es espectacular."],
        "neg": ["La ubicación es un poco lejana y toca pagar taxi.", "Queda retirado del centro y el acceso es difícil.",
                "El sector es ruidoso en la noche.", "Difícil de encontrar, la vía está en mal estado."],
    },
    "servicio": {
        "pos": ["El personal es muy amable y atento.", "Atención de primera, nos hicieron sentir como en casa.",
                "El servicio fue excelente desde el check-in.", "Los anfitriones son súper queridos y serviciales."],
        "neg": ["La atención fue lenta y poco amable.", "El personal no resolvió nuestras quejas.",
                "Pésimo servicio en la recepción.", "Tuvimos que esperar mucho para el check-in."],
    },
    "limpieza": {
        "pos": ["Las habitaciones son muy limpias y cómodas.", "Todo impecable, la limpieza es de diez.",
                "Sábanas limpias y baño reluciente.", "Muy aseado, se nota el cuidado en cada detalle."],
        "neg": ["El baño estaba sucio y con humedad.", "Encontramos la habitación desordenada.",
                "Olor a humedad en el cuarto.", "La limpieza deja mucho que desear."],
    },
    "precio": {
        "pos": ["Excelente relación calidad-precio.", "Muy buen precio para lo que ofrece.",
                "Vale cada peso que pagamos.", "Económico y con todo lo necesario."],
        "neg": ["Demasiado caro para lo que ofrece.", "El precio no corresponde a la calidad.",
                "Nos cobraron extras que no esperábamos.", "Costoso y el desayuno no estaba incluido."],
    },
    "extra": {
        "pos": ["El desayuno típico es delicioso.", "La piscina es hermosa y bien cuidada.",
                "El wifi funciona muy bien.", "Ambiente tranquilo, ideal para descansar.",
                "Las zonas comunes son muy agradables.", "Nos encantó la terraza al atardecer."],
        "neg": ["El wifi no funciona casi nunca.", "El desayuno es muy básico.",
                "El aire acondicionado no servía.", "Mucho ruido de la calle, no pudimos dormir bien.",
                "La piscina estaba cerrada.", "Las camas son incómodas."],
    },
}

HOTEL_TYPES = {
    # tipo: (precio_base_cop, calidad_media, tags)
    "lujo": (850000, 9.0, "lujo|spa|piscina|restaurante gourmet"),
    "resort": (560000, 8.4, "todo incluido|piscina|familia|playa"),
    "boutique": (380000, 8.7, "boutique|romántico|diseño|desayuno incluido"),
    "eco": (290000, 8.5, "eco-lodge|naturaleza|sostenible|desconexión"),
    "glamping": (320000, 8.3, "glamping|naturaleza|romántico|experiencia"),
    "finca": (240000, 8.0, "finca|piscina|familia|campestre"),
    "familiar": (190000, 7.8, "familiar|económico|céntrico|desayuno incluido"),
    "hostal": (85000, 7.6, "hostal|mochilero|económico|social"),
}


def _clip_score(value: float) -> float:
    """Limita un puntaje al rango [5.0, 9.9] con un decimal."""
    return round(float(np.clip(value, 5.0, 9.9)), 1)


def _round_price(value: float) -> int:
    """Redondea precios COP al múltiplo de 5.000 más cercano."""
    return int(round(value / 5000.0) * 5000)


def generate_reviews(rng: random.Random, scores: dict[str, float], n_reviews: int) -> str:
    """Genera reseñas cuya polaridad depende de los puntajes por aspecto.

    Para cada frase se elige un aspecto y se decide si es positiva con
    probabilidad proporcional al puntaje del aspecto (p = (score-5)/5).
    """
    aspect_map = {"ubicacion": "puntaje_ubicacion", "servicio": "puntaje_servicio",
                  "limpieza": "puntaje_limpieza", "precio": "puntaje_calidad_precio"}
    reviews = []
    for _ in range(n_reviews):
        sentences = []
        for aspect in rng.sample(list(REVIEW_TEMPLATES.keys()), k=2):
            score = scores.get(aspect_map.get(aspect, ""), np.mean(list(scores.values())))
            p_positive = float(np.clip((score - 5.0) / 4.6, 0.05, 0.97))
            polarity = "pos" if rng.random() < p_positive else "neg"
            sentences.append(rng.choice(REVIEW_TEMPLATES[aspect][polarity]))
        reviews.append(" ".join(sentences))
    return " || ".join(reviews)


def build_destinos() -> pd.DataFrame:
    """Construye el DataFrame de destinos con imagen asignada por región/pool."""
    rng = random.Random(RANDOM_SEED)
    rows = []
    for idx, item in enumerate(DESTINOS, start=1):
        (nombre, departamento, region, costo, clima, tags, descripcion,
         actividades, temporada, pool, _hoteles) = item
        photo_id = rng.choice(IMAGE_POOLS[pool])
        actividades = "|".join(dict.fromkeys(actividades.split("|") + EXTRA_ACTIVIDADES.get(nombre, [])))
        rows.append({
            "id": idx, "nombre": nombre, "departamento": departamento, "region": region,
            "costo_diario_cop": int(costo), "clima": clima, "estilo_tags": tags,
            "descripcion": descripcion, "actividades": actividades,
            "mejor_temporada": temporada, "imagen_url": build_image_url(photo_id),
        })
    return pd.DataFrame(rows)


def _hotel_rows(item: tuple, hoteles: list[tuple[str, str]], first_id: int, rng: random.Random,
                np_rng: np.random.Generator) -> list[dict]:
    """Filas de hoteles de un destino con precios, puntajes y reseñas sintéticas."""
    nombre_destino, departamento, costo = item[0], item[1], item[3]
    estilo_destino = item[5].split("|")
    # Factor de precio por destino: los destinos caros encarecen hoteles.
    factor = float(np.clip(costo / 250000.0, 0.65, 1.6))
    rows = []
    for offset, (nombre_hotel, tipo) in enumerate(hoteles):
        base_price, quality, type_tags = HOTEL_TYPES[tipo]
        precio = _round_price(base_price * factor * np_rng.uniform(0.82, 1.22))
        quality_noise = np_rng.normal(0, 0.55)
        scores = {
            "puntaje_servicio": _clip_score(quality + quality_noise + np_rng.normal(0, 0.45)),
            "puntaje_ubicacion": _clip_score(quality + np_rng.normal(0.1, 0.7)),
            "puntaje_limpieza": _clip_score(quality + quality_noise + np_rng.normal(0, 0.4)),
            # Calidad-precio penaliza levemente los hoteles más caros del segmento.
            "puntaje_calidad_precio": _clip_score(
                quality + 0.6 - (precio / (base_price * factor) - 1.0) * 2.0 + np_rng.normal(0, 0.5)
            ),
        }
        pool = "hotel_eco" if tipo in {"eco", "glamping", "finca"} else (
            "hotel_boutique" if tipo in {"boutique", "lujo", "resort"} else "hotel_room")
        tags = "|".join(dict.fromkeys(type_tags.split("|") + estilo_destino[:2]))
        rows.append({
            "id": first_id + offset, "nombre": nombre_hotel, "destino": nombre_destino,
            "departamento": departamento, "precio_noche_cop": precio, **scores,
            "resenas_texto": generate_reviews(rng, scores, n_reviews=rng.randint(4, 6)),
            "tags": tags, "imagen_url": build_image_url(rng.choice(IMAGE_POOLS[pool])),
        })
    return rows


def build_hoteles() -> pd.DataFrame:
    """Construye el DataFrame de hoteles con precios, puntajes y reseñas sintéticas."""
    rng = random.Random(RANDOM_SEED + 1)
    np_rng = np.random.default_rng(RANDOM_SEED)
    rows = []
    hotel_id = 1
    for item in DESTINOS:
        rows.extend(_hotel_rows(item, item[10], hotel_id, rng, np_rng))
        hotel_id += len(item[10])
    # Hoteles adicionales de destinos existentes: al final para conservar los id anteriores.
    by_name = {item[0]: item for item in DESTINOS}
    for nombre_destino, hoteles in EXTRA_HOTELES.items():
        item = by_name[nombre_destino]
        rows.extend(_hotel_rows(item, hoteles, hotel_id, rng, np_rng))
        hotel_id += len(hoteles)
    return pd.DataFrame(rows)


def main() -> None:
    """Genera y guarda los CSV de destinos y hoteles en ``data/processed/``."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    destinos = build_destinos()
    hoteles = build_hoteles()
    assert destinos["nombre"].is_unique, "Hay destinos duplicados"
    assert not destinos.isnull().any().any() and not hoteles.isnull().any().any()
    destinos.to_csv(PROCESSED_DIR / "destinos_colombia.csv", index=False, encoding="utf-8")
    hoteles.to_csv(PROCESSED_DIR / "hoteles_colombia.csv", index=False, encoding="utf-8")
    print(f"destinos_colombia.csv: {len(destinos)} destinos, {destinos['departamento'].nunique()} departamentos")
    print(f"hoteles_colombia.csv: {len(hoteles)} hoteles")


if __name__ == "__main__":
    main()
