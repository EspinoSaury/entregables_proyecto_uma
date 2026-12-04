# Revalidar el detector con PyTorch (E051)
La revalidación principal se hizo con scikit-learn (10 semillas). Con un autoencoder de PyTorch (PyTorch 2.15, CPU) el AUC medio fue 0.943 contra 0.947 con scikit-learn (`resultados_detector_torch.json`).

Para repetirla:
1. Abrir PowerShell en esta carpeta (`05_Ciberseguridad\validacion_detector_E051`).
2. `python validar_detector.py --base "RUTA\base_sintetica_infonavit_cdmx_2017_2025_v5.csv" --backend torch`
   (10 semillas; por defecto el archivo de la base está en `08_Modelo_oficial_y_datos\datos_v5_s42\`). Con `--semillas 3` se hace una prueba rápida.
3. Se crea `resultados_detector_torch.json`; el de scikit-learn es `resultados_detector_sklearn.json` (con `--backend sklearn`). Se comparan el AUC y la detección contra los de scikit-learn (AUC 0.947, IC 0.941–0.954).
