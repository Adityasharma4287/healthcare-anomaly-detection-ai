<div align="center">
  <h1>🫀 MediSense AI: Healthcare Anomaly Detection</h1>
  <p><b>Real-time patient vital sign monitoring powered by Machine Learning (Autoencoders & Isolation Forest)</b></p>
  
  [![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
  [![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)](https://flask.palletsprojects.com/)
  [![Machine Learning](https://img.shields.io/badge/ML-Scikit--Learn_|_TensorFlow-orange.svg)]()
  [![License](https://img.shields.io/badge/License-MIT-purple.svg)]()
</div>

<br/>

MediSense AI is an enterprise-grade healthcare monitoring system designed to detect life-threatening anomalies in real-time. By continuously analyzing patient vital signs (Heart Rate, SpO2, Temperature, Blood Pressure) via an ensemble ML approach, it automatically flags critical deteriorations before they become emergencies.

## ✨ Features

- **Real-Time Anomaly Detection**: Employs an ensemble model combining **Autoencoder Neural Networks** and **Isolation Forests** to score patient risks continuously.
- **Premium Live Dashboard**: A modern, dark-themed operations center built with Vanilla JS, CSS, and Chart.js. Features live patient feeds, KPI updates, and ward-level summaries.
- **Role-Based Access Control**: Secure login portal with role support (`Admin`, `Doctor`, `Nurse`), session handling, and customizable views.
- **Resilient Fallback Mode**: Designed to run seamlessly in pure Python using mock data arrays if high-throughput infrastructure (PostgreSQL, Kafka) is absent.
- **RESTful API Architecture**: Powerful backend with over 15 endpoints built in Flask, exposing system metrics, model performance, notifications, and patient streams.

---

## 📸 Screenshots

*(Add your screenshots here!)*

- **Login Portal:** Modern UI with role-selector (Admin/Doctor/Nurse) and password masking.
- **Live Dashboard:** Real-time severity charts, sparklines for system-wide vital averages, and active patient grid.
- **Ward Analytics:** Breakdowns of patient risk levels scattered across different hospital wards.

---

## 🛠️ Architecture

```text
    [ Patient Devices / Simulators ]
               │
               ▼
        (Stream Processing) ── Kafka / Mock Generator
               │
         ┌─────┴─────┐
         ▼           ▼
   Autoencoder   Isolation Forest
         │           │
         └─────┬─────┘
               ▼
    [ Ensemble Risk Scoring ] (LOW / MEDIUM / HIGH)
               │
        [ Flask API Backend ]
               │
    [ Web Dashboard (JS/Chart.js) ]
```

---

## 🚀 Quick Start (Zero-Config Mode)

The system is built to run immediately using a simulated data engine. You don't need a heavy database or stream broker to test it!

### 1. Requirements

Ensure you have **Python 3.9+** installed. Let's use the core requirements file avoiding heavy libraries like TensorFlow/Kafka simply to render the UI.

```bash
git clone https://github.com/your-username/healthcare-anomaly-detection.git
cd healthcare-anomaly-detection

python -m venv venv
# On Windows use: venv\Scripts\activate
# On Mac/Linux use: source venv/bin/activate
```

### 2. Install Dependencies

You've got two options.
- **Minimal** (Flask & Dashboard only, mock ML and DB):
  ```bash
  pip install -r requirements_run.txt
  ```
- **Enterprise** (Scikit, TF, Kafka, Postgres hooks):
  ```bash
  pip install -r requirements.txt
  ```

### 3. Configure the App

Copy the sample environment file and run:
*(It creates a local backend configuration)*
```bash
cp .env.example .env
```

### 4. Run the Engine

Launch the API. The script will complain that PostgreSQL/Kafka is missing and gracefully fall back to the live mock generation mode:

```bash
python run.py api
```

Visit the dashboard in your browser:
➡️ **http://localhost:5000** ⬅️

**Demo Login:**
- Username: `admin`
- Password: `admin123`

---

## 🧪 Core Endpoints Included

The Flask backend is massive. Some key features exposed at `/api/*`:
- `/api/stats`: High-level metrics (Active patients, Anomaly counts).
- `/api/vitals/stream`: Real-time streaming vitals array.
- `/api/analytics/model-performance`: Accuracy matrices for the Autoencoders vs. Isolation Forests.
- `/api/analytics/ward-summary`: Severity breakdowns segmented by ward location.

---

## 👨‍💻 Contributing

Have an idea to improve the anomaly detection or the web UI?  
Fork the repo, create a branch, and submit a PR! Let's build better healthcare technology open-source.

#### License
This project is shared under the **MIT License**.
