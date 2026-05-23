# Proyecto Final Soft3 - Catalogo Financiero de Electrodomesticos

Universidad Industrial de Santander (UIS)

Autores: Daniel Ayala, Santiago Caicedo y el equipo del proyecto.

## Descripcion
Backend REST con FastAPI para gestionar un catalogo financiero de neveras y electrodomesticos, incluyendo planes de credito y pagos de contado. Incluye un script de carga de datos, contenedorizacion y manifiestos para despliegue en Docker Compose y Kubernetes.

## Requisitos
- Python 3.11+
- Docker y Docker Compose (para ejecucion local)
- Kubernetes (para despliegue por fases)

## Estructura
- main.py: API FastAPI, modelos y endpoints.
- seed.py: inyeccion de datos (10,000+ registros).
- requirements.txt: dependencias Python.
- Dockerfile: imagen del API.
- docker-compose.yml: API + PostgreSQL en una sola maquina.
- k8s/: manifiestos para Kubernetes.
- notebooks/reporte.ipynb: plantilla de reporte con analisis de JMeter.

## Ejecucion local (Docker Compose)
1) Construir y levantar servicios:
   - docker compose up --build
2) (Opcional) Sembrar datos desde el host:
   - python seed.py

Variables opcionales para la carga:
- SEED_COUNT: cantidad de registros (default 10000)
- SEED_TRUNCATE: true para limpiar antes de cargar

## Endpoints principales
- GET /health
- POST /appliances
- GET /appliances
- GET /appliances/{id}
- PUT /appliances/{id}
- DELETE /appliances/{id}
- POST /appliances/{id}/plans
- GET /appliances/{id}/plans
- GET /plans/{id}
- PUT /plans/{id}
- DELETE /plans/{id}

## Kubernetes (Fases 2, 3, 4)
1) Construir la imagen y publicarla en tu registry o cargarla en tu cluster.
2) Ajustar el nombre de la imagen en k8s/deployment.yaml (appliances-api:latest).
3) Aplicar manifiestos:
   - kubectl apply -f k8s/

Escalamiento:
- Cambia replicas en el Deployment de appliances-api a 1, 2 o 3 segun la fase.

## JMeter
El notebook incluye celdas para cargar CSV de resultados y graficar latencia y throughput. Usa un Thread Group con carga constante y exporta los resultados por escenario (replicas/nodos).

## Notas
- La base de datos se configura con variables de entorno en Docker Compose y ConfigMap en Kubernetes.
- El endpoint /health sirve para liveness/readiness.
