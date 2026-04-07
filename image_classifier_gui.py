import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
import shutil
from pathlib import Path

class ImageClassifierApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Image Classifier - แยกภาพสำหรับเทรน AI")
        self.root.geometry("800x600")
        
        # ตัวแปรสำคัญ
        self.source_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.num_classes = tk.IntVar(value=2)
        self.current_image_index = 0
        self.image_files = []
        self.current_image = None
        self.class_names = []
        self.skipped_images = set()  # เก็บรายชื่อภาพที่ข้าม
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Source folder selection
        ttk.Label(main_frame, text="โฟลเดอร์ที่เก็บภาพ:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.source_folder, width=50).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        ttk.Button(main_frame, text="เลือกโฟลเดอร์", command=self.select_source_folder).grid(row=0, column=2, padx=5)
        
        # Output folder selection
        ttk.Label(main_frame, text="โฟลเดอร์สำหรับบันทึกผลลัพธ์:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.output_folder, width=50).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5)
        ttk.Button(main_frame, text="เลือกโฟลเดอร์", command=self.select_output_folder).grid(row=1, column=2, padx=5)
        
        # Number of classes
        ttk.Label(main_frame, text="จำนวน Class:").grid(row=2, column=0, sticky=tk.W, pady=5)
        class_entry = ttk.Entry(main_frame, textvariable=self.num_classes, width=10)
        class_entry.grid(row=2, column=1, sticky=tk.W, pady=5)
        class_entry.bind('<KeyRelease>', self.on_class_count_change)
        ttk.Button(main_frame, text="อัพเดท", command=self.update_class_names).grid(row=2, column=2, padx=5)
        
        # Class names frame
        self.class_names_frame = ttk.LabelFrame(main_frame, text="ชื่อ Class", padding="10")
        self.class_names_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        self.class_names_frame.columnconfigure(1, weight=1)
        
        # Start button
        ttk.Button(main_frame, text="เริ่มแยกภาพ", command=self.start_classification).grid(row=4, column=0, columnspan=3, pady=10)
        
        # Image preview and classification area
        self.preview_frame = ttk.LabelFrame(main_frame, text="แยกภาพ", padding="10")
        self.preview_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        main_frame.rowconfigure(5, weight=1)
        self.preview_frame.columnconfigure(0, weight=1)
        self.preview_frame.columnconfigure(1, weight=0)
        
        # Left side - Image display
        left_frame = ttk.Frame(self.preview_frame)
        left_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        self.preview_frame.rowconfigure(0, weight=1)
        
        self.image_label = ttk.Label(left_frame)
        self.image_label.grid(row=0, column=0, pady=10)
        
        # Right side - Controls and buttons
        right_frame = ttk.Frame(self.preview_frame)
        right_frame.grid(row=0, column=1, sticky=(tk.N, tk.S), padx=(10, 0))
        
        # Progress info
        self.progress_label = ttk.Label(right_frame, text="", wraplength=250)
        self.progress_label.grid(row=0, column=0, pady=(0, 20), sticky=tk.W)
        
        # Classification buttons frame
        self.buttons_frame = ttk.LabelFrame(right_frame, text="เลือก Class", padding="10")
        self.buttons_frame.grid(row=1, column=0, pady=(0, 20), sticky=(tk.W, tk.E))
        
        # Navigation and control buttons
        control_frame = ttk.LabelFrame(right_frame, text="ควบคุม", padding="10")
        control_frame.grid(row=2, column=0, sticky=(tk.W, tk.E))
        
        ttk.Button(control_frame, text="← ก่อนหน้า", command=self.previous_image).grid(row=0, column=0, pady=5, sticky=(tk.W, tk.E))
        ttk.Button(control_frame, text="ข้าม (ไม่เอา)", command=self.skip_image).grid(row=1, column=0, pady=5, sticky=(tk.W, tk.E))
        ttk.Button(control_frame, text="เสร็จสิ้น", command=self.finish_classification).grid(row=2, column=0, pady=5, sticky=(tk.W, tk.E))
        
        # กำหนดให้ปุ่มมีความกว้างเท่ากัน
        control_frame.columnconfigure(0, weight=1, minsize=150)
        
        # Initialize class names
        self.update_class_names()
        
    def on_class_count_change(self, event):
        # อัพเดทอัตโนมัติเมื่อพิมพ์เสร็จ
        try:
            value = int(self.num_classes.get())
            if value >= 2 and value <= 50:  # จำกัดไว้ที่ 2-50 class
                self.update_class_names()
        except ValueError:
            pass  # ถ้าพิมพ์ไม่ใช่ตัวเลข ไม่ทำอะไร
        
    def update_class_names(self, *args):
        # ตรวจสอบค่าที่กรอก
        try:
            num_classes = int(self.num_classes.get())
            if num_classes < 2:
                num_classes = 2
                self.num_classes.set(2)
            elif num_classes > 50:
                num_classes = 50
                self.num_classes.set(50)
        except ValueError:
            num_classes = 2
            self.num_classes.set(2)
            
        # Clear existing class name entries
        for widget in self.class_names_frame.winfo_children():
            widget.destroy()
            
        self.class_name_vars = []
        
        # Create entry fields for each class
        for i in range(num_classes):
            ttk.Label(self.class_names_frame, text=f"Class {i+1}:").grid(row=i, column=0, sticky=tk.W, pady=2)
            var = tk.StringVar(value=f"class_{i+1}")
            entry = ttk.Entry(self.class_names_frame, textvariable=var, width=20)
            entry.grid(row=i, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)
            self.class_name_vars.append(var)
            
    def select_source_folder(self):
        folder = filedialog.askdirectory(title="เลือกโฟลเดอร์ที่เก็บภาพ")
        if folder:
            self.source_folder.set(folder)
            
    def select_output_folder(self):
        folder = filedialog.askdirectory(title="เลือกโฟลเดอร์สำหรับบันทึกผลลัพธ์")
        if folder:
            self.output_folder.set(folder)
            
    def start_classification(self):
        if not self.source_folder.get() or not self.output_folder.get():
            messagebox.showerror("ข้อผิดพลาด", "กรุณาเลือกโฟลเดอร์ที่เก็บภาพและโฟลเดอร์สำหรับบันทึกผลลัพธ์")
            return
            
        # Get class names
        self.class_names = [var.get().strip() for var in self.class_name_vars if var.get().strip()]
        
        if len(self.class_names) != self.num_classes.get():
            messagebox.showerror("ข้อผิดพลาด", "กรุณากรอกชื่อ Class ให้ครบทุก Class")
            return
            
        # Create output directories
        try:
            for class_name in self.class_names:
                class_dir = os.path.join(self.output_folder.get(), class_name)
                os.makedirs(class_dir, exist_ok=True)
        except Exception as e:
            messagebox.showerror("ข้อผิดพลาด", f"ไม่สามารถสร้างโฟลเดอร์ได้: {str(e)}")
            return
            
        # Get image files
        self.image_files = []
        supported_formats = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif')
        
        for file in os.listdir(self.source_folder.get()):
            if file.lower().endswith(supported_formats):
                self.image_files.append(file)
                
        if not self.image_files:
            messagebox.showerror("ข้อผิดพลาด", "ไม่พบไฟล์ภาพในโฟลเดอร์ที่เลือก")
            return
            
        self.current_image_index = 0
        self.skipped_images = set()  # รีเซ็ตรายการภาพที่ข้าม
        self.create_classification_buttons()
        self.load_current_image()
        
    def create_classification_buttons(self):
        # Clear existing buttons
        for widget in self.buttons_frame.winfo_children():
            widget.destroy()
            
        # Create classification buttons (แนวตั้ง)
        for i, class_name in enumerate(self.class_names):
            btn = ttk.Button(self.buttons_frame, text=f"{class_name}", 
                           command=lambda idx=i: self.classify_image(idx))
            btn.grid(row=i, column=0, pady=5, sticky=(tk.W, tk.E))
            
        # กำหนดให้ปุ่มมีความกว้างเท่ากัน
        self.buttons_frame.columnconfigure(0, weight=1, minsize=150)
            
    def load_current_image(self):
        if not self.image_files or self.current_image_index >= len(self.image_files):
            self.finish_classification()
            return
            
        try:
            image_path = os.path.join(self.source_folder.get(), self.image_files[self.current_image_index])
            
            # Load and resize image for display (กำหนดขนาดคงที่)
            image = Image.open(image_path)
            # สร้าง frame สีขาวขนาดคงที่
            display_size = (400, 400)
            display_image = Image.new('RGB', display_size, 'white')
            
            # ปรับขนาดภาพให้พอดีใน frame โดยคงอัตราส่วน
            image.thumbnail(display_size, Image.Resampling.LANCZOS)
            
            # วางภาพตรงกลาง frame
            paste_x = (display_size[0] - image.size[0]) // 2
            paste_y = (display_size[1] - image.size[1]) // 2
            display_image.paste(image, (paste_x, paste_y))
            
            self.current_image = ImageTk.PhotoImage(display_image)
            self.image_label.configure(image=self.current_image)
            
            # Update progress
            skipped_count = len(self.skipped_images)
            classified_count = self.current_image_index - skipped_count
            progress_text = (f"ภาพที่ {self.current_image_index + 1} จาก {len(self.image_files)} "
                           f"- {self.image_files[self.current_image_index]} "
                           f"(จัด Class แล้ว: {classified_count}, ข้าม: {skipped_count})")
            self.progress_label.configure(text=progress_text)
            
        except Exception as e:
            messagebox.showerror("ข้อผิดพลาด", f"ไม่สามารถโหลดภาพได้: {str(e)}")
            self.next_image()
            
    def classify_image(self, class_index):
        if self.current_image_index >= len(self.image_files):
            return
            
        try:
            source_path = os.path.join(self.source_folder.get(), self.image_files[self.current_image_index])
            class_name = self.class_names[class_index]
            dest_path = os.path.join(self.output_folder.get(), class_name, self.image_files[self.current_image_index])
            
            shutil.copy2(source_path, dest_path)
            
            # Move to next image
            self.next_image()
            
        except Exception as e:
            messagebox.showerror("ข้อผิดพลาด", f"ไม่สามารถคัดลอกไฟล์ได้: {str(e)}")
            
    def previous_image(self):
        if self.current_image_index > 0:
            self.current_image_index -= 1
            self.load_current_image()
            
    def next_image(self):
        # ฟังก์ชันนี้ไม่ถูกใช้แล้ว เพราะเอาปุ่ม "ถัดไป" ออกไป
        self.current_image_index += 1
        self.load_current_image()
        
    def skip_image(self):
        # เพิ่มภาพปัจจุบันลงในรายการที่ข้าม
        if self.current_image_index < len(self.image_files):
            self.skipped_images.add(self.image_files[self.current_image_index])
        self.next_image()
        
    def finish_classification(self):
        total_images = len(self.image_files)
        skipped_count = len(self.skipped_images)
        classified_count = self.current_image_index - skipped_count
        
        message = (f"การแยกภาพเสร็จสมบูรณ์!\n\n"
                  f"ภาพทั้งหมด: {total_images}\n"
                  f"จัด Class แล้ว: {classified_count}\n"
                  f"ข้าม (ไม่เอา): {skipped_count}\n"
                  f"คงเหลือ: {total_images - self.current_image_index}")
        
        messagebox.showinfo("เสร็จสิ้น", message)
        
        # Reset UI
        self.image_label.configure(image="")
        self.progress_label.configure(text="")
        self.current_image = None

def main():
    root = tk.Tk()
    app = ImageClassifierApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()