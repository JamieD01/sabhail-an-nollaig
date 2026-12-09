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
    click(at, 19); assert letters(at) == ["B"] and pts(at) == 10
    click(at, 19); assert pts(at) == 10                               # no double points
    click(at, 7);  assert coal(at) == 1 and pts(at) == 8              # coal + freeze
    doors = [b for b in at.button if (b.key or "").startswith("d")]
    assert len(doors) == 24 and all(b.disabled for b in doors)
    assert "Gual!" in page(at)

def test_finish_board_teacher():
    # second team, no coal, finishes first
    at = AppTest.from_file("app.py", default_timeout=20).run()
    at.text_input[0].set_value("Na Rionnagan"); at.button[0].click().run()
    for n in (22, 10, 5, 21, 19): click(at, n)
    assert at.text_input[0].disabled                                  # word locked until six letters
    click(at, 15); assert sorted(letters(at)) == sorted("CRAOBH") and pts(at) == 60
    at.text_input[0].set_value("bahcor"); at.button[-1].click().run()
    assert "Nollaig Chridheil" not in page(at)
    at.text_input[0].set_value(" Craobh "); at.button[-1].click().run()
    assert not at.exception, at.exception
    assert "Nollaig Chridheil" in page(at) and pts(at) == 70

    b = AppTest.from_file("app.py", default_timeout=20); b.query_params["view"] = "board"; b.run()
    assert not b.exception, b.exception
    html = page(b)
    assert html.index("Na Rionnagan") < html.index("Na Fèidh")       # leader first
    board = html.split('<ol class="lb">')[1]
    assert not re.search(r'class="bb on">[A-Z]', board)               # no letters on the projector
    assert "Shàbhail Na Rionnagan an Nollaig" in html

    te = AppTest.from_file("app.py", default_timeout=20); te.query_params["view"] = "tidsear"; te.run()
    assert "CRAOBH" not in page(te)                                   # hidden without the PIN
    te.text_input[0].set_value("2512").run()
    assert not te.exception, te.exception
    assert "CRAOBH" in page(te)
    te.button[0].click().run()                                        # reset scores
    b.run(); assert "Shàbhail" not in page(b) and "Na Rionnagan" in page(b)
