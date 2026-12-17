import re
from streamlit.testing.v1 import AppTest

def click(at, n):
    next(b for b in at.button if b.key == f"d{n}").click().run()
    assert not at.exception, at.exception

def page(at):
    return "\n".join(m.value for m in at.markdown)

def pts(at):
    return int(re.search(r'line-height:1">(-?\d+)</span>', page(at)).group(1))

def coal(at):
    return int(re.search(r'class="coal"></span> × (\d+)', page(at)).group(1))

def letters(at):
    return re.findall(r'class="bb on">([A-Z])<', page(at))

def test_flow():
    at = AppTest.from_file("app.py", default_timeout=20).run()
    assert not at.exception, at.exception
    at.text_input[0].set_value("Na Fèidh <b>")
    at.button[0].click().run()            # Tòisich
    assert not at.exception, at.exception
    assert "<b>" not in page(at).split("AN SGIOBA AGAD")[1][:120]      # name is escaped
    click(at, 12); assert letters(at) == ["S"] and pts(at) == 10
    click(at, 12); assert pts(at) == 10                               # no double points
    click(at, 8);  assert coal(at) == 1 and pts(at) == 8              # coal + freeze
    doors = [b for b in at.button if (b.key or "").startswith("d")]
    assert len(doors) == 24 and all(b.disabled for b in doors)
    assert "Gual!" in page(at)

def test_finish_board_teacher():
    # second team, no coal, finishes first
    at = AppTest.from_file("app.py", default_timeout=20).run()
    at.text_input[0].set_value("Na Rionnagan"); at.button[0].click().run()
    for n in (13, 10, 7, 4, 11): click(at, n)
    assert at.text_input[0].disabled                                  # word locked until six letters
    click(at, 12); assert letters(at) == list("STAMPA") and pts(at) == 60     # station order
    at.text_input[0].set_value("pamsta"); at.button[-1].click().run()
    assert "Nollaig Chridheil" not in page(at)
    at.text_input[0].set_value(" Stampa "); at.button[-1].click().run()
    assert not at.exception, at.exception
    assert "Nollaig Chridheil" in page(at) and pts(at) == 70

    b = AppTest.from_file("app.py", default_timeout=20); b.query_params["view"] = "board"; b.run()
    assert not b.exception, b.exception
    html = page(b)
    assert html.index("Na Rionnagan") < html.index("Na Fèidh")       # leader first
    board = html.split('<ol class="lb">')[1]
    assert not re.search(r'class="bb on">[A-Z]', board)               # no letters on the projector
    assert "Lorg Na Rionnagan am baga-puist" in html

    te = AppTest.from_file("app.py", default_timeout=20); te.query_params["view"] = "tidsear"; te.run()
    assert "STAMPA" not in page(te)                                   # hidden without the PIN
    te.text_input[0].set_value("2512").run()
    assert not te.exception, te.exception
    assert "STAMPA" in page(te)
    next(x for x in te.button if x.key == "bonus+Na Rionnagan").click().run()   # Dùbhlan +5
    assert not te.exception, te.exception
    assert "Na Rionnagan** · 75 points" in page(te) and "Dùbhlan 1" in page(te)
    next(x for x in te.button if x.label.startswith("Reset scores")).click().run()
    b.run(); assert "Lorg Na Rionnagan" not in page(b) and "Na Rionnagan" in page(b)
