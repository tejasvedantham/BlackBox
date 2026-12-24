from blackbox.local import Local, parse
from blackbox.inference import infer
from blackbox.protocol import Run


def observation(n, s, d, t):
    return dict(
        id=str(n),
        inputs=dict(tier="Gold"),
        after=dict(subtotal=s, discount=d, tax=t, total=s - d + t),
    )


def test_fit(tmp_path):
    run = Run("C", root=tmp_path)
    model = Local(run)
    model.rows = [observation(0, 48000, 4800, 3564), observation(1, 120000, 15240, 8643)]
    spec = infer(run, model.rows, model, 0)
    assert spec.questions and model.cutoff == 50000
    model.rows.append(observation(2, 50001, 5000, 3713))
    spec = infer(run, model.rows, model, 1)
    assert spec.questions and model.cutoff == 100000
    model.rows.append(observation(3, 100000, 10000, 7425))
    spec = infer(run, model.rows, model, 2)
    assert not spec.questions and not model.inclusive
    assert "100000" in model.bundle().service


def test_ocr_money():
    items = [
        dict(x=0.3, y=0.15, text="New order"),
        dict(x=0.4, y=0.33, text="Oak · Gold"),
        dict(x=0.72, y=0.31, text="Subtotal"),
        dict(x=0.9, y=0.31, text="$1,200.54"),
    ]
    event = parse(items, 1000, 3000)
    assert (
        event.screen == "New order"
        and event.inputs["tier"] == "Gold"
        and event.after["subtotal"] == 120054
    )
