import os
import sys
import shutil
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import traceback

# ═══════════════════════════════════════════════════════════════════════════
# CONSTANTS & CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════

# Paths dynamically based on this script's location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# lib\AFSPacker contains AFSPacker.exe
AFSPACKER = os.path.join(SCRIPT_DIR, "lib", "AFSPacker.exe")
# lib\RainbowCLI contains RainbowCLI.exe
RAINBOW_CLI = os.path.join(SCRIPT_DIR, "lib", "RainbowCLI.exe")

TIM2_MAGIC = b'TIM2'

# Translation filter based on Guide (List of Graphics.txt)
TRANSLATION_FILTER = {
    "ADV": {
        0: [1, 2],
        1: [1],
        2: [1, 2, 3],
        4: [1, 2, 3],
        5: [1],
        6: [1],
        7: [1],
        32: [1]
    },
    "ITEM1": {
        145: [1, 2, 3, 4, 5]
    },
    "ITEM2": {
        145: [1, 2, 3, 4, 5]
    },
    "MRY": {},
    "MRY1": {},
    "MRY2": {},
    "MRY": {},
    "MRY1": {},
    "MRY2": {},
    "SYSTEM": {
        1: [1, 2, 3, 4, 5],
        2: [1, 2, 3]
    }
}

for i in range(146, 160):
    TRANSLATION_FILTER["ITEM1"][i] = [1]
    TRANSLATION_FILTER["ITEM2"][i] = [1]

for i in range(0, 68):
    TRANSLATION_FILTER["MRY"][i] = [1]
    TRANSLATION_FILTER["MRY1"][i] = [1]
    TRANSLATION_FILTER["MRY2"][i] = [1]

def normalize_afs_name(name):
    name = name.upper().replace(".AFS", "")
    if name.startswith("ADV"): return "ADV"
    if name.startswith("ITEM1"): return "ITEM1"
    if name.startswith("ITEM2"): return "ITEM2"
    if name.startswith("MRY"): return "MRY"
    if name.startswith("SYSTEM"): return "SYSTEM"
    return name


# ═══════════════════════════════════════════════════════════════════════════
# PARSER LOGIC
# ═══════════════════════════════════════════════════════════════════════════

def find_tim2_positions(data):
    positions = []
    pos = 0
    while True:
        idx = data.find(TIM2_MAGIC, pos)
        if idx == -1:
            break
        positions.append(idx)
        pos = idx + 4
    return positions

def parse_textures(data):
    positions = find_tim2_positions(data)
    if not positions: return []

    start_idx = 0
    if len(positions) >= 2 and (positions[1] - positions[0]) < 50:
        start_idx = 1

    usable = positions[start_idx:]
    textures = []
    i = 0
    while i < len(usable):
        tex_start = usable[i]
        if i + 1 < len(usable):
            tex_end = usable[i + 1]
            i += 2
        else:
            tex_end = len(data)
            i += 1
        textures.append({
            'index': len(textures) + 1,
            'offset': tex_start,
            'size': tex_end - tex_start,
        })
    return textures

# ═══════════════════════════════════════════════════════════════════════════
# GUI APP
# ═══════════════════════════════════════════════════════════════════════════

class PipelineApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RECVX - Texture Tool")
        self.geometry("800x650")
        
        self.log_text = None
        self._build_ui()

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.tab_ext = ttk.Frame(nb)
        self.tab_rep = ttk.Frame(nb)
        self.tab_fix = ttk.Frame(nb)
        self.tab_abt = ttk.Frame(nb)
        
        nb.add(self.tab_ext, text="  EXTRACT (AFS -> PNG)  ")
        nb.add(self.tab_rep, text="  REPACK (PNG -> AFS)   ")
        nb.add(self.tab_fix, text="  TM2 HEADER FIX  ")
        nb.add(self.tab_abt, text="  ABOUT / CREDITS  ")
        
        self._build_extract_tab()
        self._build_repack_tab()
        self._build_fix_tab()
        self._build_about_tab()
        
        log_frame = ttk.LabelFrame(self, text="Log Output")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.log_text = tk.Text(log_frame, height=12, state=tk.DISABLED, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        scroll.pack(fill=tk.Y, side=tk.RIGHT)
        self.log_text.config(yscrollcommand=scroll.set)

    def log(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.update_idletasks()

    def _browse_dir(self, entry):
        d = filedialog.askdirectory()
        if d:
            entry.delete(0, tk.END)
            entry.insert(0, d)
            
    def _browse_file(self, entry, ext="*.*"):
        f = filedialog.askopenfilename(filetypes=[("Files", ext)])
        if f:
            entry.delete(0, tk.END)
            entry.insert(0, f)

    # ════════════════ EXTRACT TAB ════════════════
    def _build_extract_tab(self):
        f = self.tab_ext
        
        ttk.Label(f, text="Source AFS Folder (Contains original AFS files):").pack(anchor=tk.W, padx=10, pady=(10,0))
        f1 = ttk.Frame(f)
        f1.pack(fill=tk.X, padx=10, pady=2)
        self.ext_src = ttk.Entry(f1)
        self.ext_src.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(f1, text="Browse", command=lambda: self._browse_dir(self.ext_src)).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(f, text="Output Directory (Where PNGs will be placed):").pack(anchor=tk.W, padx=10, pady=(10,0))
        f2 = ttk.Frame(f)
        f2.pack(fill=tk.X, padx=10, pady=2)
        self.ext_dst = ttk.Entry(f2)
        self.ext_dst.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(f2, text="Browse", command=lambda: self._browse_dir(self.ext_dst)).pack(side=tk.LEFT, padx=5)
        
        self.ext_mode = tk.StringVar(value="translation")
        f3 = ttk.LabelFrame(f, text="Extraction Mode")
        f3.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Radiobutton(f3, text="Translation Only (Extracts only the textures that need translation for translation projects)", 
                        variable=self.ext_mode, value="translation").pack(anchor=tk.W, padx=10, pady=2)
        ttk.Radiobutton(f3, text="Extract ALL Textures in ALL AFS files (Takes a long time)", 
                        variable=self.ext_mode, value="all").pack(anchor=tk.W, padx=10, pady=2)
                        
        ttk.Button(f, text="START EXTRACTION", command=self.do_extract).pack(pady=15)

    def do_extract(self):
        src_dir = self.ext_src.get()
        dst_dir = self.ext_dst.get()
        mode = self.ext_mode.get()
        
        if not src_dir or not dst_dir:
            messagebox.showwarning("Warning", "Select input and output directories.")
            return
            
        if not os.path.exists(AFSPACKER):
            messagebox.showerror("Error", f"Executable missing: {AFSPACKER}")
            return
            
        if not os.path.exists(RAINBOW_CLI):
            messagebox.showerror("Error", f"Executable missing: {RAINBOW_CLI}")
            return
            
        threading.Thread(target=self._run_extract, args=(src_dir, dst_dir, mode), daemon=True).start()

    def _run_extract(self, src_dir, dst_dir, mode):
        try:
            self.log(f"--- STARTING EXTRACTION ({mode.upper()} MODE) ---")
            
            afs_files = [f for f in os.listdir(src_dir) if f.upper().endswith(".AFS")]
            if not afs_files:
                self.log("ERROR: No .AFS files found in source folder.")
                return

            extracted_count = 0
            for afs in afs_files:
                if "rdx" in afs.lower():
                    self.log(f"Skipping {afs} (RDX files are edited manually)...")
                    continue
                    
                afs_norm = normalize_afs_name(afs)
                if mode == "translation" and afs_norm not in TRANSLATION_FILTER:
                    self.log(f"Skipping {afs} (not in Translation Filter)...")
                    continue
                    
                self.log(f"Processing {afs}...")
                
                afs_path = os.path.join(src_dir, afs)
                work_afs_dir = os.path.join(dst_dir, "WORK", afs)
                png_out_dir = os.path.join(dst_dir, "PNGs_To_Edit", afs)
                
                os.makedirs(work_afs_dir, exist_ok=True)
                os.makedirs(png_out_dir, exist_ok=True)
                
                # Step 1: AFSPacker Extract
                self.log(f"  Unpacking AFS... ({afs_path})")
                
                res = subprocess.run([AFSPACKER, "-e", afs_path, work_afs_dir], capture_output=True, text=True, creationflags=0x08000000)
                if res.returncode != 0:
                    self.log(f"  ERROR AFSPacker: {res.stderr}")
                    continue
                    
                # Step 2: Parse UNKs and Extract TM2 -> PNG
                unks = sorted([f for f in os.listdir(work_afs_dir) if '.' not in f or f.endswith('.unk')])
                if not unks:
                    self.log(f"  No entries extracted by AFSPacker from {afs}.")
                    
                for unk_file in unks:
                    unk_str = unk_file.split('.')[0] # e.g. "00000000"
                    try:
                        unk_idx = int(unk_str)
                    except ValueError:
                        continue # Not a valid AFSPacker extract maybe?
                    
                    # Filter check
                    allowed_textures = None
                    if mode == "translation":
                        if afs_norm in TRANSLATION_FILTER and unk_idx in TRANSLATION_FILTER[afs_norm]:
                            allowed_textures = TRANSLATION_FILTER[afs_norm][unk_idx]
                        else:
                            continue # Skip this UNK
                            
                    unk_path = os.path.join(work_afs_dir, unk_file)
                    with open(unk_path, "rb") as f:
                        data = f.read()
                        
                    textures = parse_textures(data)
                    for tex in textures:
                        idx = tex["index"]
                        if allowed_textures is not None and idx not in allowed_textures:
                            continue
                            
                        # Extract TM2
                        tm2_data = data[tex["offset"]:tex["offset"] + tex["size"]]
                        
                        # Validate there's actual data
                        if not tm2_data or len(tm2_data) < 48:
                            self.log(f"    WARNING: Texture {idx} in {unk_str} is invalid/empty. Skipping.")
                            continue
                            
                        tm2_name = f"{unk_str}_TEX{idx:02d}.tm2"
                        tm2_path = os.path.join(work_afs_dir, tm2_name)
                        
                        self.log(f"    Extracting {tm2_name} ({len(tm2_data)} bytes)")
                        with open(tm2_path, "wb") as f:
                            f.write(tm2_data)
                            
                        # Convert to PNG using RainbowCLI
                        self.log(f"      Converting -> PNG")
                        r_res = subprocess.run([RAINBOW_CLI, "export", tm2_path, png_out_dir], capture_output=True, text=True, creationflags=0x08000000)
                        if r_res.returncode != 0:
                            self.log(f"      ERROR RainbowCLI: {r_res.stdout}\n{r_res.stderr}")
                        else:
                            extracted_count += 1

            self.log(f"--- EXTRACTION COMPLETE ({extracted_count} textures extracted) ---")
            messagebox.showinfo("Done", f"Extraction finished!\n\nAll PNGs are in:\n{os.path.join(dst_dir, 'PNGs_To_Edit')}\n\nYou can now edit the PNGs.")
        except Exception as e:
            self.log("CRITICAL ERROR:")
            self.log(traceback.format_exc())
            messagebox.showerror("Error", f"Pipeline crashed:\n{e}")

    # ════════════════ REPACK TAB ════════════════
    def _build_repack_tab(self):
        f = self.tab_rep
        
        ttk.Label(f, text="Original Work Directory (Base output dir selected in extract step):").pack(anchor=tk.W, padx=10, pady=(10,0))
        f1 = ttk.Frame(f)
        f1.pack(fill=tk.X, padx=10, pady=2)
        self.rep_work = ttk.Entry(f1)
        self.rep_work.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(f1, text="Browse", command=lambda: self._browse_dir(self.rep_work)).pack(side=tk.LEFT, padx=5)

        ttk.Label(f, text="Final Output Directory (Where repacked AFS will be saved):").pack(anchor=tk.W, padx=10, pady=(10,0))
        f2 = ttk.Frame(f)
        f2.pack(fill=tk.X, padx=10, pady=2)
        self.rep_dst = ttk.Entry(f2)
        self.rep_dst.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(f2, text="Browse", command=lambda: self._browse_dir(self.rep_dst)).pack(side=tk.LEFT, padx=5)
                
        ttk.Button(f, text="START REPACK", command=self.do_repack).pack(pady=15)

    def do_repack(self):
        work_base = self.rep_work.get()
        dst_dir = self.rep_dst.get()
        
        if not work_base or not dst_dir:
            messagebox.showwarning("Warning", "Select directories.")
            return
            
        png_base = os.path.join(work_base, "PNGs_To_Edit")
        work_afs_base = os.path.join(work_base, "WORK")
        
        if not os.path.exists(png_base) or not os.path.exists(work_afs_base):
            messagebox.showwarning("Error", "Invalid work directory. It must contain 'PNGs_To_Edit' and 'WORK' folders.")
            return
            
        if not os.path.exists(AFSPACKER):
            messagebox.showerror("Error", f"Executable missing: {AFSPACKER}")
            return
            
        if not os.path.exists(RAINBOW_CLI):
            messagebox.showerror("Error", f"Executable missing: {RAINBOW_CLI}")
            return

        threading.Thread(target=self._run_repack, args=(png_base, work_afs_base, dst_dir), daemon=True).start()

    def _run_repack(self, png_base, work_afs_base, dst_dir):
        try:
            self.log(f"--- STARTING REPACK PIPELINE ---")
            os.makedirs(dst_dir, exist_ok=True)
            
            afs_folders = os.listdir(png_base)
            for afs_dir in afs_folders:
                self.log(f"Processing AFS: {afs_dir}...")
                
                p_dir = os.path.join(png_base, afs_dir)
                w_dir = os.path.join(work_afs_base, afs_dir)
                
                if not os.path.exists(w_dir):
                    self.log(f"  Missing WORK directory for {afs_dir}, skipping.")
                    continue
                    
                xml_files = [f for f in os.listdir(p_dir) if f.endswith(".xml")]
                modifications = {} # unk_name (str) -> { index: new_tm2_data }
                
                for xml in xml_files:
                    base_name = xml[:-4] # e.g. "00000000_TEX01"
                    try:
                        unk_name, tex_part = base_name.split("_TEX")
                        tex_idx = int(tex_part)
                    except:
                        continue
                        
                    xml_path = os.path.join(p_dir, xml)
                    orig_tm2_path = os.path.join(w_dir, base_name + ".tm2")
                    new_tm2_path = os.path.join(p_dir, base_name + "_new.tm2")
                    
                    self.log(f"    Rebuilding TM2: {base_name}")
                    res = subprocess.run([RAINBOW_CLI, "import", xml_path, new_tm2_path], capture_output=True, text=True, creationflags=0x08000000)
                    if res.returncode != 0 or not os.path.exists(new_tm2_path):
                        self.log(f"      ERROR RainbowCLI: {res.stdout}\n{res.stderr}")
                        continue
                        
                    with open(orig_tm2_path, "rb") as f:
                        orig_hdr = f.read(48)
                    with open(new_tm2_path, "rb") as f:
                        new_data = f.read()
                        
                    fixed_data = orig_hdr + new_data[48:]
                    
                    if unk_name not in modifications:
                        modifications[unk_name] = {}
                    modifications[unk_name][tex_idx] = fixed_data
                    
                for unk_name, mods in modifications.items():
                    self.log(f"    Patching UNK: {unk_name}")
                    unk_path = os.path.join(w_dir, unk_name)
                    
                    with open(unk_path, "rb") as f:
                        unk_data = f.read()
                        
                    textures = parse_textures(unk_data)
                    new_unk_data = bytearray(unk_data)
                    patch_offset_delta = 0
                    
                    # Store original pointer table
                    first_ptr_raw = None
                    if len(unk_data) >= 4:
                        import struct
                        first_ptr_raw = struct.unpack("<I", unk_data[0:4])[0]
                    
                    for tex in textures:
                        idx = tex["index"]
                        if idx in mods:
                            old_size = tex["size"]
                            new_tm2 = mods[idx]
                            new_size = len(new_tm2)
                            
                            start = tex["offset"] + patch_offset_delta
                            end = start + old_size
                            
                            # If the new TM2 is smaller, it's safer to pad it to the original size
                            # so we don't accidentally rip out trailing padding that the engine expects.
                            if new_size < old_size:
                                # Pad with the original bytes from the end of the old block!
                                diff = old_size - new_size
                                new_tm2 = new_tm2 + new_unk_data[start + new_size : end]
                                new_size = len(new_tm2) # Now equals old_size
                            
                            new_unk_data = new_unk_data[:start] + new_tm2 + new_unk_data[end:]
                            patch_offset_delta += (new_size - old_size)
                            self.log(f"      -> Injected texture {idx} (Size diff: {new_size - old_size:+} bytes, final delta: {patch_offset_delta})")
                            
                    # Update UNK Pointer Table if anything was shifted
                    if patch_offset_delta != 0 and first_ptr_raw is not None and first_ptr_raw > 0 and (first_ptr_raw % 4) == 0 and first_ptr_raw <= len(unk_data):
                        import struct
                        self.log(f"      -> Shifting UNK Header Pointers...")
                        # Iterate through header pointers (upto first_ptr_raw)
                        # We must update pointers pointing to anything that was shifted!
                        # However, since we might have applied multiple shifts consecutively,
                        # it's better to just check which texture corresponds to which pointer.
                        # Actually, a simple approach: if we know the final delta, we can't just apply it linearly to all.
                        # Let's apply deltas incrementally inside the loop instead if possible, 
                        # or just apply the final delta to all pointers that are AFTER the LAST texture we modified?
                        # Because we process textures in order (left to right), the `patch_offset_delta` 
                        # at the end represents the shift for data after the *last* modified texture.
                        
                        # Better approach: We should apply pointer fixing dynamically per modified texture!
                    
                    if patch_offset_delta != 0:
                        # Let's rebuild the pointers exactly. We parse original pointers.
                        # For each pointer, find if it was pushed right.
                        import struct
                        for ptr_idx in range(0, first_ptr_raw, 4):
                            old_ptr = struct.unpack("<I", unk_data[ptr_idx:ptr_idx+4])[0]
                            if old_ptr == 0: continue
                            
                            # Calculate exactly how much this specific pointer was shifted
                            # It shifts by the sum of deltas of all textures that appear BEFORE this pointer.
                            shift_for_this_ptr = 0
                            for tex in textures:
                                if tex["index"] in mods:
                                    orig_tex_start = tex["offset"]
                                    orig_tex_size = tex["size"]
                                    # size of the new_tm2 that replaced this texture
                                    actual_new_tm2 = mods[tex["index"]]
                                    actual_new_size = len(actual_new_tm2)
                                    if actual_new_size < orig_tex_size:
                                        actual_new_size = orig_tex_size # We padded it above
                                    
                                    # If the texture was BEFORE the pointer, the pointer must be shifted.
                                    if orig_tex_start < old_ptr:
                                        shift_for_this_ptr += (actual_new_size - orig_tex_size)
                                        
                            if shift_for_this_ptr != 0:
                                new_ptr = old_ptr + shift_for_this_ptr
                                new_unk_data[ptr_idx:ptr_idx+4] = struct.pack("<I", new_ptr)
                                self.log(f"        * Pointer at 0x{ptr_idx:02X}: 0x{old_ptr:04X} -> 0x{new_ptr:04X}")

                    with open(unk_path, "wb") as f:
                        f.write(new_unk_data)
                        
                self.log(f"  Repacking {afs_dir}...")
                out_afs_path = os.path.join(dst_dir, afs_dir)
                res = subprocess.run([AFSPACKER, "-c", w_dir, out_afs_path], capture_output=True, text=True, creationflags=0x08000000)
                if res.returncode != 0:
                    self.log(f"  ERROR AFSPacker: {res.stderr}")
                else:
                    self.log(f"  ✓ Saved to: {out_afs_path}")

            self.log("--- REPACK COMPLETE ---")
            messagebox.showinfo("Done", f"Repack finished!\n\nFind your compiled .AFS files in:\n{dst_dir}")
        except Exception as e:
            self.log("CRITICAL ERROR IN PIPELINE:")
            self.log(traceback.format_exc())
            messagebox.showerror("Error", f"Pipeline crashed:\n{e}")

    # ════════════════ TM2 FIX TAB ════════════════
    def _build_fix_tab(self):
        f = self.tab_fix
        
        ttk.Label(f, text="Original TM2 File (The unmodified native game file):").pack(anchor=tk.W, padx=10, pady=(10,0))
        f1 = ttk.Frame(f)
        f1.pack(fill=tk.X, padx=10, pady=2)
        self.fix_orig = ttk.Entry(f1)
        self.fix_orig.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(f1, text="Browse", command=lambda: self._browse_file(self.fix_orig, "*.tm2")).pack(side=tk.LEFT, padx=5)

        ttk.Label(f, text="Edited TM2 File (The newly converted file missing the RCVX header):").pack(anchor=tk.W, padx=10, pady=(10,0))
        f2 = ttk.Frame(f)
        f2.pack(fill=tk.X, padx=10, pady=2)
        self.fix_new = ttk.Entry(f2)
        self.fix_new.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(f2, text="Browse", command=lambda: self._browse_file(self.fix_new, "*.tm2")).pack(side=tk.LEFT, padx=5)
                
        ttk.Button(f, text="FIX TM2 HEADER", command=self.do_fix_tm2).pack(pady=15)
        
        desc = "Note: RE:CVX TM2 files use a proprietary 48-byte header.\nWhen using external programs like Rainbow standalone to convert PNG back to TM2,\ntraditional headers are generated instead. This utility transplants the correct\ngame header from the unedited original directly into your edited file."
        ttk.Label(f, text=desc, justify=tk.CENTER, foreground="grey").pack(pady=20)

    def do_fix_tm2(self):
        orig_path = self.fix_orig.get()
        new_path = self.fix_new.get()
        
        if not orig_path or not new_path:
            messagebox.showwarning("Warning", "Please select both the Original and Edited TM2 files.")
            return
            
        try:
            with open(orig_path, "rb") as f:
                orig_hdr = f.read(48)
                
            if len(orig_hdr) < 48:
                messagebox.showerror("Error", "Original file is too small to contain a valid header.")
                return
                
            with open(new_path, "rb") as f:
                new_data = f.read()
                
            fixed_data = orig_hdr + new_data[48:]
            
            with open(new_path, "wb") as f:
                f.write(fixed_data)
                
            self.log(f"TM2 Header successfully transplanted into: {os.path.basename(new_path)}")
            messagebox.showinfo("Success", "The 48-byte header was successfully copied to your edited TM2 file!\nIt is now ready for injection.")
            
        except Exception as e:
            self.log("ERROR IN TM2 FIX:")
            self.log(traceback.format_exc())
            messagebox.showerror("Error", f"Failed to fix TM2:\n{e}")

    # ════════════════ ABOUT TAB ════════════════
    def _build_about_tab(self):
        import webbrowser
        f = self.tab_abt
        
        def open_url(url):
            webbrowser.open_new(url)
            
        # Tool Title
        header = ttk.Label(f, text="Resident Evil: Code Veronica X\nTexture Tool", font=("Arial", 16, "bold"), justify=tk.CENTER)
        header.pack(pady=(25, 10))
        
        # Version
        version = ttk.Label(f, text="Version: 1.0.0", font=("Arial", 11))
        version.pack(pady=5)
        
        # Author / Credits (Clickable)
        author = ttk.Label(f, text="Created by: dörtkoldantaciz", font=("Arial", 12, "italic"), foreground="blue", cursor="hand2")
        author.pack(pady=5)
        author.bind("<Button-1>", lambda e: open_url("https://github.com/dortkoldantaciz"))
        
        # Additional Description
        desc_text = "This tool perfectly extracts and repacks AFS and UNK textures keeping offset pointers perfectly aligned.\nIdeal for fan translation groups and modders.\n\nPowered by:"
        desc = ttk.Label(f, text=desc_text, justify=tk.CENTER)
        desc.pack(pady=(10, 5))
        
        # Powred by Links
        link_frame = ttk.Frame(f)
        link_frame.pack(pady=(0, 10))
        
        l1 = ttk.Label(link_frame, text="AFSPacker", foreground="blue", cursor="hand2", font=("Arial", 10, "underline"))
        l1.pack(side=tk.LEFT, padx=10)
        l1.bind("<Button-1>", lambda e: open_url("https://github.com/MaikelChan/AFSPacker"))
        
        l2 = ttk.Label(link_frame, text="RainbowCLI", foreground="blue", cursor="hand2", font=("Arial", 10, "underline"))
        l2.pack(side=tk.LEFT, padx=10)
        l2.bind("<Button-1>", lambda e: open_url("https://github.com/Brolisb/Rainbow"))
        
        # Text Editor Recommendation
        ttk.Label(f, text="Text tool for translation projects:").pack(pady=(5, 0))
        l3 = ttk.Label(f, text="RECV Editor by MaikelChan", foreground="blue", cursor="hand2", font=("Arial", 10, "underline"))
        l3.pack(pady=(0, 15))
        l3.bind("<Button-1>", lambda e: open_url("https://github.com/MaikelChan/RECV_Editor"))
        
        # Official Repo Link
        repo_lbl = ttk.Label(f, text="Official Repository: RECVX-Texture-Tool", foreground="blue", cursor="hand2", font=("Arial", 12, "bold", "underline"))
        repo_lbl.pack(pady=5)
        repo_lbl.bind("<Button-1>", lambda e: open_url("https://github.com/dortkoldantaciz/RECVX-Texture-Tool"))

if __name__ == "__main__":
    app = PipelineApp()
    app.mainloop()
