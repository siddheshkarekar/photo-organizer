import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import threading
import json
import hashlib

# For EXIF data reading
try:
    from PIL import Image
    from PIL.ExifTags import TAGS
except ImportError:
    print("Installing Pillow...")
    os.system("pip install Pillow --break-system-packages")
    from PIL import Image
    from PIL.ExifTags import TAGS


class PhotoOrganizer:
    """Local photo organizer - no internet connection needed"""
    
    SUPPORTED_FORMATS = {
        # Image formats
        '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp',
        # Video formats
        '.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm', '.m4v',
        '.3gp', '.mts', '.m2ts', '.vob', '.ogv', '.ts', '.asf'
    }
    
    def __init__(self, root):
        self.root = root
        self.root.title("Photo Organizer (Local)")
        self.root.geometry("1000x950")  # Increased height for better layout
        self.root.resizable(True, True)
        
        self.source_folder = tk.StringVar()
        self.dest_folder = tk.StringVar()
        self.preview_data = {}
        self.folder_checks = {}
        self.processing = False
        self.preview_running = False  # Track if preview is already running
        
        # Feature 2: Duplicate tracking (flag only, don't skip)
        self.duplicate_hashes = {}
        self.duplicate_files = []
        self.file_duplicates = {}  # Maps hash to list of duplicate files
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        # Title
        title = tk.Label(self.root, text="📁 Local Photo Organizer", 
                        font=("Arial", 16, "bold"))
        title.pack(pady=10)
        
        # Folder selection frame - TWO COLUMNS
        folder_frame = tk.Frame(self.root)
        folder_frame.pack(fill="x", padx=10, pady=5)
        
        # LEFT - Source Folder
        source_frame = tk.Frame(folder_frame)
        source_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
        tk.Label(source_frame, text="Source Folder", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 5))
        tk.Entry(source_frame, textvariable=self.source_folder, width=40, state="readonly").pack(side="left", fill="x", expand=True, padx=(0, 5))
        tk.Button(source_frame, text="Browse", command=self.select_source, width=10).pack(side="left")
        
        # RIGHT - Destination Folder
        dest_frame = tk.Frame(folder_frame)
        dest_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))
        tk.Label(dest_frame, text="Destination Folder", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 5))
        tk.Entry(dest_frame, textvariable=self.dest_folder, width=40, state="readonly").pack(side="left", fill="x", expand=True, padx=(0, 5))
        tk.Button(dest_frame, text="Browse", command=self.select_destination, width=10).pack(side="left")
        
        # Options & Features - TWO COLUMN LAYOUT
        options_outer = ttk.LabelFrame(self.root, text="Options & Features", padding=10)
        options_outer.pack(fill="x", padx=10, pady=5)
        
        # LEFT COLUMN - Basic Options
        left_frame = tk.Frame(options_outer)
        left_frame.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(left_frame, text="Basic Options", font=("Arial", 10, "bold"), fg="#333").pack(anchor="w", pady=(0, 5))
        
        self.copy_files = tk.BooleanVar(value=True)
        tk.Checkbutton(left_frame, text="Copy files (uncheck to move)", 
                      variable=self.copy_files, wraplength=200, justify="left").pack(anchor="w", pady=2)
        
        self.create_subfolders = tk.BooleanVar(value=True)
        tk.Checkbutton(left_frame, text="Create date subfolders", 
                      variable=self.create_subfolders, wraplength=200, justify="left").pack(anchor="w", pady=2)
        
        self.min_images_per_day = tk.BooleanVar(value=False)
        tk.Checkbutton(left_frame, text="Group only if 5+ images", 
                      variable=self.min_images_per_day, wraplength=200, justify="left").pack(anchor="w", pady=2)
        
        # RIGHT COLUMN - Features (scrollable)
        right_frame = tk.Frame(options_outer)
        right_frame.pack(side="right", fill="both", expand=True, padx=5)
        
        tk.Label(right_frame, text="Features", font=("Arial", 10, "bold"), fg="#333").pack(anchor="w", pady=(0, 5))
        
        # Feature 1
        self.smart_event = tk.BooleanVar(value=False)
        tk.Checkbutton(right_frame, text="Smart Event Detection (Group consecutive dates)", 
                      variable=self.smart_event, wraplength=250, justify="left").pack(anchor="w", pady=2)
        
        # Feature 2
        self.detect_duplicates = tk.BooleanVar(value=False)
        tk.Checkbutton(right_frame, text="True Duplicate Detection (Exact identical file copies only)", 
                      variable=self.detect_duplicates, wraplength=250, justify="left").pack(anchor="w", pady=2)
        
        # Button frame with progress bar
        button_frame = tk.Frame(self.root)
        button_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Button(button_frame, text="📋 Preview Changes", command=self.preview_changes,
                 bg="#4CAF50", fg="white", padx=10, pady=5, font=("Arial", 10)).pack(side="left", padx=5)
        
        tk.Button(button_frame, text="🚀 Organize Photos", command=self.organize_photos,
                 bg="#2196F3", fg="white", padx=10, pady=5, font=("Arial", 10)).pack(side="left", padx=5)
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(button_frame, mode='determinate', length=300)
        self.progress_bar.pack(side="left", padx=10, fill="x", expand=True)
        
        self.progress_label = tk.Label(button_frame, text="", font=("Arial", 9), fg="#666", width=15)
        self.progress_label.pack(side="left", padx=5)
        
        # Preview area header with Select All (STICKY - stays at top)
        preview_header = tk.Frame(self.root)
        preview_header.pack(fill="x", padx=10, pady=(5, 0))
        
        self.select_all_var = tk.BooleanVar(value=True)
        
        def select_all():
            for check_var in self.folder_checks.values():
                check_var.set(self.select_all_var.get())
        
        tk.Checkbutton(preview_header, text="☑ Select All / Deselect All", 
                      variable=self.select_all_var, command=select_all,
                      font=("Arial", 10, "bold")).pack(anchor="w")
        
        # Preview area with selectable folders
        preview_frame = ttk.LabelFrame(self.root, text="Preview - Check folders to organize (uncheck to skip)", padding=10)
        preview_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Create canvas with scrollbar for better UX
        canvas = tk.Canvas(preview_frame, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(preview_frame, orient="vertical", command=canvas.yview)
        self.preview_scrollable = ttk.Frame(canvas)
        
        self.preview_scrollable.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.preview_scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Bind mousewheel for scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Store canvas for later use
        self.preview_canvas = canvas
        
        # Status bar
        self.status = tk.StringVar(value="Ready. Select folders to begin.")
        status_bar = tk.Label(self.root, textvariable=self.status, 
                             bg="#f0f0f0", anchor="w", padx=10)
        status_bar.pack(fill="x", side="bottom")
    
    def select_source(self):
        """Select source folder"""
        folder = filedialog.askdirectory(title="Select Source Folder with Photos")
        if folder:
            self.source_folder.set(folder)
            self.status.set(f"Source: {folder}")
    
    def select_destination(self):
        """Select destination folder"""
        folder = filedialog.askdirectory(title="Select Destination Folder")
        if folder:
            self.dest_folder.set(folder)
            self.status.set(f"Destination: {folder}")
    
    def get_photo_date(self, image_path):
        """Extract date from photo EXIF data"""
        try:
            image = Image.open(image_path)
            exif_data = image._getexif() if hasattr(image, '_getexif') else None
            
            if exif_data:
                for tag_id, value in exif_data.items():
                    tag_name = TAGS.get(tag_id, tag_id)
                    if tag_name == "DateTime":
                        # Format: "2024:01:15 14:30:45"
                        date_obj = datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
                        return date_obj
                    elif tag_name == "DateTimeOriginal":
                        date_obj = datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
                        return date_obj
        except Exception as e:
            pass
        
        # Fallback to file modification time
        try:
            mtime = os.path.getmtime(image_path)
            return datetime.fromtimestamp(mtime)
        except:
            return None
    
    def get_photo_location(self, image_path):
        """Location extraction disabled - feature removed"""
        return None
    
    def get_folder_name(self, date_obj, location=None):
        """Generate folder name from date only"""
        if not date_obj:
            return "NoDate"
        return date_obj.strftime("%Y%m%d")
    
    def calculate_file_hash(self, file_path):
        """Calculate SHA256 hash of file (Feature 2)"""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except:
            return None
    
    def count_duplicates_in_folder(self, files):
        """Count number of duplicate files in this folder"""
        if not self.detect_duplicates.get():
            return 0
        
        count = 0
        for file in files:
            if file in self.duplicate_files:
                count += 1
        return count
    
    def scan_photos(self):
        """Scan source folder for photos and videos"""
        source = self.source_folder.get()
        if not source or not os.path.isdir(source):
            messagebox.showerror("Error", "Please select a valid source folder")
            return []
        
        media_files = []
        for root, dirs, files in os.walk(source):
            for file in files:
                if Path(file).suffix.lower() in self.SUPPORTED_FORMATS:
                    media_files.append(os.path.join(root, file))
        
        return media_files
    
    def group_by_events(self, organization):
        """Group consecutive dates into events (Feature 1)"""
        if not self.smart_event.get():
            return organization
        
        # Extract dates from folder names
        date_folders = {}
        for folder_name in organization.keys():
            try:
                # Extract YYYYMMDD from folder name
                date_str = folder_name[:8]
                date_obj = datetime.strptime(date_str, "%Y%m%d")
                date_folders[date_obj] = folder_name
            except:
                pass
        
        if not date_folders:
            return organization
        
        # Group consecutive dates (within 4 days)
        sorted_dates = sorted(date_folders.keys())
        grouped = {}
        current_group = []
        
        for i, date in enumerate(sorted_dates):
            if not current_group:
                current_group = [date]
            else:
                # Check if within 4 days of last date
                if (date - current_group[-1]).days <= 4:
                    current_group.append(date)
                else:
                    # Create event folder for current group
                    if len(current_group) > 1:
                        event_name = f"{current_group[0].strftime('%Y%m%d')}-{current_group[-1].strftime('%Y%m%d')} (Multi-day Event)"
                        grouped[event_name] = []
                        for d in current_group:
                            grouped[event_name].extend(organization[date_folders[d]])
                    else:
                        grouped[date_folders[current_group[0]]] = organization[date_folders[current_group[0]]]
                    
                    current_group = [date]
        
        # Handle last group
        if current_group:
            if len(current_group) > 1:
                event_name = f"{current_group[0].strftime('%Y%m%d')}-{current_group[-1].strftime('%Y%m%d')} (Multi-day Event)"
                grouped[event_name] = []
                for d in current_group:
                    grouped[event_name].extend(organization[date_folders[d]])
            else:
                grouped[date_folders[current_group[0]]] = organization[date_folders[current_group[0]]]
        
        return grouped
    
        """Scan source folder for photos and videos"""
        source = self.source_folder.get()
        if not source or not os.path.isdir(source):
            messagebox.showerror("Error", "Please select a valid source folder")
            return []
        
        media_files = []
        for root, dirs, files in os.walk(source):
            for file in files:
                if Path(file).suffix.lower() in self.SUPPORTED_FORMATS:
                    media_files.append(os.path.join(root, file))
        
        return media_files
    
    def preview_changes(self):
        """Preview the organization changes (runs in background thread)"""
        if not self.source_folder.get():
            messagebox.showerror("Error", "Please select a source folder")
            return
        
        # Prevent multiple preview threads
        if self.preview_running:
            messagebox.showwarning("Already Running", "Preview is already running. Please wait...")
            return
        
        self.preview_running = True
        
        # Clear previous preview
        for widget in self.preview_scrollable.winfo_children():
            widget.destroy()
        self.folder_checks = {}
        
        self.status.set("Scanning and analyzing photos... (this may take a minute for large folders)")
        self.root.update()
        
        # Run preview in background thread to prevent freezing
        threading.Thread(target=self._preview_thread, daemon=True).start()
        
    def _preview_thread(self):
        """Background thread for preview analysis"""
        try:
            # Reset feature tracking
            self.duplicate_hashes = {}
            self.duplicate_files = []
            
            photos = self.scan_photos()
            
            if not photos:
                self.root.after(0, lambda: messagebox.showinfo("No Media Files", "No supported image or video files found in selected folder"))
                self.root.after(0, lambda: self.status.set("No media files found"))
                return
            
            # Organize by folders
            organization = {}
            self.file_duplicates = {}  # Track which files are duplicates for flagging only
            
            for idx, photo_path in enumerate(photos):
                # Feature 2: Track duplicates for FLAGGING only (don't skip)
                if self.detect_duplicates.get():
                    file_hash = self.calculate_file_hash(photo_path)
                    if file_hash:
                        if file_hash in self.duplicate_hashes:
                            self.duplicate_files.append(photo_path)
                            if file_hash not in self.file_duplicates:
                                self.file_duplicates[file_hash] = []
                            self.file_duplicates[file_hash].append(photo_path)
                        else:
                            self.duplicate_hashes[file_hash] = photo_path
                
                date_obj = self.get_photo_date(photo_path)
                location = self.get_photo_location(photo_path)
                
                # Generate folder name
                folder_name = self.get_folder_name(date_obj, location)
                
                if folder_name not in organization:
                    organization[folder_name] = []
                
                organization[folder_name].append(photo_path)
                
                # Update progress bar
                progress = int((idx + 1) / len(photos) * 100)
                self.root.after(0, lambda p=progress, i=idx+1, t=len(photos): (
                    self.progress_bar.config(value=p),
                    self.progress_label.config(text=f"{i}/{t}")
                ))
            
            # Feature 1: Smart event detection
            organization = self.group_by_events(organization)
            
            # Apply 5+ images filter if enabled
            if self.min_images_per_day.get():
                organization = {folder: files for folder, files in organization.items() 
                              if len(files) >= 5}
            
            # Store the organization data
            self.preview_data = organization
            
            # Clear previous checkboxes
            for widget in self.preview_scrollable.winfo_children():
                widget.destroy()
            self.folder_checks = {}
            
            # Create Select All checkbox frame - REMOVED (now in main UI, stays sticky at top)
            
            # Create header with feature information
            header_text = f"Found {len(photos)} media files • {len(organization)} folders"
            
            feature_info = []
            if self.detect_duplicates.get() and self.duplicate_files:
                feature_info.append(f"⚠️ {len(self.duplicate_files)} duplicate copies flagged (all will be organized)")
            if self.smart_event.get():
                feature_info.append("✨ Smart events enabled")
            
            if feature_info:
                header_text += f" | {', '.join(feature_info)}"
            
            header = tk.Label(self.preview_scrollable, text=header_text, 
                             font=("Arial", 11, "bold"), fg="#2196F3")
            header.pack(anchor="w", padx=10, pady=10)
            
            # Create checkboxes for each folder - FOUR COLUMN LAYOUT
            total_size = 0
            sorted_folders = sorted(organization.keys())
            
            # Create container for 4-column layout
            folders_container = tk.Frame(self.preview_scrollable)
            folders_container.pack(fill="both", expand=True, padx=10, pady=5)
            
            # Create four columns
            col1 = tk.Frame(folders_container)
            col1.pack(side="left", fill="both", expand=True, padx=(0, 2))
            
            col2 = tk.Frame(folders_container)
            col2.pack(side="left", fill="both", expand=True, padx=(2, 2))
            
            col3 = tk.Frame(folders_container)
            col3.pack(side="left", fill="both", expand=True, padx=(2, 2))
            
            col4 = tk.Frame(folders_container)
            col4.pack(side="left", fill="both", expand=True, padx=(2, 0))
            
            for idx, folder_name in enumerate(sorted_folders):
                files = organization[folder_name]
                folder_size = sum(os.path.getsize(f) for f in files if os.path.exists(f))
                total_size += folder_size
                size_mb = folder_size / (1024 * 1024)
                
                # Create checkbox variable
                check_var = tk.BooleanVar(value=True)
                self.folder_checks[folder_name] = check_var
                
                # Determine which column this folder goes to (0-3)
                column_index = idx % 4
                columns = [col1, col2, col3, col4]
                current_column = columns[column_index]
                
                # Create frame for this folder
                folder_frame = tk.Frame(current_column, bg="#f9f9f9", relief="solid", bd=1)
                folder_frame.pack(fill="x", pady=5)
                
                # Checkbox and folder info with duplicate flag
                info_frame = tk.Frame(folder_frame, bg="#f9f9f9")
                info_frame.pack(fill="x", padx=5, pady=5)
                
                # Add duplicate flag with count if needed (exact identical copies only)
                duplicate_count = self.count_duplicates_in_folder(files)
                duplicate_flag = f" ⚠️ [{duplicate_count} exact duplicates]" if duplicate_count > 0 else ""
                
                checkbox = tk.Checkbutton(info_frame, text=f"📁 {folder_name}{duplicate_flag}", 
                                         variable=check_var, font=("Arial", 8, "bold"),
                                         bg="#f9f9f9", activebackground="#f9f9f9", wraplength=150, justify="left")
                checkbox.pack(anchor="w", side="left")
                
                details = tk.Label(info_frame, text=f"{len(files)} files • {size_mb:.2f} MB", 
                                 font=("Arial", 8), fg="#666", bg="#f9f9f9")
                details.pack(anchor="w", padx=10)
                
                # Show sample files
                files_frame = tk.Frame(folder_frame, bg="#f9f9f9")
                files_frame.pack(fill="x", padx=20, pady=0)
                
                for file in files[:2]:  # Show first 2 files (compact for 3 columns)
                    file_label = tk.Label(files_frame, text=f"  └─ {os.path.basename(file)}", 
                                        font=("Arial", 8), fg="#999", bg="#f9f9f9")
                    file_label.pack(anchor="w")
                
                if len(files) > 2:
                    more_label = tk.Label(files_frame, text=f"  ... and {len(files) - 2} more files", 
                                        font=("Arial", 8, "italic"), fg="#999", bg="#f9f9f9")
                    more_label.pack(anchor="w")
            
            # Footer with totals
            footer_frame = tk.Frame(self.preview_scrollable, bg="white")
            footer_frame.pack(fill="x", padx=10, pady=10)
            
            total_mb = total_size / (1024 * 1024)
            footer_text = f"Total: {len(photos)} media files • {total_mb:.2f} MB • {len(organization)} folders"
            
            if self.min_images_per_day.get():
                footer_text += " (showing only folders with 5+ files)"
            
            footer = tk.Label(footer_frame, text=footer_text, 
                             font=("Arial", 10), fg="#333")
            footer.pack(anchor="w")
            
            self.root.after(0, lambda: self.status.set(f"Preview ready: Check/uncheck folders to select which to organize"))
            self.root.after(0, lambda: setattr(self, 'preview_running', False))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Preview failed: {e}"))
            self.root.after(0, lambda: self.status.set("Preview failed"))
            self.root.after(0, lambda: setattr(self, 'preview_running', False))
    
    def organize_photos(self):
        """Organize photos into folders"""
        if not self.source_folder.get() or not self.dest_folder.get():
            messagebox.showerror("Error", "Please select both source and destination folders")
            return
        
        if not self.folder_checks:
            messagebox.showerror("Error", "Please click 'Preview Changes' first to select folders")
            return
        
        # Count selected folders
        selected_count = sum(1 for check_var in self.folder_checks.values() if check_var.get())
        
        if selected_count == 0:
            messagebox.showerror("No Selection", "Please check at least one folder to organize")
            return
        
        if self.processing:
            messagebox.showwarning("Processing", "Organization already in progress")
            return
        
        # Confirm action
        result = messagebox.askyesno("Confirm Organization", 
            f"Ready to organize {selected_count} selected folder(s)\n\n" +
            ("Files will be COPIED (originals kept)\n" if self.copy_files.get() else "Files will be MOVED\n") +
            f"Destination: {self.dest_folder.get()}\n\n" +
            "Continue?")
        
        if not result:
            return
        
        self.processing = True
        threading.Thread(target=self._organize_thread, daemon=True).start()
    
    def _organize_thread(self):
        """Run organization in separate thread - only for selected folders"""
        try:
            dest = self.dest_folder.get()
            
            # Get only checked folders
            selected_folders = {folder: files for folder, files in self.preview_data.items() 
                              if self.folder_checks.get(folder, tk.BooleanVar()).get()}
            
            if not selected_folders:
                self.root.after(0, lambda: messagebox.showwarning("No Selection", "Please check at least one folder to organize"))
                self.processing = False
                return
            
            total_photos = sum(len(files) for files in selected_folders.values())
            
            # Process selected photos
            success_count = 0
            error_count = 0
            processed = 0
            
            for folder_name, files in selected_folders.items():
                for photo_path in files:
                    try:
                        # Create destination folder
                        dest_folder = os.path.join(dest, folder_name)
                        os.makedirs(dest_folder, exist_ok=True)
                        
                        # Copy or move file
                        dest_file = os.path.join(dest_folder, os.path.basename(photo_path))
                        
                        if self.copy_files.get():
                            shutil.copy2(photo_path, dest_file)
                        else:
                            shutil.move(photo_path, dest_file)
                        
                        success_count += 1
                        
                    except Exception as e:
                        error_count += 1
                        print(f"Error processing {photo_path}: {e}")
                    
                    processed += 1
                    # Update status
                    progress = f"Processing: {processed}/{total_photos} ({success_count} success, {error_count} errors)"
                    self.root.after(0, lambda p=progress: self.status.set(p))
            
            # Show completion message
            message = f"✅ Organization Complete!\n\nProcessed: {processed}\nSuccessful: {success_count}\nErrors: {error_count}"
            self.root.after(0, lambda: messagebox.showinfo("Done", message))
            self.root.after(0, lambda: self.status.set(message))
            
            # Clear preview and reset
            self.root.after(0, self._clear_preview)
            self.root.after(0, lambda: self.progress_bar.config(value=0))
            self.root.after(0, lambda: self.progress_label.config(text=""))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Organization failed: {e}"))
        finally:
            self.processing = False
    
    def _clear_preview(self):
        """Clear preview pane to prevent accidental re-organization"""
        for widget in self.preview_scrollable.winfo_children():
            widget.destroy()
        self.folder_checks = {}
        self.select_all_var.set(True)
        self.status.set("Preview cleared. Select source folder and click Preview to continue.")


if __name__ == "__main__":
    root = tk.Tk()
    app = PhotoOrganizer(root)
    root.mainloop()
