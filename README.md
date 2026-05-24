# Pro Attend AI

Face-recognition-based classroom attendance system built with Django, InsightFace, and RetinaFace. Designed for deployment with RTSP classroom cameras at NUST.

![Dashboard — Live detection view with student roster and unidentified faces](docs/screenshots/dashboard.png)

> **Research prototype** developed as part of coursework at NUST SINES.

---

## What It Does

Pro Attend AI automates classroom attendance by detecting and recognising student faces from RTSP camera feeds or uploaded images:

1. **Face detection** — RetinaFace locates all faces in a camera frame or uploaded image
2. **Embedding generation** — InsightFace (buffalo_l) produces 512-dimensional L2-normalised embeddings with test-time augmentation (original + horizontal flip)
3. **Identity matching** — cosine similarity against enrolled student embeddings (threshold configurable, default 0.4)
4. **Attendance marking** — matched students are automatically marked present; unmatched faces are shown for manual drag-and-drop assignment

![Detection running — Processing attendance with face and student counters](docs/screenshots/detection_running.png)

## System Architecture

![System Architecture — Client, Application, ML, and Data layers](docs/architecture.svg)

## Face Recognition Pipeline

![Pipeline — Detection and matching flow, plus enrollment pipeline](docs/pipeline.svg)

The system has two main flows:

**Detection & Matching (daily use):** Camera frame → RetinaFace detection → crop with 35% margin → InsightFace embedding (512-dim, TTA) → cosine similarity matching → mark present

**Enrollment Pipeline (setup):** Capture stream frames → extract all faces → generate embeddings → cluster by similarity (threshold 0.55) → teacher labels clusters → save aggregated L2-normalised embedding as `.npy`

## Use Cases

![Use Case Diagram — Instructor, Admin, Camera, and Student actors](docs/use_cases.svg)

## Data Model

![Entity Relationship Diagram — Core models and relationships](docs/er_diagram.svg)

### Key Models

| Model | Purpose |
|-------|---------|
| **Student** | Registration ID, batch, section, face embedding file path |
| **Teacher** | Linked to Django User, faculty status, profile |
| **Class** | Links course + batch(es) + instructor(s) + RTSP stream URL |
| **Enrollment** | Student ↔ Class mapping with type (regular/repeat/audit) |
| **AttendanceRecord** | Per-student, per-class, per-day with status (P/A/L/E) |
| **Identity** | Face cluster from pipeline — optionally linked to Student |
| **FaceSample** | Individual face crop belonging to an Identity |
| **ClassroomOverride** | Temporary room/camera reassignment |

## Features

- **Real-time RTSP detection** — connect classroom IP cameras, capture frames, detect and recognise faces
- **Image upload detection** — upload a class photo for batch attendance marking
- **Identity pipeline** — extract → cluster → label → save aggregated embeddings
- **Drag-and-drop face assignment** — visual interface for assigning unidentified faces to students
- **Instructor dashboard** — class management, attendance history, section filtering
- **CSV export** — per-session and semester-summary attendance downloads
- **Multi-batch / multi-section** — classes spanning multiple cohorts and sections
- **Classroom override** — temporary room/camera reassignment with date tracking
- **Face quality scoring** — detection confidence × face size × Laplacian sharpness
- **TTA embedding** — test-time augmentation (original + flip) with L2 normalisation

## Technical Details

| Component | Implementation |
|-----------|---------------|
| Backend | Django 5.2, Python 3.10+ |
| Face Detection | RetinaFace (MTCNN-based) |
| Face Recognition | InsightFace buffalo_l (512-dim, ONNX Runtime) |
| Similarity | Cosine similarity, scikit-learn |
| Frontend | Vanilla JS, CSS (dark theme dashboard) |
| Camera | RTSP via OpenCV (buffered-frame skipping, auto-reconnect) |
| Database | SQLite (dev) / PostgreSQL (production) |
| Embedding Storage | NumPy `.npy` files on filesystem |

## Setup

### Requirements

- Python 3.10+
- CUDA-capable GPU recommended (InsightFace runs on CPU but is slow)

### Installation

```bash
git clone https://github.com/DataHackerAsim/Pro-Attend-AI.git
cd Pro-Attend-AI

python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

pip install -r requirements.txt

cp .env.example .env
# Edit .env with your secret key and settings

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Configuration

Key settings in `My_Project/settings.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `ATTENDANCE_SIMILARITY_THRESHOLD` | 0.4 | Cosine similarity threshold for face matching |
| `ATTENDANCE_MODELS_DIR` | `Attendance/Models/` | Directory for student `.npy` embeddings |
| `DATA_UPLOAD_MAX_MEMORY_SIZE` | 60 MB | Max upload size for class photos |

### RTSP Camera Setup

Add the RTSP URL in Django admin for each class:

```
rtsp://username:password@camera_ip:port/stream
```

## Repository Structure

```
.
├── Attendance/
│   ├── models.py          # Student, Teacher, Class, Enrollment, Identity, etc.
│   ├── views.py           # Detection, recognition, attendance, dashboard
│   ├── pipeline.py        # Face extraction, clustering, retraining
│   ├── stream.py          # RTSP stream handling
│   ├── urls.py
│   ├── static/            # CSS, JS
│   ├── templates/         # Django HTML templates
│   ├── Models/            # Student .npy embeddings (gitignored)
│   └── migrations/
├── My_Project/            # Django project config
├── docs/
│   ├── screenshots/       # UI screenshots
│   ├── architecture.svg   # System architecture diagram
│   ├── pipeline.svg       # Recognition pipeline diagram
│   ├── use_cases.svg      # Use case diagram
│   └── er_diagram.svg     # Entity relationship diagram
├── .env.example           # Environment config template
├── manage.py
├── requirements.txt
└── LICENSE
```

## Evaluation

The system was evaluated over a 4-month semester deployment at NUST SINES using existing classroom CCTV infrastructure. Results were accepted for presentation at the 2026 International Conference on IT and Industrial Technologies (ICIT 2026).

**Test conditions:** 29 independent classroom frames, 42 enrolled students, ~35 present per session. Images captured from ceiling-mounted CCTV at 70×70 to 110×110 px face resolution — low to moderate quality with compression artefacts, variable lighting, and partial occlusion.

| Metric | Value |
|--------|-------|
| Accuracy | 83% |
| ROC-AUC | 0.89 |
| TPR (True Positive Rate) | 83% |
| FPR (False Positive Rate) | < 20% |
| Precision (weighted avg) | 0.83 |
| Recall (weighted avg) | 0.83 |
| F1-score (weighted avg) | 0.83 |
| Cosine similarity threshold | 0.45 (determined empirically via ROC analysis) |
The reported evaluation used an operating threshold of 0.45 selected through ROC analysis; the default deployment threshold (0.4) remains configurable through environment settings.

**Reference:** A. Ahmed, M. S. Zafar, F. Afzal, M. Amjad, M. U. S. Khan, and S. I. A. Shah, "Benchmarking Attendance System: Facial Recognition in Real-World Case Scenarios," *2026 International Conference on IT and Industrial Technologies (ICIT)*, IEEE, 2026. *(Accepted)*

## Privacy

This repository contains **no student data, photos, or biometric embeddings**. The `Attendance/Models/` and `media/` directories are gitignored.

## Limitations

- **Evaluation scope.** The published 83% accuracy was measured on a single classroom (42 students, one CCTV camera). Performance on different camera setups, lighting conditions, or larger cohorts has not been independently tested.
- **Single-camera per class.** Multi-camera fusion is not implemented.
- **Thread safety.** Global embedding state uses a threading lock but is not suitable for multi-worker deployments.

## License

MIT

