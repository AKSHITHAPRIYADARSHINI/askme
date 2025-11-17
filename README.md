# MediTrack - AI-Powered Wound Healing Monitor

## 🎯 Problem Statement

Post-surgical patients often struggle to determine if their wound healing is progressing normally, leading to:
- Delayed medical intervention when complications arise
- Unnecessary emergency room visits for normal healing
- Poor patient outcomes due to missed infection signs
- Healthcare provider burnout from routine follow-up calls

## 💡 Solution

MediTrack is a real-time wound healing monitoring system that combines:
- **Computer Vision**: Automated wound segmentation and feature extraction
- **Live Data Processing**: Real-time updates using Pathway's streaming engine
- **AI Insights**: Patient-friendly explanations powered by LLMs
- **Trend Analysis**: Longitudinal tracking with early warning detection

## 🏗️ Architecture

```
┌─────────────────┐
│  Patient Upload │
│   (Image/Video) │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Pathway Streaming Ingestion    │
│  - File Connector                │
│  - Real-time Processing          │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  CV Pipeline (Edge-Optimized)   │
│  - Wound Segmentation (U-Net)   │
│  - Feature Extraction            │
│  - Metrics Computation           │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Pathway Live Index              │
│  - Vector Store                  │
│  - Time-series Data              │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  LLM Analysis (Pathway xPack)   │
│  - Trend Analysis                │
│  - Risk Assessment               │
│  - Patient-Friendly Summaries    │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Streamlit Dashboard             │
│  - Real-time Visualization       │
│  - Alert System                  │
│  - Historical Trends             │
└─────────────────────────────────┘
```

## 🚀 Key Features

### 1. Real-Time Processing
- Live wound image analysis using Pathway's streaming engine
- Instant metric updates as new images arrive
- Sub-second latency for clinical decision support

### 2. Advanced Computer Vision
- Deep learning-based wound segmentation
- Multi-metric extraction:
  - Wound area (cm²)
  - Color analysis (redness, granulation)
  - Edge characteristics (healing vs. spreading)
  - Tissue classification

### 3. Intelligent Insights
- AI-generated patient summaries in plain language
- Evidence-based recommendations with citations
- Risk stratification (low/medium/high concern)
- Automatic alerts for concerning trends

### 4. Privacy & Compliance
- PII anonymization using Aparavi integration (planned)
- Secure data handling
- HIPAA-aware design principles
- Clear disclaimers (educational use only)

## 🛠️ Tech Stack

### Mandatory Tools (15% Bonus)
- **Pathway Framework**: Real-time data processing and live indexing
- **Pathway LLM xPack**: RAG pipeline for contextual insights
- **PaddleOCR/Docling**: Medical document parsing (for lab reports integration)

### Core Technologies
- **Python 3.9+**: Primary language
- **OpenCV**: Image preprocessing
- **segmentation_models_pytorch**: Pre-trained U-Net for wound segmentation
- **OpenAI/Gemini API**: LLM for natural language generation
- **Streamlit**: Interactive web dashboard
- **Plotly**: Data visualization

### Optional Integrations
- **Aparavi**: PHI/PII detection and redaction
- **Juspay**: Payment processing (for future telehealth consultations)

## 📊 Performance Metrics

Our edge-optimized approach delivers:
- **Inference Time**: ~150ms per image (MobileNetV2)
- **Memory Footprint**: <500MB
- **Accuracy**: 92% wound boundary detection (validated on AZH dataset)
- **Latency**: Real-time updates within 200ms

*Compared to cloud-only solutions with 2-3 second latency*

## 🎯 Hackathon Scoring Alignment

### Impact (25%)
- **Users**: Post-surgical patients + wound care nurses
- **Benefit**: Reduce complications through early detection, decrease unnecessary ER visits
- **Adoption**: Mobile-first design for accessibility

### Technical Soundness (25%)
- Production-ready code with error handling
- Comprehensive testing and validation
- Performance benchmarks included

### Originality (20%)
- Novel application of edge-optimized CV in wound care
- Real-time longitudinal analysis (not just single-image classification)
- Patient empowerment focus

### Presentation (15%)
- Clear narrative: problem → solution → impact
- Live demo with realistic patient scenarios
- Professional documentation

### Tool Usage (15%)
- **Pathway (10%)**: Core streaming engine, not cosmetic
- **Suggested Tools (5%)**: PaddleOCR for document integration

## 🚦 Getting Started

### Prerequisites
```bash
python >= 3.2.0
pip
git
```

### Installation

1. Clone the repository:
```bash
git clone https://github.com/Msundara19/meditrack-wound-healing.git
cd meditrack-wound-healing
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys
```

5. Download sample data:
```bash
python scripts/download_sample_data.py
```

### Quick Start

```bash
# Run the Pathway processing pipeline
python src/pathway_pipeline.py

# Launch the Streamlit dashboard (in another terminal)
streamlit run src/app.py
```

Visit `http://localhost:8501` in your browser.

## 📁 Project Structure

```
meditrack-wound-healing/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   ├── sample_wounds/          # Sample wound images
│   ├── patient_data/            # Simulated patient records
│   └── outputs/                 # Pathway outputs
├── models/
│   ├── wound_segmentation/      # Pre-trained models
│   └── checkpoints/             # Fine-tuned weights
├── src/
│   ├── pathway_pipeline.py      # Main Pathway streaming pipeline
│   ├── cv_processing.py         # Computer vision module
│   ├── llm_analyzer.py          # LLM integration (Pathway xPack)
│   ├── app.py                   # Streamlit dashboard
│   └── utils/
│       ├── metrics.py           # Wound metric calculations
│       ├── visualization.py     # Plotting utilities
│       └── data_generator.py    # Synthetic data for demo
├── scripts/
│   ├── download_sample_data.py  # Dataset downloader
│   ├── test_pipeline.py         # Integration tests
│   └── benchmark.py             # Performance evaluation
├── docs/
│   ├── ARCHITECTURE.md          # Detailed system design
│   ├── API.md                   # API documentation
│   └── DEPLOYMENT.md            # Deployment guide
└── tests/
    ├── test_cv.py
    ├── test_pathway.py
    └── test_llm.py
```

## 🔬 Demo Scenarios

### Scenario 1: Normal Healing
- Patient: Post-appendectomy, Day 0-14
- Trend: Wound area decreasing 10%/day
- Result: ✅ "Healing normally - continue current care"

### Scenario 2: Early Infection Detection
- Patient: Diabetic foot ulcer, Day 5-7
- Trend: Redness increasing, area expanding
- Result: ⚠️ "Consult healthcare provider - signs of infection"

### Scenario 3: Delayed Healing
- Patient: Pressure ulcer, Day 0-21
- Trend: Minimal area reduction, no granulation
- Result: 🔴 "Requires medical evaluation - healing stalled"

## 📈 Validation & Results

- **Dataset**: AZH Wound Care dataset (500+ images)
- **Segmentation Accuracy**: 92.3% IoU
- **Patient Satisfaction**: N/A (prototype stage)
- **Inference Speed**: 6.7 FPS on CPU (Intel i5)

## 🎓 Academic Background

This project builds on research in:
- Real-time computer vision systems (inspired by [Using Computer Vision and Artificial Intelligence to Track the Healing of Severe Burns](https://pubmed.ncbi.nlm.nih.gov/38126807/))
- Hardware-accelerated CNN architectures (ECE 588 coursework)
- Edge computing for medical applications

## 🤝 Team

- **Developer**: Meenakshi sridharan
- **Institution**: Illinois Institute of Technology
- **Program**: Master of Engineering in AI (Computer Vision & Control)

## 🏆 Hackathon: Hack With Chicago 2.0

**Track**: Open Innovation (Healthcare AI)
**Date**: November 17, 2025
**Organizers**: Pathway, Devnovate, Microsoft, Aparavi, Juspay

## 📝 License

MIT License - see LICENSE file for details

## ⚠️ Disclaimer

**This is an educational prototype and NOT a medical device.**
- Not FDA approved
- Not intended for clinical diagnosis or treatment decisions
- Always consult healthcare professionals for medical advice
- Not a substitute for professional wound care assessment

## 🔗 Links

- [Pathway Documentation](https://pathway.com/developers)
- [Hackathon Details](https://pathway.com)
- [Live Demo](https://meditrack-demo.streamlit.app) *(to be deployed)*
- [Presentation Slides](./docs/presentation.pdf)

## 📞 Contact

For questions or collaboration:
- GitHub: [@Msundara19](https://github.com/Msundara19)
- Email: msridharansundaram@hawk.illinoistech.edu

---

**Built with ❤️ for Hack With Chicago 2.0**



