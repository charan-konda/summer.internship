
# app.py (MAIN APPLICATION)
# Fast YOLO + Easy Encryption + Dashboard + Auto Evidence

import os, cv2, time, sys
from datetime import datetime
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QVBoxLayout
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import QTimer, QUrl
from PyQt5.QtWebEngineWidgets import QWebEngineView
from ultralytics import YOLO
from cryptography.fernet import Fernet
from fpdf import FPDF

MODEL = "yolov8n.pt"   # FAST model
CONF = 0.35
KEY_FILE = "secret.key"
SAVE_GAP = 6

os.makedirs("evidence/encrypted", exist_ok=True)
os.makedirs("evidence/decrypted", exist_ok=True)

# ----- ENCRYPTION KEY -----
if not os.path.exists(KEY_FILE):
    open(KEY_FILE,"wb").write(Fernet.generate_key())
fernet = Fernet(open(KEY_FILE,"rb").read())

# ----- MODEL -----
model = YOLO(MODEL)

class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Real-Time Mobile Detection")
        self.setGeometry(100,100,1000,700)

        self.cam = QLabel()
        self.cam.setFixedSize(800,500)

        self.btn = QPushButton("START DETECTION")
        self.btn.clicked.connect(self.start)

        self.web = QWebEngineView()
        self.web.load(QUrl.fromLocalFile(os.path.abspath("dashboard.html")))

        lay = QVBoxLayout()
        lay.addWidget(self.cam)
        lay.addWidget(self.btn)
        lay.addWidget(self.web)
        self.setLayout(lay)

        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.update)
        self.last = 0
        self.saved = []

    def start(self):
        self.cap = cv2.VideoCapture(0)
        self.timer.start(30)

    def update(self):
        ret, frame = self.cap.read()
        if not ret:
            return

        res = model.predict(frame, conf=CONF, verbose=False)[0]
        detected = False

        for box in res.boxes:
            name = model.names[int(box.cls[0])].lower()
            if "phone" in name:
                x1,y1,x2,y2 = map(int, box.xyxy[0])
                cv2.rectangle(frame,(x1,y1),(x2,y2),(0,0,255),2)
                detected = True

        if detected and time.time()-self.last > SAVE_GAP:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            raw = f"evidence/decrypted/{ts}.jpg"
            enc = f"evidence/encrypted/{ts}.enc"
            cv2.imwrite(raw, frame)
            open(enc,"wb").write(fernet.encrypt(open(raw,"rb").read()))
            self.saved.append(raw)
            open("evidence_list.txt","w").write("\n".join(self.saved))
            self.last = time.time()

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h,w,c = rgb.shape
        self.cam.setPixmap(QPixmap.fromImage(QImage(rgb.data,w,h,c*w,QImage.Format_RGB888)))

    def closeEvent(self,e):
        if self.saved:
            pdf = FPDF()
            for img in self.saved:
                pdf.add_page()
                pdf.image(img,10,10,180)
            pdf.output("evidence_report.pdf")
        if self.cap:
            self.cap.release()
        e.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = App()
    win.show()
    sys.exit(app.exec_())
