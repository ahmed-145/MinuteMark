# ⚡️ MinuteMark

[![Platform](https://img.shields.io/badge/Platform-Enterprise_Grading-blueviolet?style=for-the-badge)](https://github.com/ahmed-145/MinuteMark)
[![Security](https://img.shields.io/badge/Security-JWT_--_Bcrypt-success?style=for-the-badge&logo=auth0)](https://github.com/ahmed-145/MinuteMark)
[![AI Engine](https://img.shields.io/badge/AI_Engine-Llama_3.3_--_Gemini_2.0-blue?style=for-the-badge&logo=google-gemini)](https://github.com/ahmed-145/MinuteMark)

[![CI](https://github.com/ahmed-145/MinuteMark/actions/workflows/ci.yml/badge.svg)](https://github.com/ahmed-145/MinuteMark/actions/workflows/ci.yml)
[![Licence](https://img.shields.io/badge/Licence-AGPL--3.0-blue)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Prototype-orange?style=for-the-badge)](https://github.com/ahmed-145/MinuteMark)

> **"Grade short answers. Review the feedback."**  
> MinuteMark is a prototype that helps educators grade English and Arabic exam answers against an answer key or rubric.

---

## 🏛️ System Architecture

```mermaid
graph TD
    A[Teacher/LMS] -->|Bulk PDF| B(MinuteMark Backend)
    B -->|OCR| C[Text Extraction Engine]
    C -->|AI Auto-Split| D{Exam Splitter}
    D -->|Student A| E[Grading Logic]
    D -->|Student B| E
    E -->|English| F[Groq / Llama 3.3]
    E -->|Arabic| G[Gemini 2.0 Flash]
    F --> H[Class Analytics]
    G --> H
    H --> I[LMS Export: Canvas/Moodle]
```

---

## 🚀 Features

### 📦 AI-Powered Batch Processing
Upload a single PDF containing multiple students’ exams.
- **Auto-Split Logic:** MinuteMark asks Llama 3.3 to group pages by student using clues such as names and student IDs.
- **Asynchronous Pipeline:** For batch uploads, MinuteMark grades each student’s answers independently in the background and records individual scores and batch progress. For individual submissions, MinuteMark grades answers during submission and runs plagiarism checks in the background.

### 🧠 Multi-Model Routing
MinuteMark routes grading requests by the language of the question:
- **Groq (Llama 3.3 70B):** Grades English answers and provides feedback.
- **Google Gemini 2.0 Flash:** Grades Arabic answers with instructions to give feedback in Modern Standard Arabic.
- **Rate Limits:** MinuteMark retries grading requests when a provider returns HTTP 429.

### 🔍 Academic Integrity Suite
- **Answer Similarity:** MinuteMark asks Groq to score the similarity of answer pairs and flags pairs at or above a similarity threshold for review.
- **Text Extraction:** MinuteMark uses Tesseract for images and pdfplumber for PDF text.

### 🔐 Access Control
- **Authentication:** Instructors sign in with JWT-based authentication.
- **Data Access:** The API checks exam ownership when instructors view submissions or override scores.

---

## 📊 Performance Benchmarks (ASAP-SAS Audit)
The [ASAP-SAS audit](scripts/accuracy_audit.py) selects the first 10 answers for prompt 1 from the AERA test split. The [score report](backend/accuracy_audit_report.csv) was committed on 2026-05-06. It records neither the run date nor the grading model.

| Metric | Result | Sample size | Run date | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **Exact Match Rate** | **50%** | 10 answers | Unknown | [5 scores matched the human grader](scripts/benchmark.py) |
| **Mean Absolute Error** | **0.50** | 10 answers | Unknown | [Recompute on the 0–3 mark scale](scripts/benchmark.py) |

Run `python3 scripts/benchmark.py` from the repository root to recompute the two grading metrics offline.

---

## 🚦 Installation & Deployment

### 1. Configure Environment
Create a `.env` file with your credentials:
```env
GROQ_API_KEY=gsk_...
GOOGLE_AI_API_KEY=AIza...
DATABASE_URL=postgresql://gradeai:gradeai@db:5432/gradeai
SECRET_KEY=yoursecretkey
```

### 2. Launch with Docker
```bash
docker compose up --build
```

---

## 📈 Roadmap
- [x] **Phase 1:** Core AI Grading Logic
- [x] **Phase 2:** OCR & Plagiarism Detection
- [x] **Phase 3:** Class Analytics
- [x] **Phase 4:** JWT Security & Multi-Tenancy
- [x] **Phase 5:** Batch PDF Processing & LMS Integration
- [ ] **Phase 6:** Voice-to-Feedback (Audio feedback for students)

---

*Built for educators. Review AI feedback, adjust scores and explore class results.*
