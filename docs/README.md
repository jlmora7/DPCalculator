# Versión web (PWA)

Carpeta `docs/`: la misma calculadora como página web estática que se puede instalar en el celular ("Agregar a pantalla de inicio") y funciona sin conexión. Todo el cálculo ocurre en el dispositivo: no hay servidor, no se guardan ni se envían datos de pacientes.

## Probar en tu computadora

```bash
cd docs
python3 -m http.server 8000
# abre http://localhost:8000
```

## Pruebas automáticas

```bash
cd docs
npm install jsdom --no-save
npm test
```

## Camino a iPhone y Android

Estos mismos archivos se pueden empaquetar con Capacitor (Ionic) para publicar en App Store y Google Play sin reescribir la app. `calc.js` no depende de la página, así que se puede reutilizar tal cual.

Fuentes de cada fórmula: `FUENTES.md`.
