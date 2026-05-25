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
1) Iniciar Docker Desktop y confirmar que este en estado "Running".
2) Construir y levantar servicios:
   - docker compose up --build
3) Validar salud del API:
   - curl http://localhost:8000/health
4) Ver endpoints en Swagger:
   - http://localhost:8000/docs
5) (Opcional) Sembrar datos desde el contenedor del API:
   - docker compose exec api python seed.py
6) Verificar datos en la base:
   - docker exec -it appliances-db psql -U postgres -d appliances -c "\\dt"
   - docker exec -it appliances-db psql -U postgres -d appliances -c "select count(*) from appliances;"
7) Detener servicios:
   - docker compose down

Variables opcionales para la carga:
- SEED_COUNT: cantidad de registros (default 10000)
- SEED_TRUNCATE: true para limpiar antes de cargar

Solucion de problemas de descarga de imagenes:
- Si falla un pull con "EOF", suele ser red o proxy. Reinicia Docker Desktop y reintenta.
- Prueba el pull directo: docker pull postgres:15-alpine
- Si estas en red universitaria o con VPN, configura el proxy en Docker Desktop.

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
1) Habilitar addons en MicroK8s (si aplica):
   - microk8s enable hostpath-storage dns
2) Construir y publicar la imagen en Docker Hub:
   - docker login
   - docker build -t daniel21221/finalprojectsoft3:v1 .
   - docker push daniel21221/finalprojectsoft3:v1
3) Aplicar manifiestos:
   - kubectl apply -f k8s/postgres-pvc.yaml
   - kubectl apply -f k8s/configmap.yaml
   - kubectl apply -f k8s/deployment.yaml
   - kubectl apply -f k8s/service.yaml
4) Sembrar datos (10k):
   - kubectl apply -f k8s/seed-job.yaml
   - kubectl wait --for=condition=complete job/appliances-seed --timeout=600s
5) Acceso al API (NodePort):
   - http://<IP_DEL_NODO>:30080/health

Escalamiento:
- Cambia replicas en el Deployment de appliances-api a 1, 2 o 3 segun la fase.

## JMeter
El notebook incluye celdas para cargar CSV de resultados y graficar latencia y throughput. Usa un Thread Group con carga constante y exporta los resultados por escenario (replicas/nodos).

## Notas
- La base de datos se configura con variables de entorno en Docker Compose y ConfigMap en Kubernetes.
- El endpoint /health sirve para liveness/readiness.
