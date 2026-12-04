import sys
import traceback

try:
    import tkinter as tk
except ImportError:
    print("Falta tkinter. En Linux: sudo apt install python3-tk")
    sys.exit(1)

from simulador import Simulador


def main():
    try:
        raiz = tk.Tk()
        Simulador(raiz)
        raiz.mainloop()
    except Exception:
        traceback.print_exc()
        input("\nOcurrió un error (arriba). Presiona Enter para salir...")


if __name__ == "__main__":
    main()
