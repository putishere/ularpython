import cv2
import mediapipe as mp
import os
from gtts import gTTS
import pygame
import time

# === Setup MediaPipe & Pygame ===
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands()
pygame.mixer.init()

# === Buat folder cache suara ===
os.makedirs("voice_cache", exist_ok=True)

# === Fungsi bicara dengan cache otomatis update ===
def speak_cached(text, filename):
    path = os.path.join("voice_cache", filename)
    text_path = path + ".txt"

    # Cek apakah file suara perlu digenerate ulang
    regenerate = True
    if os.path.exists(path) and os.path.exists(text_path):
        with open(text_path, "r", encoding="utf-8") as f:
            old_text = f.read().strip()
        regenerate = (old_text != text)

    # Kalau teks baru atau file belum ada → buat ulang
    if regenerate:
        tts = gTTS(text=text, lang='id', slow=False)
        tts.save(path)
        with open(text_path, "w", encoding="utf-8") as f:
            f.write(text)

    # Stop suara lama kalau masih jalan
    if pygame.mixer.music.get_busy():
        pygame.mixer.music.stop()
        time.sleep(0.2)

    pygame.mixer.music.load(path)
    pygame.mixer.music.play()

# === Hitung jumlah jari terbuka ===
def count_fingers(hand_landmarks):
    finger_tips = [8, 12, 16, 20]
    finger_pips = [6, 10, 14, 18]
    count = 0
    for tip, pip in zip(finger_tips, finger_pips):
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y:
            count += 1
    # Ibu jari
    if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
        count += 1
    return count

# === Mapping ucapan tiap jumlah jari ===
ucapan = {
    1: ("Halo, perkenalkan, nama saya tri saputra.", "intro.mp3"),
    2: ("Saya suka makan mie ayam.", "makan.mp3"),
    0: ("Saya tidak suka merokok.", "larangan.mp3"),
    5: ("Terima kasih.", "terimakasih.mp3")
}

# === Setup kamera ===
cap = cv2.VideoCapture(0)
cap.set(3, 640)
cap.set(4, 480)

last_count = None
display_text = ""

print("🖐️ Sistem aktif. Tekan ESC untuk keluar...")

# === Loop utama ===
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            count = count_fingers(hand_landmarks)

            cv2.putText(frame, f"Jari: {count}", (50, 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            # Jika jumlah jari berubah → ganti teks & suara
            if count != last_count:
                last_count = count
                if count in ucapan:
                    display_text = ucapan[count][0]
                    speak_cached(ucapan[count][0], ucapan[count][1])

    # === Tampilkan teks hanya saat suara masih berjalan ===
    if pygame.mixer.music.get_busy():
        cv2.putText(frame, display_text, (50, 150),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 0, 0), 3)
    else:
        display_text = ""

    cv2.imshow("Gesture Hand Control - BOYE", frame)

    # Tekan ESC buat keluar
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
