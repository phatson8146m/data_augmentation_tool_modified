import os
import hashlib
import shutil
from PIL import Image
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import cv2
from collections import defaultdict
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
from datetime import datetime

class ImageDuplicateDetector:
    def method1_exact_duplicates_by_hash(self, folder_path):
        hash_dict = defaultdict(list)
        for filename in os.listdir(folder_path):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                file_path = os.path.join(folder_path, filename)
                try:
                    with open(file_path, 'rb') as f:
                        file_hash = hashlib.md5(f.read()).hexdigest()
                        hash_dict[file_hash].append(file_path)
                except Exception:
                    continue
        return [paths for paths in hash_dict.values() if len(paths) > 1]

    def method2_orb_similarity(self, folder_path, threshold=0.2):
        def compare_images_orb(img1_path, img2_path):
            img1 = cv2.imread(img1_path, cv2.IMREAD_GRAYSCALE)
            img2 = cv2.imread(img2_path, cv2.IMREAD_GRAYSCALE)
            orb = cv2.ORB_create()
            kp1, des1 = orb.detectAndCompute(img1, None)
            kp2, des2 = orb.detectAndCompute(img2, None)
            if des1 is None or des2 is None:
                return 0
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des1, des2)
            score = len(matches) / max(len(kp1), len(kp2))
            return score

        valid_ext = ('.png', '.jpg', '.jpeg', '.gif', '.bmp')
        image_paths = [
            os.path.join(folder_path, f)
            for f in os.listdir(folder_path)
            if f.lower().endswith(valid_ext)
        ]

        similar_pairs = []
        for i in range(len(image_paths)):
            for j in range(i + 1, len(image_paths)):
                score = compare_images_orb(image_paths[i], image_paths[j])
                if score >= threshold:
                    similar_pairs.append({
                        'images': [image_paths[i], image_paths[j]],
                        'orb_similarity': score
                    })
        return similar_pairs

    def method3_histogram_comparison(self, folder_path, threshold=0.9):
        def calculate_histogram(image_path):
            img = cv2.imread(image_path)
            if img is None:
                return None
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1, 2], None, [50, 60, 60], [0, 180, 0, 256, 0, 256])
            cv2.normalize(hist, hist, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            return hist.flatten()

        image_histograms = {}
        for filename in os.listdir(folder_path):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                file_path = os.path.join(folder_path, filename)
                try:
                    hist = calculate_histogram(file_path)
                    if hist is not None:
                        image_histograms[file_path] = hist
                except Exception:
                    continue

        similar_pairs = []
        paths = list(image_histograms.keys())
        for i in range(len(paths)):
            for j in range(i + 1, len(paths)):
                similarity = cosine_similarity([image_histograms[paths[i]]], [image_histograms[paths[j]]])[0][0]
                if similarity >= threshold:
                    similar_pairs.append({
                        'images': [paths[i], paths[j]],
                        'similarity': similarity
                    })
        return similar_pairs

    def move_unique_images(self, input_folder, output_folder, duplicates, similars):
        used_images = set()
        for group in duplicates:
            used_images.update(group[1:])  # ย้ายเฉพาะรูปซ้ำตัวหลัง
        for pair in similars:
            used_images.add(pair['images'][1])

        moved = 0
        skipped = 0
        for filename in os.listdir(input_folder):
            file_path = os.path.join(input_folder, filename)
            if file_path in used_images:
                skipped += 1
                continue
            try:
                shutil.copy2(file_path, os.path.join(output_folder, filename))
                moved += 1
            except Exception:
                continue
        return moved, skipped

    def save_report(self, path, duplicates, similars, moved, skipped):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(f"ย้ายรูปไม่ซ้ำแล้ว: {moved} ไฟล์\nข้ามรูปซ้ำ: {skipped} ไฟล์\n\n")
            f.write("รายการรูปเหมือนกัน (MD5):\n")
            for group in duplicates:
                f.write("\n".join(group) + "\n\n")
            f.write("รายการรูปคล้ายกัน (ORB/HIST):\n")
            for pair in similars:
                f.write("{}\n{}\nคะแนนความคล้าย: {}\n\n".format(pair['images'][0], pair['images'][1], pair.get('orb_similarity', pair.get('similarity'))))

class ImageDuplicateDetectorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Image Duplicate Detector - ORB Version")
        self.root.geometry("800x700")
        self.root.resizable(True, True)

        self.input_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.duplicates_found = []
        self.similar_found = []

        self.detector = ImageDuplicateDetector()
        self.setup_gui()

    def setup_gui(self):
        title_label = tk.Label(self.root, text="Image Duplicate Detector", font=("Arial", 16, "bold"), fg="blue")
        title_label.pack(pady=10)

        folder_frame = ttk.LabelFrame(self.root, text="เลือกโฟลเดอร์", padding=10)
        folder_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(folder_frame, text="โฟลเดอร์รูปภาพต้นทาง:").grid(row=0, column=0, sticky="w", pady=2)
        input_frame = tk.Frame(folder_frame)
        input_frame.grid(row=1, column=0, sticky="ew", pady=2)
        folder_frame.columnconfigure(0, weight=1)
        tk.Entry(input_frame, textvariable=self.input_folder, width=50).pack(side="left", fill="x", expand=True)
        tk.Button(input_frame, text="เลือกโฟลเดอร์", command=self.select_input_folder).pack(side="right", padx=(5,0))

        tk.Label(folder_frame, text="โฟลเดอร์สำหรับเก็บรูปที่ไม่ซ้ำ:").grid(row=2, column=0, sticky="w", pady=(10,2))
        output_frame = tk.Frame(folder_frame)
        output_frame.grid(row=3, column=0, sticky="ew", pady=2)
        tk.Entry(output_frame, textvariable=self.output_folder, width=50).pack(side="left", fill="x", expand=True)
        tk.Button(output_frame, text="เลือกโฟลเดอร์", command=self.select_output_folder).pack(side="right", padx=(5,0))

        options_frame = ttk.LabelFrame(self.root, text="ตัวเลือกการตรวจสอบ", padding=10)
        options_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(options_frame, text="วิธีการตรวจสอบ:").pack(anchor="w")
        self.detection_method = tk.StringVar(value="md5")
        methods_frame = tk.Frame(options_frame)
        methods_frame.pack(fill="x", pady=5)

        tk.Radiobutton(methods_frame, text="MD5 Hash (เหมือนกัน 100%)", variable=self.detection_method, value="md5").pack(anchor="w")
        tk.Radiobutton(methods_frame, text="ORB Keypoints (คล้ายกัน)", variable=self.detection_method, value="orb").pack(anchor="w")
        tk.Radiobutton(methods_frame, text="Color Histogram (สีคล้ายกัน)", variable=self.detection_method, value="histogram").pack(anchor="w")
        tk.Radiobutton(methods_frame, text="ทุกวิธี (ครอบคลุม)", variable=self.detection_method, value="all").pack(anchor="w")

        sensitivity_frame = tk.Frame(options_frame)
        sensitivity_frame.pack(fill="x", pady=5)
        tk.Label(sensitivity_frame, text="ความไวในการตรวจสอบ:").pack(side="left")
        self.sensitivity = tk.Scale(sensitivity_frame, from_=1, to=20, orient="horizontal", length=200, tickinterval=5)
        self.sensitivity.set(10)
        self.sensitivity.pack(side="left", padx=10)
        tk.Label(sensitivity_frame, text="(น้อย = เข้มงวด, มาก = หลวม)").pack(side="left")

        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)
        self.scan_button = tk.Button(button_frame, text="🔍 เริ่มตรวจสอบ", command=self.start_scanning, font=("Arial", 12, "bold"), bg="#4CAF50", fg="white", padx=20)
        self.scan_button.pack(side="left", padx=5)
        self.process_button = tk.Button(button_frame, text="📁 ย้ายรูปที่ไม่ซ้ำ", command=self.process_images, font=("Arial", 12, "bold"), bg="#2196F3", fg="white", padx=20, state="disabled")
        self.process_button.pack(side="left", padx=5)

        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(fill="x", padx=10, pady=5)

        result_frame = ttk.LabelFrame(self.root, text="ผลลัพธ์", padding=10)
        result_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self.result_text = scrolledtext.ScrolledText(result_frame, height=15, wrap=tk.WORD)
        self.result_text.pack(fill="both", expand=True)

        self.status_var = tk.StringVar(value="พร้อมใช้งาน")
        status_bar = tk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor="w", bg="#f0f0f0")
        status_bar.pack(fill="x", side="bottom")

    def select_input_folder(self):
        folder = filedialog.askdirectory(title="เลือกโฟลเดอร์รูปภาพต้นทาง")
        if folder:
            self.input_folder.set(folder)
            self.log_message(f"เลือกโฟลเดอร์ต้นทาง: {folder}")

    def select_output_folder(self):
        folder = filedialog.askdirectory(title="เลือกโฟลเดอร์สำหรับเก็บรูปที่ไม่ซ้ำ")
        if folder:
            self.output_folder.set(folder)
            self.log_message(f"เลือกโฟลเดอร์ปลายทาง: {folder}")

    def log_message(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.result_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.result_text.see(tk.END)
        self.root.update_idletasks()

    def start_scanning(self):
        if not self.input_folder.get():
            messagebox.showerror("ข้อผิดพลาด", "กรุณาเลือกโฟลเดอร์รูปภาพต้นทาง")
            return

        self.scan_button.config(state="disabled")
        self.process_button.config(state="disabled")
        self.progress.start()
        self.status_var.set("กำลังตรวจสอบรูปภาพ...")

        thread = threading.Thread(target=self.scan_images)
        thread.daemon = True
        thread.start()

    def scan_images(self):
        try:
            self.duplicates_found = []
            self.similar_found = []
            method = self.detection_method.get()
            threshold = self.sensitivity.get()
            self.log_message("เริ่มตรวจสอบรูปภาพ...")

            if method == "md5" or method == "all":
                self.log_message("ตรวจสอบ MD5...")
                self.duplicates_found.extend(self.detector.method1_exact_duplicates_by_hash(self.input_folder.get()))

            if method == "orb" or method == "all":
                self.log_message("ตรวจสอบ ORB...")
                self.similar_found.extend(self.detector.method2_orb_similarity(self.input_folder.get(), threshold / 20))

            if method == "histogram" or method == "all":
                self.log_message("ตรวจสอบ Histogram...")
                self.similar_found.extend(self.detector.method3_histogram_comparison(self.input_folder.get(), 1.0 - (threshold / 100)))

            self.log_message(f"พบรูปเหมือนกัน {len(self.duplicates_found)} กลุ่ม")
            self.log_message(f"พบรูปคล้ายกัน {len(self.similar_found)} คู่")
            if self.duplicates_found or self.similar_found:
                self.process_button.config(state="normal")
        finally:
            self.progress.stop()
            self.scan_button.config(state="normal")
            self.status_var.set("พร้อมใช้งาน")

    def process_images(self):
        if not self.output_folder.get():
            messagebox.showerror("ข้อผิดพลาด", "กรุณาเลือกโฟลเดอร์ปลายทาง")
            return

        moved, skipped = self.detector.move_unique_images(
            self.input_folder.get(),
            self.output_folder.get(),
            self.duplicates_found,
            self.similar_found
        )
        report_path = os.path.join(self.output_folder.get(), "รายงานผล.txt")
        self.detector.save_report(report_path, self.duplicates_found, self.similar_found, moved, skipped)
        self.log_message(f"📁 ย้ายไฟล์เสร็จสิ้น: {moved} ไฟล์ (ข้าม {skipped})")
        self.log_message(f"📄 บันทึกรายงานไว้ที่: {report_path}")
        messagebox.showinfo("เสร็จสิ้น", f"ย้ายไฟล์เสร็จสิ้น\nดูรายงานที่: {report_path}")

def main():
    root = tk.Tk()
    app = ImageDuplicateDetectorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
