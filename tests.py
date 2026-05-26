from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache, test_contrato_almacenamiento

def test_parte_1():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50
    print("Parte 1: Tests pasan (con código original)")

if __name__ == "__main__":
    try:
        test_parte_1()
    except AssertionError as e:
        print(f"Parte 1: Test falló: {e}")
    except Exception as e:
        print(f"Parte 1: Error: {e}")
