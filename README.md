# Proyecto Final Soft3 - Catalogo Financiero de Electrodomesticos

Universidad Industrial de Santander (UIS)

Autores: Daniel Ayala, Santiago Caicedo y el equipo del proyecto.

**Link del video:** [https://youtu.be/o_nei3et7ws](https://youtu.be/o_nei3et7ws)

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
- notebooks/reporte_comparativo.ipynb: notebook final con el analisis por fases, tablas y graficas.
- docs/manual_ejecucion.tex: manual instructivo con el flujo completo de ejecucion.
- contexto_proyecto.md: enunciado y requisitos del proyecto usados como referencia.

## Entregables y alcance en GitHub
El repositorio publica los archivos necesarios para reproducir el proyecto y entender el proceso de evaluacion:
- El codigo fuente del API y la base de datos.
- Los manifiestos de Docker Compose y Kubernetes.
- El notebook de analisis con la metodologia, metricas, graficas, conclusiones y recomendaciones.
- El manual en LaTeX con instrucciones paso a paso para ejecutar el proyecto.
- El documento de contexto del proyecto como referencia de los requisitos.

Las acciones ejecutadas directamente sobre la VM o el clúster, como `kubectl label`, `kubectl scale` o `kubectl patch`, se describen en el notebook y en el manual para que el proceso sea reproducible, pero su estado puntual no se versiona porque depende del entorno en ejecucion.

## Link video del funcionamiento del proyecto
https://drive.google.com/file/d/1C8fCWywRIW_WhEqsQhdjn9L9zSbapYP6/view?usp=sharing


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
El notebook `notebooks/reporte_comparativo.ipynb` incluye celdas para cargar los CSV/JTL de resultados, agrupar por fase y replicas, y graficar latencia y throughput.

La evaluacion se organiza por fases de despliegue:
- Fase 1: un nodo fijo (`gp5`).
- Fase 2: dos nodos fijos (`gp5`, `gp7`).
- Fase 3: tres nodos fijos (`gp5`, `gp7`, `gp10`).

En cada fase se ejecutan 1, 2 y 3 replicas y luego se comparan los resultados entre fases para el mismo numero de replicas.

## Analisis y documentacion
- `notebooks/reporte_comparativo.ipynb`: contiene la metodologia, la descripcion de la aplicacion, la configuracion de despliegue, las metricas JMeter, las visualizaciones, el analisis comparativo, las conclusiones y las recomendaciones.
- `docs/manual_ejecucion.tex`: guia paso a paso para ejecutar el proyecto desde cero hasta el analisis final.
- `contexto_proyecto.md`: referencia del enunciado y los requisitos que guian la evaluacion.

## Notas
- La base de datos se configura con variables de entorno en Docker Compose y ConfigMap en Kubernetes.
- El endpoint /health sirve para liveness/readiness.
