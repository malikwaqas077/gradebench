FROM node:22-slim AS ui
WORKDIR /ui
COPY ui/package.json ui/package-lock.json ./
RUN npm ci
COPY ui/ ./
RUN npm run build

FROM python:3.11-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends libglib2.0-0 fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 # rapidocr pulls in the GUI build of OpenCV; keep only the headless one
 && pip uninstall -y opencv-python \
 && pip install --no-cache-dir --force-reinstall --no-deps opencv-python-headless
COPY gradebench ./gradebench
COPY results ./results
COPY --from=ui /ui/dist ./ui/dist
ENV GRADEBENCH_ROOT_PATH=/gradebench
EXPOSE 8511
CMD ["uvicorn", "gradebench.studio:app", "--host", "0.0.0.0", "--port", "8511"]
