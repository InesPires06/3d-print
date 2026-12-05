import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ParsedInvoiceLine:
    description: str
    item_type: str = "spool"
    weight_grams: Optional[float] = None
    quantity: int = 1
    line_total: float = 0.0
    brand: str = "Generic"
    material: str = "PLA"
    color: str = "Black"


MATERIALS = ["PLA+", "PLA PRO", "PLA MATTE", "PLA BASIC", "PETG", "ABS", "ASA", "TPU", "PLA"]
COLORS = [
    "BLACK", "WHITE", "RED", "BLUE", "GREEN", "YELLOW", "ORANGE",
    "GREY", "GRAY", "PURPLE", "PINK", "BROWN", "GOLD", "SILVER",
    "PRETO", "BRANCO", "VERMELHO", "AZUL", "VERDE", "AMARELO",
    "LARANJA", "CINZENTO", "CINZA", "ROXO", "ROSA", "CASTANHO",
    "DOURADO", "PRATEADO",
]
CONSUMABLE_KEYWORDS = ["SWITCH", "MAGNET", "KEYRING", "BEARING", "SCREW", "BOX", "PACK"]


def _extract_weight_grams(text: str) -> Optional[float]:
    upper = text.upper()
    kg_match = re.search(r"(\d+(?:[.,]\d+)?)\s*KG\b", upper)
    if kg_match:
        return round(float(kg_match.group(1).replace(",", ".")) * 1000.0, 2)

    g_match = re.search(r"(\d+(?:[.,]\d+)?)\s*G\b", upper)
    if g_match:
        return round(float(g_match.group(1).replace(",", ".")), 2)

    return None


def _extract_price(text: str) -> float:
    # Procura valores monetários como 15.90€, € 15,90 ou 15.90 no fim/linha
    matches = re.findall(r"(?:€\s*)?(\d+[.,]\d{2})\s*€?", text)
    if not matches:
        return 0.0
    return round(float(matches[-1].replace(",", ".")), 2)


def _extract_quantity(text: str) -> int:
    # Ex: "2x" ou "x2" ou "Qty: 2"
    x_match = re.search(r"\b(\d+)\s*[xX]\b|\b[xX]\s*(\d+)\b", text)
    if x_match:
        qty_str = x_match.group(1) or x_match.group(2)
        return max(1, int(qty_str))
    return 1


def _detect_item_type(text: str, weight_grams: Optional[float]) -> str:
    upper = text.upper()
    if any(kw in upper for kw in CONSUMABLE_KEYWORDS):
        return "consumable"
    if weight_grams is not None or "SPOOL" in upper or "FILAMENT" in upper or "BOBINE" in upper:
        return "spool"
    return "other"


def _detect_material(text: str) -> str:
    upper = text.upper()
    for mat in MATERIALS:
        if re.search(r"\b" + re.escape(mat) + r"\b", upper):
            return mat.title() if mat.isupper() else mat
    return "PLA"


def _detect_color(text: str) -> str:
    upper = text.upper()
    for col in COLORS:
        if re.search(r"\b" + re.escape(col) + r"\b", upper):
            if col == "GRAY":
                return "Grey"
            if col == "CINZA":
                return "Cinzento"
            return col.capitalize()
    return "Other"


def parse_invoice_lines(raw_text: str) -> list[ParsedInvoiceLine]:
    """
    Faz parsing linha a linha de um texto de fatura simples.
    Ignora linhas vazias ou de cabeçalho/totais genéricos sem valor.
    """
    lines: list[ParsedInvoiceLine] = []

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        lower = line.lower()
        if lower.startswith(("total", "subtotal", "iva", "vat", "supplier", "fornecedor", "invoice", "fatura")):
            if not re.search(r"\d+[.,]\d{2}", line):
                continue

        weight_grams = _extract_weight_grams(line)
        line_total = _extract_price(line)
        quantity = _extract_quantity(line)
        item_type = _detect_item_type(line, weight_grams)
        material = _detect_material(line)
        color = _detect_color(line)

        # Primeira palavra costuma ser a marca quando a linha começa por algo alfabético
        first_token = re.split(r"[\s\-–]+", line)[0]
        brand = first_token.capitalize() if re.match(r"^[A-Za-zÀ-ÿ0-9+_-]{2,}$", first_token) else "Generic"

        lines.append(
            ParsedInvoiceLine(
                description=line,
                item_type=item_type,
                weight_grams=weight_grams,
                quantity=quantity,
                line_total=line_total,
                brand=brand,
                material=material,
                color=color,
            )
        )

    return lines