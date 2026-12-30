#!/bin/sh
# Lance l'API et l'interface dans le même conteneur.
python server.py &
exec python app.py
