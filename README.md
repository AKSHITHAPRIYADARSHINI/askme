# MediTrack - AI-Powered Wound Healing Monitor

## 🎯 Problem Statement

MediTrack is a Streamlit-based UI prototype designed to demonstrate how wound healing can be monitored using image uploads, healing trend visualization, and patient record management.

This prototype showcases the user interface and workflow design only — no real machine learning or backend medical processing is included yet.

🚀 Features (UI Prototype Only)
✔ User Authentication

Login screen with username & password fields

No real authentication backend (UI only)

✔ Wound Image Upload Interface

Upload wound images (JPG, PNG)

Displays uploaded image preview

Mock analysis output for demo purposes

✔ Healing Trend Visualization

Demonstration graphs showing:

Healing progress

Severity score (static demo values)

✔ Patient Record Screens

UI for adding patient details

View patient history

Not connected to a real database (placeholder interface)

✔ Simple Navigation

Sidebar menu for navigating:

Dashboard

Upload

Patient Records

Profile

⚠️ Important Note

This project is ONLY a UI prototype.
It does not include:

Real machine learning wound analysis

Medical-grade diagnosis

Backend database

Authentication security

Hospital integration

It is meant for UI demonstration, project presentations, and research planning.

🛠️ Tech Stack

Python

Streamlit

Matplotlib / Plotly (if used)

PIL / OpenCV (optional placeholders)

📂 Project Structure
📁 meditrack-wound-healing/
│── app.py                  # Main Streamlit UI
│── pages/                  # Multi-page UI
│── assets/                 # Images, icons
│── styles/                 # CSS for UI styling
│── sample_data/            # Demo graphs/data
│── README.md               # Project documentation

▶️ How to Run the Prototype

Make sure you have Python installed.

pip install -r requirements.txt
streamlit run app.py

📝 Future Enhancements

This prototype can be extended with:

🧠 AI wound severity detection

📊 Deep-learning–based healing prediction

🏥 Hospital data integration

🔒 Secure authentication & role-based access

🗃️ Real patient record database

📱 Mobile app version

🤝 Contributing

Pull requests and feedback are welcome!
Since this is a prototype, structure and suggestions for improvement are appreciated.

📄 License

This project is for academic and demonstration purposes only, not for clinical use.
