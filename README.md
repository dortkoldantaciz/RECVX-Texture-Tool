# Resident Evil: Code Veronica X Texture Tool

A fully automated, region-agnostic Texture Extractor & Repacker designed specifically for Resident Evil: Code Veronica X. 

Modifying textures inside `RE: CVX` has previously required manual hex-editing and fixing 48-byte headers to avoid game crashes. This tool processes the underlying `.AFS`, `.UNK` wrappers, and `.TM2` formats to seamlessly extract editable `.PNG` files. Then, upon repack, it correctly handles pointer shifts, header rebuilding, and padding adjustments within the game's internal file tables.

---

## Key Features

* **Automated Extraction:** Unpacks `.AFS` archives -> extracts `.UNK` chunks -> isolates `.TM2` headers -> exports `.PNG` files.
* **Flawless Repacking:** Injects modified `.PNG`s directly back to `.TM2`. It restores the game's strict 48-byte image headers without manual hex-editing.
* **Dynamic Pointer Patching:** Automatically manages the `.UNK` Table of Contents (TOC). If your edited texture is smaller or larger than the original, the tool recalculates pointer shifts ensuring the game engine loads the graphics flawlessly.
* **Translation Filter Engine:** Features an internal filter matching the "List of Graphics" documentation to only extract graphics related to translations.
* **TM2 Header Fixer:** A standalone tool to fix manually compiled `.TM2` images (such as RDX textures) allowing them to safely function in the engine.

---

## Usage Instructions

1. **Extract Mode:**
   - Launch `RECVX_Texture_Tool.pyw`. Ensure you have Python installed.
   - Point the app to your folder containing your `.AFS` archives.
   - Choose your Output Directory and press **Start**.
   - Once completed, find your editable `.PNG` layers inside the populated `PNGs_To_Edit` folder.
   
2. **Repack Mode:**
   - Edit your images inside `PNGs_To_Edit`. Ensure you keep dimensions consistent.
   - Point the "Original Work Directory" input to the same folder you created during Extraction.
   - Specify your final destination and hit **Start Repack**. Your `.AFS` files can now be compiled back into your PS2 ISO!

3. **TM2 Header Fix Mode (For RDX Files):**
   - Use this tab to fix custom `.TM2` files you manually export via Rainbow.
   - Provide the Original `.TM2` file and your Edited `.TM2` file.
   - The tool will automatically transplant the 48-byte Code Veronica header from the original.

---

## Technical Notes & RDX Translation

* **RDX Files:** The automated tool intentionally skips `.afs` strings containing `rdx`. `.UNK` elements within these archives often use mipmapped imagery currently unsupported by `RainbowCLI`. 
* **Editing RDX Textures:** You **must** use the [RECV Editor](https://github.com/MaikelChan/RECV_Editor) to convert RDX files into editable `.TM2` files. Then, use the official Rainbow standalone GUI repo to export those `.TM2`s into `.PNG` files. Once edited and compiled back to `.TM2` via Rainbow, **you MUST use the "TM2 HEADER FIX" tab in this tool to patch the original file header into the new TM2** or the game will crash!
* **RDX Textures Required For Translation:**
  * **RDX 0000** Folder -> Within `TIM2-0023`, translate the associated `.TM2` files.
  * **RDX 5500** Folder -> All `.TM2` files.

---

## Credits & Powered By

This tool serves as an automated GUI pipeline connecting these incredible tools and formats. Major credit goes to the respective authors:

* **[AFSPacker](https://github.com/MaikelChan/AFSPacker)** by MaikelChan 
* **[Rainbow](https://github.com/Brolisb/Rainbow)** by Brolisb
* **Guide & Research** by PacoChan

### Required Text Tool
You must use this text tool for translating game strings and dumping `.RDX` files into editable `.TM2`s. It is the only fully functioning editor for this game.
* **[RECV Editor](https://github.com/MaikelChan/RECV_Editor)** by MaikelChan

---

**Developed by:** [dörtkoldantaciz](https://github.com/dortkoldantaciz)
**Official Repository:** [RECVX-Texture-Tool](https://github.com/dortkoldantaciz/RECVX-Texture-Tool)
