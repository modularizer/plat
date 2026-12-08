import plat


def test_every_advertised_name_imports():
    for name in plat.__all__:
        assert getattr(plat, name) is not None, name
