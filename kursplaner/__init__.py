"""Kursplaner-Paket.

bw-gui ist per ``-e ../bw-gui`` (``requirements.txt``) als bearbeitbares Paket aus dem
Nachbar-Checkout installiert; GUI, Infrastruktur (``bw_gui.files``, Prinzip F), CLI und
``tools/`` importieren ``bw_gui`` ganz normal. Der Kern (``kursplaner/core``) importiert
``bw_gui`` nie. Einen Pfad-Bootstrap (früher ``bw_libs``) gibt es nicht mehr.
"""
