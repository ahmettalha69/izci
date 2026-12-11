"""PyInstaller giriş noktası: Izci.exe"""
import multiprocessing

from izci.panel import main

if __name__ == "__main__":
    multiprocessing.freeze_support()  # paralel okuma tek exe içinde de çalışsın
    main()
