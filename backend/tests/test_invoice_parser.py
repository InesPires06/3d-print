from app.services.invoice_parser import parse_invoice_lines


def test_parse_spool_and_consumable_lines():
    sample_text = """
    Bambu PLA Matte Black 1kg 15.90€
    2x Mechanical Switch Clicky 4.50€
    """
    parsed = parse_invoice_lines(sample_text)
    assert len(parsed) == 2

    spool = parsed[0]
    assert spool.item_type == "spool"
    assert spool.weight_grams == 1000.0
    assert spool.color == "Black"
    assert spool.line_total == 15.90

    consumable = parsed[1]
    assert consumable.item_type == "consumable"
    assert consumable.quantity == 2
    assert consumable.line_total == 4.50