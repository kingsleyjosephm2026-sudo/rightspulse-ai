FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt requirements-analytics.txt ./
RUN pip install --no-cache-dir -r requirements-analytics.txt
COPY . .
RUN python data_pipeline/generate_data.py && python data_pipeline/run_pipeline.py && python models/train_all.py
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
