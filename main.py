import cv2
from ultralytics import YOLO
import math

# 1. Load Model
model = YOLO('hasil.pt') 

video_source = "test1.MOV"
cap = cv2.VideoCapture(video_source)

PIXEL_TO_CM = 0.62

# --- MEMORI TRACKING MANUAL (Tanpa Height Lock) ---
track_history = {}  # {id: centroid_terakhir}
next_id = 1
disappear_limit = 10 

# Warna Estetik (Format BGR)
COLOR_BOY = (240, 140, 50)       
COLOR_GIRL = (180, 105, 255)     
COLOR_WHITE = (255, 255, 255)    
COLOR_CARD_BG = (30, 30, 30)     

while cap.isOpened():
    success, frame = cap.read()
    if not success: 
        break

    frame = cv2.resize(frame, (960, 540))
    
    # Gambar Garis Pintu (Kalibrasi visual)
    cv2.line(frame, (270, 500), (595, 450), (255, 0, 0), 2) # Lantai Luar
    cv2.line(frame, (210, 467), (500, 420), (255, 0, 0), 2) # Lantai Dalam

    # 2. DETEKSI BIASA
    results = model.predict(frame, conf=0.5, verbose=False)
    
    current_centroids = []
    if results[0].boxes:
        boxes = results[0].boxes.xyxy.cpu().numpy()
        clss = results[0].boxes.cls.cpu().tolist()
        
        for box, cls in zip(boxes, clss):
            x1, y1, x2, y2 = map(int, box)
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2 
            current_centroids.append({'box': (x1, y1, x2, y2), 'centroid': (cx, cy), 'cls': cls})

    # 3. LOGIKA TRACKING SEDERHANA (Manual ID Assignment)
    new_track_history = {}
    for person in current_centroids:
        cx, cy = person['centroid']
        assigned_id = None
        min_dist = 50 

        # Cari ID lama yang paling dekat posisinya
        for tid, last_centroid in track_history.items():
            dist = math.hypot(cx - last_centroid[0], cy - last_centroid[1])
            if dist < min_dist:
                assigned_id = tid
                min_dist = dist
                break
        
        # Jika tidak ada yang dekat, buat ID baru
        if assigned_id is None:
            assigned_id = next_id
            next_id += 1
        
        new_track_history[assigned_id] = (cx, cy)
        
        # --- LOGIKA TINGGI BADAN (REAL-TIME TANPA LOCK) ---
        x1, y1, x2, y2 = person['box']
        label_gender = model.names[person['cls']]
        
        # Penyesuaian nama kelas model ('male'/'female' atau 'boy'/'girl')
        color_gender = COLOR_BOY if label_gender.lower() in ['male', 'boy'] else COLOR_GIRL

        # Hitung tinggi badan secara langsung (terus berubah mengikuti bounding box)
        h_px = y2 - y1
        estimasi_cm = h_px * PIXEL_TO_CM

        # --- GAMBAR BOUNDING BOX & LABEL NYAMAN DIBACA ---
        cv2.rectangle(frame, (x1, y1), (x2, y2), color_gender, 2)
        
        # Hapus tag [LOCKED], hanya tampilkan ID, Gender, dan Tinggi Real-time
        text_label = f"ID:{assigned_id} {label_gender.capitalize()} | {estimasi_cm:.1f} cm"
        (text_w, text_h), baseline = cv2.getTextSize(text_label, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)
        
        label_y1 = max(y1 - text_h - 10, 0)
        label_y2 = y1
        
        cv2.rectangle(frame, (x1, label_y1), (x1 + text_w + 10, label_y2), color_gender, -1)
        cv2.putText(frame, text_label, (x1 + 5, label_y2 - 5), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, COLOR_WHITE, 1, cv2.LINE_AA)

    track_history = new_track_history
    jumlah_orang = len(new_track_history) 
    
    # Logika Penentuan Status Kepadatan
    if jumlah_orang <= 20: 
        status, warna_status = "SEPI", (100, 240, 100)      
    elif jumlah_orang <= 45: 
        status, warna_status = "NORMAL", (100, 220, 240)    
    else: 
        status, warna_status = "PENUH", (100, 100, 240)     

    # --- PANEL INFORMASI GLASSMORPHISM (SEMI-TRANSPARAN) ---
    overlay = frame.copy()
    cv2.rectangle(overlay, (15, 15), (380, 160), COLOR_CARD_BG, -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, dst=frame)
    
    cv2.rectangle(frame, (15, 15), (380, 160), (100, 100, 100), 1)

    cv2.putText(frame, "MONITORING KEPADATAN (MANUAL)", (25, 42), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)
    cv2.line(frame, (25, 52), (370, 52), (80, 80, 80), 1) 

    cv2.putText(frame, f"Okupansi Realtime : {jumlah_orang} Orang", (25, 75), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_WHITE, 1, cv2.LINE_AA)
    
    # Menghitung total unik ID yang sudah tercipta sejauh ini
    total_pengunjung_unik = next_id - 1
    cv2.putText(frame, f"Total Pengunjung : {total_pengunjung_unik} Orang", (25, 100), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_WHITE, 1, cv2.LINE_AA)
    
    cv2.putText(frame, "Status Kepadatan : ", (25, 125), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_WHITE, 1, cv2.LINE_AA)
    cv2.putText(frame, status, (165, 125), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, warna_status, 2, cv2.LINE_AA)
    
    cv2.putText(frame, "Lokasi           : Kantin FTI UKDW", (25, 147), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (180, 180, 180), 1, cv2.LINE_AA)
    
    cv2.imshow("Sistem TRACKER - No Lock Edition", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'): 
        break

cap.release()
cv2.destroyAllWindows()