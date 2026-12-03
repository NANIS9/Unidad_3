# ANA — Cuaderno de despacho

Versión Tkinter de recorrido guiado, con hoja central, pasos de actividad y paleta cálida crema/coral. Incluye la generación, clasificación Random Forest, clustering, CNN/MNIST, auditoría y una ficha de predicción individual.

```powershell
cd Ana
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

El botón “Iniciar” ejecuta el pipeline en segundo plano. Para una primera prueba rápida, selecciona 10,000 registros y desactiva CNN; los datos y los modelos quedan aislados en esta carpeta.
